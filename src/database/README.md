# Database Module (src/database)

This directory contains database managers, repository classes, and mathematical calculation modules for the FINANCELAM system.

## Files and Modules

- `__init__.py`: Exposes `ComptabiliteDataManager` and the global `data_manager` instance.
- `auth_manager.py`: User authentication, session management, and credential verification.
- `banque_manager.py`: Banking operations, SGA account statements, cheques, and encashment vouchers.
- `caisse_manager.py`: Daily cash register movements, safe box (Coffre) transactions, and cash closure matching.
- `dashboard_manager.py`: High-level aggregated statistics and analytical data for executive dashboards.
- `financial_calculations.py`: Pure, tested decimal mathematical calculation functions for cash closure and coffre summaries.
- `fournisseur_manager.py`: Supplier catalog, purchase invoices, payments, and monthly profitability summaries.
- `governance_manager.py`: Accounting period locks, reopening requests, and immutable audit logs.
- `hr_manager.py`: Human Resources records, employee management, daily attendance, shift logs, and payslips.
- `hr_policies.py`: Attendance penalty and payroll calculation policy rules.
- `init_db.py`: Standalone database and schema initialization script.
- `partenaire_manager.py`: Clinical subcontractors and mutual convention invoicing, delivery slips, and statements.
- `profitability_manager.py`: Inter-month profitability fund transfers, incoming/outgoing movement tracking, and allocations.
- `rapport_manager.py`: Reporting data aggregators and financial summary queries.
- `user_manager.py`: User account creation, role assignments, and permission management.
- `base/`: Database connection pooling, base configuration, schema initializer, and migration scripts.
