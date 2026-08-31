# Utils Module

This directory contains application-wide utility functions and helper modules for FINANCELAM.

## Files

- `number_to_words.py`: French number-to-words conversion library with support for Algerian Dinars (DZD) and Centimes used in official invoices and receipts.
- `pdf_generator.py`: General PDF rendering engine using Qt's `QPrinter` and `QPainter` for printing styled accounting reports, partner statements, and receipts.
- `invoice_pdf_generator.py`: High-fidelity medical invoice PDF generator rendering standard patient invoices, analysis breakdown statements, and mutual convention invoices matching official laboratory templates.
