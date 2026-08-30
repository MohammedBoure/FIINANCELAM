# Caisse Tabs (`src/ui/caisse/tabs`)

This directory contains individual sub-tab widgets embedded in the Caisse and Clôture views.

## Files and Modules

- `__init__.py`: Package initialization for caisse tab components.
- `caisse_coffre_tab.py`: Core multi-tab interface providing daily cash movements (`MOUVEMENT CAISSE`), safe box & profitability dashboard (`RÉSUMÉ COFFRE`) with `Profitabilité réel` and `MOUVEMENT PROFITABILITÉ` tables, additional safe inputs (`ENTRÉES SUPPLÉMENTAIRES`), safe withdrawals (`SORTIES COFFRE`), counter expenses (`DÉPENSES CAISSE`), and purchases (`Dépenses Achats`).
- `cloture_tab.py`: Cash register closing interface (`Clôture de Caisse`) for recording physical counts vs virtual totals, difference reconciliation, and cashier discrepancy tracking.
