# FINANCELAM Automated Test Suite (`tests`)

This directory contains automated unit and integration test suites for verifying database managers, calculation policies, governance rules, and services.

## Test Files

- `test_activity_log_service.py`: Tests for immutable activity logging, category filtering, and context tracking.
- `test_activity_migration.py`: Tests for audit trail schema migrations and historical log compatibility.
- `test_dashboard_manager.py`: Tests for 12-month annual balance matrix aggregation, revenue components, sample counts, and expense classifications.
- `test_excel_import_service.py`: Tests for Excel batch parsing, staged imports, and duplicate detection.
- `test_export_service.py`: Tests for official report export tracking and period linking.
- `test_financial_statistics.py`: Tests for comprehensive 4-quadrant financial statistics, decimal calculations, strategic safe balance, and snapshots.
- `test_governance_manager.py`: Tests for period lock checks, reopening requests, and role permissions.
- `test_hr_policies.py`: Tests for HR attendance, night/Friday shift rates, and payroll formulas.
- `test_profitability_movements.py`: Tests for inter-month profitability transfers (inflows, outflows, reste profitabilité, and carryovers).
- `test_user_manager.py`: Tests for user credentials, password hashing, and role permission assignments.
