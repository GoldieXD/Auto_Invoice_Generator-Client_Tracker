try:
    import customtkinter as ctk
except ModuleNotFoundError as exc:
    raise SystemExit(
        "CustomTkinter is required. Install it with: pip install -r requirements.txt"
    ) from exc


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class InvoiceApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Invoice Studio")
        self.geometry("1180x760")
        self.minsize(1040, 680)
        self.configure(fg_color="#0f172a")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_workspace()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color="#111827")
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(7, weight=1)

        logo = ctk.CTkLabel(
            sidebar,
            text="Invoice\nStudio",
            font=ctk.CTkFont(size=28, weight="bold"),
            justify="left",
            text_color="#f8fafc",
        )
        logo.grid(row=0, column=0, padx=26, pady=(32, 22), sticky="w")

        nav_items = [
            ("Dashboard", "Overview"),
            ("Clients", "Manage contacts"),
            ("Invoices", "Create and review"),
            ("Payments", "Track status"),
            ("Reports", "Monthly insights"),
        ]

        for index, (title, subtitle) in enumerate(nav_items, start=1):
            is_active = title == "Invoices"
            button = ctk.CTkButton(
                sidebar,
                text=f"{title}\n{subtitle}",
                anchor="w",
                height=58,
                corner_radius=12,
                fg_color="#2563eb" if is_active else "transparent",
                hover_color="#1d4ed8" if is_active else "#1f2937",
                text_color="#ffffff" if is_active else "#cbd5e1",
                font=ctk.CTkFont(size=14, weight="bold" if is_active else "normal"),
            )
            button.grid(row=index, column=0, padx=18, pady=5, sticky="ew")

        account_card = ctk.CTkFrame(sidebar, fg_color="#0b1220", corner_radius=16)
        account_card.grid(row=8, column=0, padx=18, pady=24, sticky="sew")
        account_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            account_card,
            text="Current Month",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=0, padx=16, pady=(14, 2), sticky="w")

        ctk.CTkLabel(
            account_card,
            text="$18,420",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=1, column=0, padx=16, sticky="w")

        ctk.CTkLabel(
            account_card,
            text="12 invoices generated",
            text_color="#64748b",
            font=ctk.CTkFont(size=12),
        ).grid(row=2, column=0, padx=16, pady=(2, 14), sticky="w")

    def _build_workspace(self):
        workspace = ctk.CTkFrame(self, fg_color="#0f172a", corner_radius=0)
        workspace.grid(row=0, column=1, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(workspace, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, padx=32, pady=(28, 18), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Invoice Generator",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=34, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Create polished invoices, manage clients, and review recent billing activity.",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=14),
        ).grid(row=1, column=0, pady=(6, 0), sticky="w")

        generate_button = ctk.CTkButton(
            header,
            text="Generate Invoice",
            width=190,
            height=46,
            corner_radius=12,
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="#052e16",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._show_generated_state,
        )
        generate_button.grid(row=0, column=1, rowspan=2, sticky="e")

        self._build_stats_row(workspace)
        self._build_client_section(workspace)
        self._build_invoice_panel(workspace)
        self._build_history_panel(workspace)

    def _build_stats_row(self, parent):
        stats = ctk.CTkFrame(parent, fg_color="transparent")
        stats.grid(row=1, column=0, columnspan=2, padx=32, pady=(0, 18), sticky="ew")
        stats.grid_columnconfigure((0, 1, 2), weight=1)

        cards = [
            ("Outstanding", "$7,250", "#38bdf8"),
            ("Paid", "$28,610", "#22c55e"),
            ("Overdue", "$1,480", "#fb7185"),
        ]

        for column, (label, value, accent) in enumerate(cards):
            card = ctk.CTkFrame(stats, height=104, fg_color="#111827", corner_radius=18)
            card.grid(row=0, column=column, padx=(0, 14) if column < 2 else 0, sticky="ew")
            card.grid_propagate(False)

            ctk.CTkLabel(
                card,
                text=label,
                text_color="#94a3b8",
                font=ctk.CTkFont(size=13),
            ).pack(anchor="w", padx=20, pady=(18, 2))

            ctk.CTkLabel(
                card,
                text=value,
                text_color="#f8fafc",
                font=ctk.CTkFont(size=27, weight="bold"),
            ).pack(anchor="w", padx=20)

            ctk.CTkFrame(card, height=3, width=52, fg_color=accent, corner_radius=99).pack(
                anchor="w", padx=20, pady=(8, 0)
            )

    def _build_client_section(self, parent):
        client_card = ctk.CTkFrame(parent, fg_color="#111827", corner_radius=18)
        client_card.grid(row=2, column=0, padx=(32, 10), pady=(0, 32), sticky="nsew")
        client_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            client_card,
            text="Add Client",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=24, pady=(24, 6), sticky="w")

        ctk.CTkLabel(
            client_card,
            text="Store the billing details used for the next invoice.",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=13),
        ).grid(row=1, column=0, columnspan=2, padx=24, pady=(0, 20), sticky="w")

        fields = [
            ("Client Name", "Acme Design Co."),
            ("Email", "billing@acmedesign.com"),
            ("Company", "Acme Design Co."),
            ("Phone", "(555) 240-1988"),
            ("Street Address", "120 Market Street"),
            ("City / State", "Denver, CO"),
        ]

        for index, (label, placeholder) in enumerate(fields):
            row = 2 + index // 2
            column = index % 2
            frame = ctk.CTkFrame(client_card, fg_color="transparent")
            frame.grid(row=row, column=column, padx=(24, 10) if column == 0 else (10, 24), pady=8, sticky="ew")
            frame.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                frame,
                text=label,
                text_color="#cbd5e1",
                font=ctk.CTkFont(size=12, weight="bold"),
            ).grid(row=0, column=0, pady=(0, 6), sticky="w")

            entry = ctk.CTkEntry(
                frame,
                height=42,
                corner_radius=10,
                fg_color="#0f172a",
                border_color="#273449",
                text_color="#f8fafc",
                placeholder_text=placeholder,
                placeholder_text_color="#64748b",
            )
            entry.grid(row=1, column=0, sticky="ew")

        notes_label = ctk.CTkLabel(
            client_card,
            text="Invoice Notes",
            text_color="#cbd5e1",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        notes_label.grid(row=5, column=0, columnspan=2, padx=24, pady=(12, 6), sticky="w")

        notes = ctk.CTkTextbox(
            client_card,
            height=118,
            corner_radius=12,
            fg_color="#0f172a",
            border_color="#273449",
            border_width=1,
            text_color="#e2e8f0",
        )
        notes.grid(row=6, column=0, columnspan=2, padx=24, pady=(0, 18), sticky="ew")
        notes.insert("1.0", "Thank you for your business. Payment is due within 14 days.")

        actions = ctk.CTkFrame(client_card, fg_color="transparent")
        actions.grid(row=7, column=0, columnspan=2, padx=24, pady=(0, 24), sticky="ew")
        actions.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            actions,
            text="Save Client",
            height=42,
            corner_radius=10,
            fg_color="#334155",
            hover_color="#475569",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            actions,
            text="Clear Form",
            height=42,
            corner_radius=10,
            fg_color="transparent",
            hover_color="#1f2937",
            border_width=1,
            border_color="#334155",
            text_color="#cbd5e1",
        ).grid(row=0, column=1, padx=(12, 0), sticky="e")

    def _build_invoice_panel(self, parent):
        invoice_card = ctk.CTkFrame(parent, fg_color="#111827", corner_radius=18)
        invoice_card.grid(row=2, column=1, padx=(10, 32), pady=(0, 32), sticky="nsew")
        invoice_card.grid_columnconfigure(0, weight=1)
        invoice_card.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            invoice_card,
            text="Invoice Details",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=24, pady=(24, 6), sticky="w")

        ctk.CTkSegmentedButton(
            invoice_card,
            values=["Draft", "Sent", "Paid"],
            selected_color="#2563eb",
            selected_hover_color="#1d4ed8",
            unselected_color="#0f172a",
            unselected_hover_color="#1f2937",
        ).grid(row=1, column=0, padx=24, pady=(8, 18), sticky="ew")

        details = ctk.CTkFrame(invoice_card, fg_color="#0f172a", corner_radius=14)
        details.grid(row=2, column=0, padx=24, pady=(0, 16), sticky="ew")
        details.grid_columnconfigure((0, 1), weight=1)

        detail_fields = [
            ("Invoice #", "INV-1042"),
            ("Due Date", "05/25/2026"),
            ("Tax Rate", "8.25%"),
            ("Discount", "$0.00"),
        ]

        for index, (label, value) in enumerate(detail_fields):
            row = index // 2
            column = index % 2
            box = ctk.CTkFrame(details, fg_color="transparent")
            box.grid(row=row, column=column, padx=18, pady=14, sticky="ew")

            ctk.CTkLabel(box, text=label, text_color="#94a3b8", font=ctk.CTkFont(size=12)).pack(anchor="w")
            ctk.CTkLabel(
                box,
                text=value,
                text_color="#f8fafc",
                font=ctk.CTkFont(size=16, weight="bold"),
            ).pack(anchor="w", pady=(3, 0))

        line_items = ctk.CTkFrame(invoice_card, fg_color="transparent")
        line_items.grid(row=3, column=0, padx=24, pady=(0, 10), sticky="ew")
        line_items.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            line_items,
            text="Line Items",
            text_color="#cbd5e1",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        for row, item in enumerate(
            [
                ("Website maintenance", "8 hrs", "$960"),
                ("Brand system update", "1 project", "$1,850"),
                ("Consulting session", "2 hrs", "$300"),
            ],
            start=1,
        ):
            self._line_item(line_items, row, *item)

        summary = ctk.CTkFrame(invoice_card, fg_color="#0b1220", corner_radius=14)
        summary.grid(row=4, column=0, padx=24, pady=(6, 24), sticky="sew")
        summary.grid_columnconfigure(0, weight=1)

        self.total_label = ctk.CTkLabel(
            summary,
            text="Total Due  $3,110.00",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        self.total_label.grid(row=0, column=0, padx=20, pady=(18, 2), sticky="w")

        self.status_label = ctk.CTkLabel(
            summary,
            text="Ready to generate a PDF invoice.",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=13),
        )
        self.status_label.grid(row=1, column=0, padx=20, pady=(0, 18), sticky="w")

    def _line_item(self, parent, row, title, quantity, amount):
        item = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=12)
        item.grid(row=row, column=0, pady=(10, 0), sticky="ew")
        item.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            item,
            text=title,
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=12, sticky="w")

        ctk.CTkLabel(item, text=quantity, text_color="#94a3b8", font=ctk.CTkFont(size=13)).grid(
            row=0, column=1, padx=16
        )

        ctk.CTkLabel(
            item,
            text=amount,
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=2, padx=16, sticky="e")

    def _build_history_panel(self, parent):
        history = ctk.CTkFrame(parent, fg_color="#111827", corner_radius=18)
        history.grid(row=3, column=0, columnspan=2, padx=32, pady=(0, 32), sticky="ew")
        history.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(history, fg_color="transparent")
        header.grid(row=0, column=0, padx=24, pady=(22, 12), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Invoice History",
            text_color="#f8fafc",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header,
            text="View All",
            width=92,
            height=34,
            corner_radius=10,
            fg_color="#0f172a",
            hover_color="#1f2937",
            text_color="#cbd5e1",
        ).grid(row=0, column=1, sticky="e")

        rows = [
            ("INV-1041", "Northline Labs", "$4,860.00", "Paid"),
            ("INV-1040", "Keystone Studio", "$1,250.00", "Sent"),
            ("INV-1039", "Bright Peak Media", "$3,420.00", "Overdue"),
        ]

        for row, invoice in enumerate(rows, start=1):
            self._history_row(history, row, *invoice)

    def _history_row(self, parent, row, invoice_id, client, amount, status):
        colors = {
            "Paid": ("#052e16", "#86efac"),
            "Sent": ("#172554", "#93c5fd"),
            "Overdue": ("#450a0a", "#fca5a5"),
        }
        bg, fg = colors[status]

        item = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=12)
        item.grid(row=row, column=0, padx=24, pady=(0, 10), sticky="ew")
        item.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            item,
            text=invoice_id,
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=18, pady=14, sticky="w")

        ctk.CTkLabel(item, text=client, text_color="#cbd5e1", font=ctk.CTkFont(size=14)).grid(
            row=0, column=1, padx=10, sticky="w"
        )

        ctk.CTkLabel(
            item,
            text=amount,
            text_color="#f8fafc",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=2, padx=18, sticky="e")

        ctk.CTkLabel(
            item,
            text=status,
            width=82,
            height=28,
            corner_radius=999,
            fg_color=bg,
            text_color=fg,
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=3, padx=(0, 18), sticky="e")

    def _show_generated_state(self):
        self.status_label.configure(text="Invoice generated successfully. Preview is ready to export.")
        self.total_label.configure(text="Total Due  $3,110.00")


if __name__ == "__main__":
    app = InvoiceApp()
    app.mainloop()
