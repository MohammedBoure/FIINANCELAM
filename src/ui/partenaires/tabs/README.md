# Partenaires Tabs Module (`src/ui/partenaires/tabs`)

This directory contains modular tab implementations for the Partner Management and Invoicing Center.

## Files

- `__init__.py`: Package initialization.
- `sous_traitants_tab.py`: Central interactive partner view offering navigation pills across All Partners, Subcontractors, Conventions, Individual Ledgers (`PartnerDetailWidget`), and Invoices (`FacturesPartenairesTab`).
- `factures_tab.py`: Official invoice management center providing search, multi-type filtering, invoice creation (`+ Nouvelle Facture`), modification, deletion, PDF generation, and payment registration.
- `operations_tab.py`: Flat financial operations log for legacy compatibility and lump-sum partner billing entries.
- `liste_tab.py`: Simple partner master directory view.
