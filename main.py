import json
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import messagebox

try:
    import customtkinter as ctk
except ModuleNotFoundError as exc:
    raise SystemExit(
        "CustomTkinter is required. Install it with: pip install -r requirements.txt"
    ) from exc

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
except ModuleNotFoundError as exc:
    raise SystemExit("ReportLab is required. Install it with: pip install -r requirements.txt") from exc


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

APP_DIR = Path(__file__).resolve().parent
INVOICE_DIR = APP_DIR / "invoices"
DB_PATH = APP_DIR / "invoice_app.db"
LEGACY_HISTORY_FILE = INVOICE_DIR / "invoice_history.json"


class InvoiceApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        INVOICE_DIR.mkdir(exist_ok=True)
        self.db = sqlite3.connect(DB_PATH)
        self.db.row_factory = sqlite3.Row
        self._init_database()
        self._migrate_legacy_history()

        self.title("Invoice Studio")
        self.geometry("1180x760")
        self.minsize(960, 560)
        self.configure(fg_color="#0f172a")

        self.active_view = "Dashboard"
        self.nav_buttons = {}
        self.entries = {}
        self.selected_client_id = None
        self.status_label = None
        self.content = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_shell()
        self.show_view("Dashboard")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _init_database(self):
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT DEFAULT '',
                address TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT NOT NULL UNIQUE,
                client_id INTEGER NOT NULL,
                service TEXT NOT NULL,
                amount_due REAL NOT NULL,
                amount_paid REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL,
                issue_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                pdf_path TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
            );
            """
        )
        self.db.commit()

    def _migrate_legacy_history(self):
        if not LEGACY_HISTORY_FILE.exists():
            return
        if self.db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] > 0:
            return

        try:
            legacy_invoices = json.loads(LEGACY_HISTORY_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return

        for item in reversed(legacy_invoices):
            now = item.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M")
            client_id = self._upsert_client(
                name=item.get("name", "Unknown Client"),
                email=item.get("email", ""),
                phone="",
                address="",
                created_at=now,
            )
            amount_due = float(item.get("price", 0))
            amount_paid = 0.0
            self.db.execute(
                """
                INSERT OR IGNORE INTO invoices (
                    invoice_number, client_id, service, amount_due, amount_paid,
                    status, issue_date, due_date, pdf_path, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("invoice_id", self._next_invoice_number()),
                    client_id,
                    item.get("service", "Service"),
                    amount_due,
                    amount_paid,
                    self._invoice_status(amount_due, amount_paid),
                    now[:10],
                    item.get("due_date", now[:10]),
                    item.get("pdf_path", ""),
                    now,
                ),
            )
        self.db.commit()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#111827")
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="Invoice\nStudio",
            font=ctk.CTkFont(size=28, weight="bold"),
            justify="left",
            text_color="#f8fafc",
        ).grid(row=0, column=0, padx=26, pady=(32, 24), sticky="w")

        nav_items = [
            ("Dashboard", "Overview"),
            ("Add Client", "Contact info"),
            ("Generate Invoice", "Create PDF"),
            ("Invoice History", "Payments"),
        ]

        for row, (title, subtitle) in enumerate(nav_items, start=1):
            button = ctk.CTkButton(
                sidebar,
                text=f"{title}\n{subtitle}",
                anchor="w",
                height=58,
                corner_radius=12,
                fg_color="transparent",
                hover_color="#1f2937",
                text_color="#cbd5e1",
                font=ctk.CTkFont(size=14),
                command=lambda view=title: self.show_view(view),
            )
            button.grid(row=row, column=0, padx=18, pady=5, sticky="ew")
            self.nav_buttons[title] = button

        summary = ctk.CTkFrame(sidebar, fg_color="#0b1220", corner_radius=16)
        summary.grid(row=7, column=0, padx=18, pady=24, sticky="sew")
        summary.grid_columnconfigure(0, weight=1)

        self.sidebar_total = ctk.CTkLabel(
            summary,
            text=self._format_money(self._total_due()),
            text_color="#f8fafc",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        self.sidebar_total.grid(row=0, column=0, padx=16, pady=(16, 0), sticky="w")

        self.sidebar_count = ctk.CTkLabel(
            summary,
            text=f"{self._invoice_count()} invoices stored",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=12),
        )
        self.sidebar_count.grid(row=1, column=0, padx=16, pady=(4, 16), sticky="w")

    def _build_content_shell(self):
        self.content = ctk.CTkFrame(self, fg_color="#0f172a", corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def show_view(self, view_name):
        self.active_view = view_name
        self._highlight_nav()
        self._clear_content()
        {
            "Dashboard": self._build_dashboard_view,
            "Add Client": self._build_add_client_view,
            "Generate Invoice": self._build_generate_view,
            "Invoice History": self._build_history_view,
        }[view_name]()

    def _highlight_nav(self):
        for title, button in self.nav_buttons.items():
            is_active = title == self.active_view
            button.configure(
                fg_color="#2563eb" if is_active else "transparent",
                hover_color="#1d4ed8" if is_active else "#1f2937",
                text_color="#ffffff" if is_active else "#cbd5e1",
                font=ctk.CTkFont(size=14, weight="bold" if is_active else "normal"),
            )

    def _clear_content(self):
        self.status_label = None
        for child in self.content.winfo_children():
            child.destroy()

    def _header(self, title, subtitle):
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, padx=34, pady=(30, 18), sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text=title,
            text_color="#f8fafc",
            font=ctk.CTkFont(size=34, weight="bold"),
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=subtitle,
            text_color="#94a3b8",
            font=ctk.CTkFont(size=14),
        ).grid(row=1, column=0, pady=(6, 0), sticky="w")

    def _build_dashboard_view(self):
        self._header("Dashboard", "SQLite-backed totals for invoices, payments, and outstanding balances.")

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.grid(row=1, column=0, padx=34, pady=(0, 34), sticky="nsew")
        body.grid_columnconfigure((0, 1, 2, 3), weight=1)
        body.grid_rowconfigure(1, weight=1)

        cards = [
            ("Amount Due", self._format_money(self._total_due()), "#38bdf8"),
            ("Amount Paid", self._format_money(self._total_paid()), "#22c55e"),
            ("Outstanding", self._format_money(self._total_outstanding()), "#fb7185"),
            ("Clients", str(self._client_count()), "#a78bfa"),
        ]
        for column, (label, value, accent) in enumerate(cards):
            card = ctk.CTkFrame(body, fg_color="#111827", corner_radius=16, height=118)
            card.grid(row=0, column=column, padx=(0, 12) if column < 3 else 0, sticky="ew")
            card.grid_propagate(False)
            ctk.CTkLabel(card, text=label, text_color="#94a3b8", font=ctk.CTkFont(size=13)).pack(
                anchor="w", padx=18, pady=(20, 3)
            )
            ctk.CTkLabel(
                card,
                text=value,
                text_color="#f8fafc",
                font=ctk.CTkFont(size=24, weight="bold"),
            ).pack(anchor="w", padx=18)
            ctk.CTkFrame(card, fg_color=accent, height=3, width=52, corner_radius=99).pack(
                anchor="w", padx=18, pady=(10, 0)
            )

        recent = ctk.CTkFrame(body, fg_color="#111827", corner_radius=16)
        recent.grid(row=1, column=0, columnspan=4, pady=(18, 0), sticky="nsew")
        recent.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            recent,
            text="Recent Invoices",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=22, pady=(22, 12), sticky="w")

        invoices = self._fetch_invoices(limit=5)
        if not invoices:
            self._empty_state(recent, 1, "No invoices yet. Add a client, then generate your first PDF.")
            return
        for row, invoice in enumerate(invoices, start=1):
            self._invoice_row(recent, row, invoice)

    def _build_add_client_view(self):
        self._header("Add Client", "Save contact information and default service details in SQLite.")

        form = ctk.CTkScrollableFrame(self.content, fg_color="#111827", corner_radius=16)
        form.grid(row=1, column=0, padx=34, pady=(0, 34), sticky="nsew")
        form.grid_columnconfigure((0, 1), weight=1)

        fields = [
            ("name", "Client Name", "Acme Design Co."),
            ("email", "Email", "billing@example.com"),
            ("phone", "Phone", "(555) 240-1988"),
            ("address", "Address", "120 Market Street, Denver, CO"),
            ("service", "Service", "Website maintenance"),
            ("amount_due", "Amount Due", "1250.00"),
            ("amount_paid", "Amount Paid", "0.00"),
        ]
        self._build_entry_grid(form, fields)

        self.status_label = ctk.CTkLabel(
            form,
            text="Save client contact information or generate an invoice directly.",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=13),
        )
        self.status_label.grid(row=4, column=0, columnspan=2, padx=24, pady=(14, 4), sticky="w")

        actions = ctk.CTkFrame(form, fg_color="transparent")
        actions.grid(row=5, column=0, columnspan=2, padx=24, pady=(18, 24), sticky="ew")
        actions.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            actions,
            text="Save Client",
            height=44,
            width=150,
            corner_radius=10,
            fg_color="#334155",
            hover_color="#475569",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.save_client,
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            actions,
            text="Generate Invoice",
            height=44,
            width=180,
            corner_radius=10,
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="#052e16",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.generate_invoice_from_form,
        ).grid(row=0, column=1, padx=(12, 0), sticky="e")
        ctk.CTkButton(
            actions,
            text="Clear",
            height=44,
            width=100,
            corner_radius=10,
            fg_color="transparent",
            hover_color="#1f2937",
            border_width=1,
            border_color="#334155",
            text_color="#cbd5e1",
            command=self.clear_form,
        ).grid(row=0, column=2, padx=(12, 0), sticky="e")

    def _build_generate_view(self):
        self._header("Generate Invoice", "Create a PDF invoice and store payment records in SQLite.")

        wrapper = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        wrapper.grid(row=1, column=0, padx=34, pady=(0, 34), sticky="nsew")
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_columnconfigure(1, weight=1)

        form = ctk.CTkFrame(wrapper, fg_color="#111827", corner_radius=16)
        form.grid(row=0, column=0, padx=(0, 10), sticky="new")
        form.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            form,
            text="Invoice Form",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=24, pady=(24, 12), sticky="w")

        fields = [
            ("name", "Client Name", ""),
            ("email", "Email", ""),
            ("phone", "Phone", ""),
            ("address", "Address", ""),
            ("service", "Service", ""),
            ("amount_due", "Amount Due", ""),
            ("amount_paid", "Amount Paid", "0.00"),
        ]
        self.entries = {}
        for row, (key, label, placeholder) in enumerate(fields, start=1):
            ctk.CTkLabel(form, text=label, text_color="#cbd5e1", font=ctk.CTkFont(size=13, weight="bold")).grid(
                row=row * 2 - 1, column=0, padx=24, pady=(6, 5), sticky="w"
            )
            entry = ctk.CTkEntry(
                form,
                height=40,
                corner_radius=10,
                fg_color="#0f172a",
                border_color="#273449",
                placeholder_text=placeholder,
                text_color="#f8fafc",
                placeholder_text_color="#64748b",
            )
            entry.grid(row=row * 2, column=0, padx=24, sticky="ew")
            self.entries[key] = entry
        self._fill_form_from_selected_client()

        self.status_label = ctk.CTkLabel(
            form,
            text="PDFs save in invoices/. Records save in invoice_app.db.",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=13),
        )
        self.status_label.grid(row=15, column=0, padx=24, pady=(16, 8), sticky="w")

        ctk.CTkButton(
            form,
            text="Generate PDF Invoice",
            height=48,
            corner_radius=12,
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="#052e16",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.generate_invoice_from_form,
        ).grid(row=16, column=0, padx=24, pady=(8, 24), sticky="ew")

        side = ctk.CTkFrame(wrapper, fg_color="#111827", corner_radius=16)
        side.grid(row=0, column=1, padx=(10, 0), sticky="new")
        side.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            side,
            text="Saved Clients",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=24, pady=(24, 12), sticky="w")

        clients = self._fetch_clients()
        if not clients:
            self._empty_state(side, 1, "No saved clients yet.")
            return
        for row, client in enumerate(clients, start=1):
            self._client_row(side, row, client)

    def _build_history_view(self):
        self._header("Invoice History", "Track amount due, amount paid, balances, and saved PDFs.")

        panel = ctk.CTkScrollableFrame(self.content, fg_color="#111827", corner_radius=16)
        panel.grid(row=1, column=0, padx=34, pady=(0, 34), sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        invoices = self._fetch_invoices()
        if not invoices:
            self._empty_state(panel, 0, "No invoice history yet. Generate an invoice to see it here.")
            return
        for row, invoice in enumerate(invoices):
            self._invoice_row(panel, row, invoice, show_open_button=True)

    def _build_entry_grid(self, parent, fields):
        self.entries = {}
        for index, (key, label, placeholder) in enumerate(fields):
            row = index // 2
            column = index % 2
            field = ctk.CTkFrame(parent, fg_color="transparent")
            field.grid(row=row, column=column, padx=(24, 12) if column == 0 else (12, 24), pady=(22, 6), sticky="ew")
            field.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                field,
                text=label,
                text_color="#cbd5e1",
                font=ctk.CTkFont(size=13, weight="bold"),
            ).grid(row=0, column=0, pady=(0, 8), sticky="w")
            entry = ctk.CTkEntry(
                field,
                height=44,
                corner_radius=10,
                fg_color="#0f172a",
                border_color="#273449",
                placeholder_text=placeholder,
                text_color="#f8fafc",
                placeholder_text_color="#64748b",
            )
            entry.grid(row=1, column=0, sticky="ew")
            self.entries[key] = entry

    def _empty_state(self, parent, row, text):
        ctk.CTkLabel(parent, text=text, text_color="#94a3b8", font=ctk.CTkFont(size=15)).grid(
            row=row, column=0, padx=24, pady=24, sticky="w"
        )

    def _client_row(self, parent, row, client):
        item = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=12)
        item.grid(row=row, column=0, padx=20, pady=(0, 10), sticky="ew")
        item.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            item,
            text=f"{client['name']}  |  {client['email']}",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=(12, 2), sticky="w")
        ctk.CTkLabel(
            item,
            text=f"{client['phone']}  {client['address']}",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=12),
        ).grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")
        ctk.CTkButton(
            item,
            text="Use",
            width=70,
            height=32,
            corner_radius=9,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=lambda client_id=client["id"]: self._select_client(client_id),
        ).grid(row=0, column=1, rowspan=2, padx=16, pady=12, sticky="e")

    def _invoice_row(self, parent, row, invoice, show_open_button=False):
        item = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=12)
        item.grid(row=row, column=0, padx=20, pady=(0 if row == 0 else 10, 10), sticky="ew")
        item.grid_columnconfigure(1, weight=1)

        balance = float(invoice["amount_due"]) - float(invoice["amount_paid"])
        summary = (
            f"{invoice['name']} - {invoice['service']} | "
            f"Due {self._format_money(invoice['amount_due'])} | "
            f"Paid {self._format_money(invoice['amount_paid'])} | "
            f"Balance {self._format_money(balance)}"
        )

        ctk.CTkLabel(
            item,
            text=invoice["invoice_number"],
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=14, sticky="w")
        ctk.CTkLabel(item, text=summary, text_color="#cbd5e1", font=ctk.CTkFont(size=13)).grid(
            row=0, column=1, padx=10, sticky="w"
        )
        ctk.CTkLabel(
            item,
            text=invoice["status"],
            text_color="#f8fafc",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=2, padx=16, sticky="e")
        if show_open_button:
            payment_entry = ctk.CTkEntry(
                item,
                width=120,
                height=32,
                corner_radius=9,
                fg_color="#111827",
                border_color="#273449",
                placeholder_text="Payment",
                text_color="#f8fafc",
                placeholder_text_color="#64748b",
            )
            payment_entry.grid(row=1, column=1, padx=10, pady=(0, 14), sticky="w")
            ctk.CTkButton(
                item,
                text="Apply Payment",
                width=124,
                height=32,
                corner_radius=9,
                fg_color="#334155",
                hover_color="#475569",
                command=lambda invoice_id=invoice["id"], entry=payment_entry: self.apply_payment(invoice_id, entry),
            ).grid(row=1, column=2, padx=16, pady=(0, 14), sticky="e")
            ctk.CTkButton(
                item,
                text="Mark Paid",
                width=104,
                height=32,
                corner_radius=9,
                fg_color="#22c55e",
                hover_color="#16a34a",
                text_color="#052e16",
                command=lambda invoice_id=invoice["id"]: self.mark_invoice_paid(invoice_id),
            ).grid(row=1, column=3, padx=(0, 16), pady=(0, 14), sticky="e")
            ctk.CTkButton(
                item,
                text="Open PDF",
                width=92,
                height=32,
                corner_radius=9,
                fg_color="#2563eb",
                hover_color="#1d4ed8",
                command=lambda path=invoice["pdf_path"]: self.open_pdf(path),
            ).grid(row=0, column=3, padx=(0, 16), sticky="e")

    def _select_client(self, client_id):
        self.selected_client_id = client_id
        self._fill_form_from_selected_client()
        self._set_status("Client loaded into the invoice form.")

    def save_client(self):
        data = self._collect_form_data(require_invoice_fields=False)
        if data is None:
            return
        self.selected_client_id = self._upsert_client(
            data["name"],
            data["email"],
            data["phone"],
            data["address"],
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        )
        self._set_status(f"Saved {data['name']} to invoice_app.db.")
        self._refresh_sidebar_summary()

    def generate_invoice_from_form(self):
        data = self._collect_form_data(require_invoice_fields=True)
        if data is None:
            return

        client_id = self._upsert_client(
            data["name"],
            data["email"],
            data["phone"],
            data["address"],
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        )
        invoice_number = self._next_invoice_number()
        today = datetime.now()
        due_date = today + timedelta(days=14)
        status = self._invoice_status(data["amount_due"], data["amount_paid"])
        pdf_path = INVOICE_DIR / f"{invoice_number}_{self._slugify(data['name'])}.pdf"

        self._create_pdf(
            pdf_path=pdf_path,
            invoice_number=invoice_number,
            name=data["name"],
            email=data["email"],
            phone=data["phone"],
            address=data["address"],
            service=data["service"],
            amount_due=data["amount_due"],
            amount_paid=data["amount_paid"],
            issue_date=today,
            due_date=due_date,
        )

        self.db.execute(
            """
            INSERT INTO invoices (
                invoice_number, client_id, service, amount_due, amount_paid,
                status, issue_date, due_date, pdf_path, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                invoice_number,
                client_id,
                data["service"],
                data["amount_due"],
                data["amount_paid"],
                status,
                today.strftime("%Y-%m-%d"),
                due_date.strftime("%Y-%m-%d"),
                str(pdf_path),
                today.strftime("%Y-%m-%d %H:%M"),
            ),
        )
        self.db.commit()
        self._refresh_sidebar_summary()
        self._set_status(f"Generated {invoice_number} and saved it to SQLite.")
        messagebox.showinfo("Invoice Generated", f"Saved PDF:\n{pdf_path}")

    def apply_payment(self, invoice_id, payment_entry):
        payment_text = payment_entry.get().strip().replace("$", "").replace(",", "")
        try:
            payment_amount = float(payment_text)
        except ValueError:
            messagebox.showerror("Invalid Payment", "Enter a payment amount like 100 or 100.00.")
            return

        if payment_amount <= 0:
            messagebox.showerror("Invalid Payment", "Payment amount must be greater than zero.")
            return

        invoice = self._fetch_invoice(invoice_id)
        if invoice is None:
            messagebox.showerror("Missing Invoice", "Could not find that invoice in the database.")
            return

        amount_due = float(invoice["amount_due"])
        current_paid = float(invoice["amount_paid"])
        new_paid = current_paid + payment_amount
        if new_paid > amount_due:
            new_paid = amount_due

        self._update_invoice_payment(invoice_id, new_paid)
        self.show_view("Invoice History")

    def mark_invoice_paid(self, invoice_id):
        invoice = self._fetch_invoice(invoice_id)
        if invoice is None:
            messagebox.showerror("Missing Invoice", "Could not find that invoice in the database.")
            return

        self._update_invoice_payment(invoice_id, float(invoice["amount_due"]))
        self.show_view("Invoice History")

    def _collect_form_data(self, require_invoice_fields):
        required = ["name", "email"]
        if require_invoice_fields:
            required.extend(["service", "amount_due"])
        missing = [key for key in required if not self.entries.get(key) or not self.entries[key].get().strip()]
        if missing:
            self._set_status("Please fill in all required fields.")
            return None

        amount_due = self._parse_money("amount_due")
        amount_paid = self._parse_money("amount_paid", default=0.0)
        if require_invoice_fields and amount_due is None:
            return None
        if amount_paid is None:
            return None
        if amount_due is None:
            amount_due = 0.0
        if amount_due < 0 or amount_paid < 0:
            self._set_status("Amounts cannot be negative.")
            return None
        if amount_paid > amount_due and require_invoice_fields:
            self._set_status("Amount paid cannot be greater than amount due.")
            return None

        return {
            "name": self.entries["name"].get().strip(),
            "email": self.entries["email"].get().strip(),
            "phone": self.entries.get("phone").get().strip() if self.entries.get("phone") else "",
            "address": self.entries.get("address").get().strip() if self.entries.get("address") else "",
            "service": self.entries.get("service").get().strip() if self.entries.get("service") else "",
            "amount_due": round(amount_due, 2),
            "amount_paid": round(amount_paid, 2),
        }

    def _parse_money(self, key, default=None):
        entry = self.entries.get(key)
        if entry is None or not entry.get().strip():
            return default
        try:
            return float(entry.get().strip().replace("$", "").replace(",", ""))
        except ValueError:
            self._set_status("Amounts must be numbers, like 1250 or 1250.00.")
            return None

    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, "end")
        self.selected_client_id = None
        self._set_status("Form cleared.")

    def _fill_form_from_selected_client(self):
        if self.selected_client_id is None:
            return
        client = self.db.execute("SELECT * FROM clients WHERE id = ?", (self.selected_client_id,)).fetchone()
        if client is None:
            return
        for key in ["name", "email", "phone", "address"]:
            if key in self.entries:
                self.entries[key].delete(0, "end")
                self.entries[key].insert(0, client[key] or "")

    def _set_status(self, text):
        if self.status_label is not None:
            self.status_label.configure(text=text)

    def _upsert_client(self, name, email, phone, address, created_at):
        existing = self.db.execute(
            "SELECT id FROM clients WHERE lower(email) = lower(?)",
            (email,),
        ).fetchone()
        if existing:
            self.db.execute(
                "UPDATE clients SET name = ?, phone = ?, address = ? WHERE id = ?",
                (name, phone, address, existing["id"]),
            )
            self.db.commit()
            return existing["id"]

        cursor = self.db.execute(
            "INSERT INTO clients (name, email, phone, address, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, email, phone, address, created_at),
        )
        self.db.commit()
        return cursor.lastrowid

    def _fetch_clients(self):
        return self.db.execute("SELECT * FROM clients ORDER BY name COLLATE NOCASE").fetchall()

    def _fetch_invoices(self, limit=None):
        query = """
            SELECT
                invoices.*,
                clients.name,
                clients.email,
                clients.phone,
                clients.address
            FROM invoices
            JOIN clients ON clients.id = invoices.client_id
            ORDER BY invoices.created_at DESC, invoices.id DESC
        """
        if limit:
            query += " LIMIT ?"
            return self.db.execute(query, (limit,)).fetchall()
        return self.db.execute(query).fetchall()

    def _fetch_invoice(self, invoice_id):
        return self.db.execute(
            """
            SELECT
                invoices.*,
                clients.name,
                clients.email,
                clients.phone,
                clients.address
            FROM invoices
            JOIN clients ON clients.id = invoices.client_id
            WHERE invoices.id = ?
            """,
            (invoice_id,),
        ).fetchone()

    def _update_invoice_payment(self, invoice_id, amount_paid):
        invoice = self._fetch_invoice(invoice_id)
        if invoice is None:
            return

        amount_due = float(invoice["amount_due"])
        amount_paid = min(max(float(amount_paid), 0.0), amount_due)
        status = self._invoice_status(amount_due, amount_paid)

        self.db.execute(
            "UPDATE invoices SET amount_paid = ?, status = ? WHERE id = ?",
            (amount_paid, status, invoice_id),
        )
        self.db.commit()

        issue_date = datetime.strptime(invoice["issue_date"], "%Y-%m-%d")
        due_date = datetime.strptime(invoice["due_date"], "%Y-%m-%d")
        self._create_pdf(
            pdf_path=Path(invoice["pdf_path"]),
            invoice_number=invoice["invoice_number"],
            name=invoice["name"],
            email=invoice["email"],
            phone=invoice["phone"],
            address=invoice["address"],
            service=invoice["service"],
            amount_due=amount_due,
            amount_paid=amount_paid,
            issue_date=issue_date,
            due_date=due_date,
        )
        self._refresh_sidebar_summary()

    def _create_pdf(
        self,
        pdf_path,
        invoice_number,
        name,
        email,
        phone,
        address,
        service,
        amount_due,
        amount_paid,
        issue_date,
        due_date,
    ):
        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=letter,
            rightMargin=0.7 * inch,
            leftMargin=0.7 * inch,
            topMargin=0.7 * inch,
            bottomMargin=0.7 * inch,
        )
        styles = getSampleStyleSheet()
        story = []
        balance = amount_due - amount_paid

        title_style = styles["Title"]
        title_style.textColor = colors.HexColor("#111827")
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 0.2 * inch))

        info = [
            ["Invoice #", invoice_number],
            ["Issue Date", issue_date.strftime("%Y-%m-%d")],
            ["Due Date", due_date.strftime("%Y-%m-%d")],
            ["Status", self._invoice_status(amount_due, amount_paid)],
        ]
        info_table = Table(info, colWidths=[1.5 * inch, 4.6 * inch])
        info_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e5e7eb")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#111827")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(info_table)
        story.append(Spacer(1, 0.35 * inch))

        story.append(Paragraph("<b>Bill To</b>", styles["Heading3"]))
        for value in [name, email, phone, address]:
            if value:
                story.append(Paragraph(value, styles["BodyText"]))
        story.append(Spacer(1, 0.3 * inch))

        line_items = [
            ["Service", "Qty", "Amount Due", "Amount Paid", "Balance"],
            [service, "1", self._format_money(amount_due), self._format_money(amount_paid), self._format_money(balance)],
        ]
        line_table = Table(line_items, colWidths=[2.8 * inch, 0.55 * inch, 1.1 * inch, 1.1 * inch, 1.1 * inch])
        line_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f9fafb")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("PADDING", (0, 0), (-1, -1), 9),
                ]
            )
        )
        story.append(line_table)
        story.append(Spacer(1, 0.25 * inch))

        total_table = Table(
            [
                ["Total Due", self._format_money(amount_due)],
                ["Amount Paid", self._format_money(amount_paid)],
                ["Balance Due", self._format_money(balance)],
            ],
            colWidths=[4.7 * inch, 1.8 * inch],
        )
        total_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e0f2fe")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("PADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story.append(total_table)
        story.append(Spacer(1, 0.35 * inch))
        story.append(Paragraph("Thank you for your business. Payment is due within 14 days.", styles["BodyText"]))
        doc.build(story)

    def _next_invoice_number(self):
        highest = 1000
        rows = self.db.execute("SELECT invoice_number FROM invoices").fetchall()
        for row in rows:
            match = re.search(r"INV-(\d+)", row["invoice_number"])
            if match:
                highest = max(highest, int(match.group(1)))
        return f"INV-{highest + 1}"

    def _total_due(self):
        return self.db.execute("SELECT COALESCE(SUM(amount_due), 0) FROM invoices").fetchone()[0]

    def _total_paid(self):
        return self.db.execute("SELECT COALESCE(SUM(amount_paid), 0) FROM invoices").fetchone()[0]

    def _total_outstanding(self):
        return self._total_due() - self._total_paid()

    def _invoice_count(self):
        return self.db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]

    def _client_count(self):
        return self.db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]

    def _refresh_sidebar_summary(self):
        self.sidebar_total.configure(text=self._format_money(self._total_due()))
        self.sidebar_count.configure(text=f"{self._invoice_count()} invoices stored")

    def open_pdf(self, path):
        pdf_path = Path(path)
        if not pdf_path.exists():
            messagebox.showerror("Missing PDF", f"Could not find:\n{pdf_path}")
            return
        if sys.platform.startswith("win"):
            subprocess.Popen(["cmd", "/c", "start", "", str(pdf_path)], shell=False)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(pdf_path)])
        else:
            subprocess.Popen(["xdg-open", str(pdf_path)])

    def _on_close(self):
        self.db.close()
        self.destroy()

    @staticmethod
    def _invoice_status(amount_due, amount_paid):
        if amount_paid <= 0:
            return "Unpaid"
        if amount_paid < amount_due:
            return "Partial"
        return "Paid"

    @staticmethod
    def _slugify(value):
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
        return slug or "client"

    @staticmethod
    def _format_money(value):
        return f"${float(value):,.2f}"


if __name__ == "__main__":
    app = InvoiceApp()
    app.mainloop()
