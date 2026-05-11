# Auto Invoice Generator + Client Tracker

A modern dark-mode desktop app for creating client invoices, saving formatted PDFs, and reviewing invoice history. The app is built with Python, CustomTkinter, ReportLab, and SQLite, with all runtime logic handled from `main.py`.

## Setup

Install the required package:

```powershell
pip install -r requirements.txt
```

Run the app:

```powershell
python .\main.py
```

If CustomTkinter or ReportLab is missing, the app will show the setup command instead of a raw Python traceback.

## Navigating the App

The app opens to the dashboard. The left sidebar contains the main navigation areas:

- `Dashboard`: top-level totals and recent invoice activity.
- `Add Client`: enter client contact information, service, amount due, and amount paid.
- `Generate Invoice`: create a formatted PDF invoice.
- `Invoice History`: review previous invoices, balances, payment status, and open saved PDFs.

The bottom of the sidebar shows the total value of generated invoices and the number of invoices saved in history.

## Dashboard

The dashboard summarizes invoice activity:

- Total amount due
- Total amount paid
- Outstanding balance
- Number of clients
- Recent invoices

These values update from the SQLite database.

## Adding a Client

Use the `Add Client` section on the left side of the workspace to enter billing details:

- Client name
- Email
- Phone
- Address
- Service
- Amount due
- Amount paid

Click `Save Client` to store the client contact record in SQLite. Click `Generate Invoice` from this screen to immediately create a PDF and save the invoice record. Click `Clear` to reset the form.

## Generate Invoice

Use the `Generate Invoice` screen to create a PDF invoice. Enter:

- Client name
- Email
- Phone
- Address
- Service
- Amount due
- Amount paid

Then click `Generate PDF Invoice`.

The app will:

- Create a unique invoice number.
- Format a PDF invoice with invoice date, due date, client contact information, service, amount due, amount paid, and balance due.
- Save the PDF into the `invoices/` folder.
- Save the client and invoice records into `invoice_app.db`.
- Refresh the sidebar totals and invoice history.

Generated files are named like:

```text
INV-1001_client_name.pdf
```

## Invoice History

The `Invoice History` panel at the bottom lists recent invoices with:

- Invoice number
- Client name
- Amount
- Status

Each history row shows the invoice number, client, service, amount due, amount paid, balance, payment status, and an `Open PDF` button.

To update payment status on an existing invoice:

1. Open `Invoice History`.
2. Enter a payment amount in the `Payment` field for the invoice.
3. Click `Apply Payment` to add that payment to the current amount paid.
4. Click `Mark Paid` to set the invoice as fully paid.

When a payment is applied, the SQLite record is updated, the invoice status changes to `Unpaid`, `Partial`, or `Paid`, dashboard totals refresh, and the saved PDF is regenerated with the updated payment and balance.

## SQLite Database

The app stores records in:

```text
invoice_app.db
```

The database has two main tables:

- `clients`: name, email, phone, address, and created date.
- `invoices`: invoice number, linked client, service, amount due, amount paid, status, due date, PDF path, and created date.

The app also migrates old `invoices/invoice_history.json` data into SQLite the first time the database is created, as long as the invoice table is empty.

## Project Structure

```text
.
+-- assets/             # App images, icons, or branding assets
+-- invoices/           # Generated PDF invoice files
+-- invoice.py          # Currently unused; all runtime logic is in main.py
+-- invoice_app.db      # SQLite clients and invoices database
+-- main.py             # CustomTkinter app, SQLite, PDF generation, and history logic
+-- requirements.txt    # Python package requirements
+-- storage.py          # Currently unused; all runtime logic is in main.py
+-- README.md           # App usage guide
```

## Current Status

The project now runs through `main.py`. It supports sidebar navigation, client contact storage, SQLite-backed invoice records, formatted PDF invoice generation, payment tracking, balances due, saved invoice history, and opening previous PDFs from the history screen.
