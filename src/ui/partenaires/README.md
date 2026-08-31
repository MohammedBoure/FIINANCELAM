# Partenaires Module (`src/ui/partenaires`)

This directory contains the user interface views and dialogs for managing clinical subcontractors (Sous-Traitants), mutual health conventions (Conventions / Œuvres Sociales), partner financial ledgers, and official multi-format partner invoicing.

## Files

- `__init__.py`: Package initialization.
- `partenaires_view.py`: Main container view integrating partner management and invoicing workflows.
- `dialogs.py`: Modal dialogs for adding/editing partners, general operations, and partner payments.
- `facture_dialog.py`: Comprehensive interactive multi-model invoicing dialog supporting Type 1 (Patient / Standard), Type 2 (Récapitulatif par Analyse), and Type 3 (Convention Mutuelle / Œuvre Sociale) with automatic recalculation and Excel paste support.
- `tabs/`: Sub-pages and navigation tabs for partner overviews, individual ledgers, and invoice center.
