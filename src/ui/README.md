# User Interface Layer (`src/ui`)

This directory contains the PySide6 user interface components, views, dialogs, styles, and navigation widgets for FINANCELAM.

## Files and Subdirectories

- `main_window.py`: Main application window managing the collapsible navigation sidebar, stacked view switching, and user session controls.
- `base_dialog.py`: Base modal dialog class providing standard layout, action buttons, and form helpers.
- `table_helper.py`: Helper utilities for making QTableWidget instances editable and bound to database managers.
- `styles.qss` / `styles.py`: Application-wide Qt stylesheet definitions and custom UI color palettes.
- `activity/`: Audit trail and activity journal view.
- `banque/`: SGA bank statement, cheques, and encashment views.
- `caisse/`: Daily cash register, safe box operations, closures, and profitability transfers.
- `dashboard/`: Executive summary indicators, KPI cards, and financial charts.
- `donnees_base/`: Master lookup data and category management views.
- `fournisseurs/`: Supplier management, purchases, payments, and supplier statements.
- `hr/`: Employee master data, attendance tracking, and payslip generation.
- `partenaires/`: Subcontractors and convention relations views.
- `rapports/`: Financial reporting, monthly statements, and PDF export views.
- `settings/`: Application settings, database configuration, and system parameters.
- `users/`: User management and role permission administration views.
