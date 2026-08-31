# Settings Module (`src/ui/settings`)

This directory contains the user interface components for managing application configurations, report PDF visual models, laboratory tax & doctor credentials, and database connection profiles.

## Files

- `__init__.py`: Package initialization.
- `settings_view.py`: Main container view integrating configuration tabs with sidebar navigation.
- `pdf_config_tab.py`: Configuration interface for PDF headers, banner positioning, laboratory metadata (Doctor name, specialty, agrément, phone, email, NIF, NIS, AI, Bank, RIP), default invoice TVA percentage, and live A4 visual preview.
- `app_db_config_tab.py`: MySQL/MariaDB database host connection parameters, credentials management, testing, and database backup/restore interface.
