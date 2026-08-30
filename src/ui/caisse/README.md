# Caisse Module UI (`src/ui/caisse`)

This directory contains user interface views and modal dialogs for daily cash register management, safe box operations (Coffre), and register closures.

## Files and Modules

- `__init__.py`: Package initialization for the caisse UI module.
- `caisse_view.py`: Main container view for the Caisse & Coffre screen embedding tabs and permission filters.
- `dialogs.py`: Form dialogs for creating and editing Caisse movements, Coffre transactions, Caisse expenses, closures, and inter-month profitability transfers (`MouvementProfitabiliteDialog`).
- `tabs/`: Sub-tabs containing the specific interfaces for cash operations, safe summaries, additional inputs, expenses, and cash closures.
