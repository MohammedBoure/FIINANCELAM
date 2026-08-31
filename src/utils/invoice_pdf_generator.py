"""
Générateur de factures PDF pour FINANCELAM
Prend en charge 3 modèles officiels de factures :
1. Facture Patient / Médecine de Travail (Date Saisie, Patient, Analyses, Montant)
2. Facture Récapitulative par Analyse (N°, Analyses, Désignation, Quantité, Prix Unitaire, Montant HT)
3. Facture Convention Mutuelle / Œuvre Sociale (Date Saisie, N° Carte, Bénéficiaire, Patient, Analyses, Montant Mutuelle)
"""

import os
import json
import logging
from PySide6.QtGui import (
    QPainter, QPageSize, QPageLayout, QColor, QFont, QPixmap,
    QTextDocument, QAbstractTextDocumentLayout, QPen
)
from PySide6.QtCore import Qt, QRectF, QMarginsF, QSizeF
from PySide6.QtPrintSupport import QPrinter

try:
    from utils.number_to_words import amount_to_french_words
except ImportError:
    from src.utils.number_to_words import amount_to_french_words


class InvoicePdfGenerator:
    def __init__(self, settings_path="pdf_settings.json"):
        self.settings_path = settings_path
        self.settings = self.load_settings()

    def load_settings(self):
        defaults = {
            "theme_color": "#007572",
            "doc_title": "MODERNLAM",
            "doctor_name": "Dr Meskine Aicha épse Belafekir",
            "doctor_title": "Médecin spécialiste en biochimie médicale",
            "lab_name_ar": "مخبر التحاليل الطبية",
            "agrement": "Agrément N° 2024/08 DSP JIJEL",
            "phone": "07 95 22 25 28 / 034 47 37 37",
            "email": "modernlamjijel@gmail.com",
            "nif": "28718010082017701880",
            "nis": "199044040362037",
            "ai": "18010115654",
            "bank_name": "SOCIETE GENERALE",
            "rip": "00475017000761081",
            "default_tva": 9.0,
            "banner_height_cm": 4.8,
            "banner_path": "",
            "banner_img_x_cm": 0.0,
            "banner_img_y_cm": 0.0,
            "banner_img_w_cm": 21.0,
            "banner_img_h_cm": 4.8,
            "table_start_y_cm": 8.0,
            "footer_left_label": "Signature & Cachet de l'Agent",
            "footer_right_label": "Visa & Cachet de la Direction"
        }
        target_paths = [self.settings_path, "pdf_settings.json", "src/pdf_settings.json"]
        for p in target_paths:
            if os.path.exists(p):
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        return {**defaults, **data}
                except Exception as e:
                    logging.error(f"Error loading PDF settings from {p}: {e}")
        return defaults

    def format_amount(self, val):
        """Format number with space as thousand separator and 2 decimal places."""
        try:
            v = float(val or 0.0)
            formatted = f"{v:,.2f}".replace(",", " ").replace(".", ",")
            return formatted
        except Exception:
            return "0,00"

    def generate_invoice_pdf(self, output_path, facture, partner, lignes):
        """
        Generate a multi-page A4 invoice matching official laboratory templates.
        """
        s = self.settings
        theme_color = s.get('theme_color', "#007572")
        type_fac = facture.get('type_facture', 'PATIENT_STANDARD')

        # 1. Prepare Header Information
        doc_title = s.get('doc_title', 'MODERNLAM')
        lab_ar = s.get('lab_name_ar', 'مخبر التحاليل الطبية')
        doc_name = s.get('doctor_name', 'Dr Meskine Aicha épse Belafekir')
        doc_specialty = s.get('doctor_title', 'Médecin spécialiste en biochimie médicale')
        phone = s.get('phone', '07 95 22 25 28 / 034 47 37 37')
        email = s.get('email', 'modernlamjijel@gmail.com')
        agrement = s.get('agrement', 'Agrément N° 2024/08 DSP JIJEL')

        nif = s.get('nif', '')
        nis = s.get('nis', '')
        ai = s.get('ai', '')
        bank = s.get('bank_name', 'SOCIETE GENERALE')
        rip = s.get('rip', '')

        # Partner Information
        nom_partenaire = partner.get('nom_partenaire', 'CLIENT / PARTENAIRE')
        nif_partenaire = partner.get('tax_id_number') or partner.get('nif_partenaire') or ''
        addr_partenaire = partner.get('address_line1') or ''

        # Invoice Metadata
        num_facture = facture.get('numero_facture', '')
        date_facture = str(facture.get('date_facture', ''))
        date_debut = str(facture.get('date_debut', '')) if facture.get('date_debut') else ''
        date_fin = str(facture.get('date_fin', '')) if facture.get('date_fin') else ''
        taux_tva = float(facture.get('taux_tva', 9.0) or 9.0)
        montant_ht = float(facture.get('montant_ht', 0.0) or 0.0)
        montant_tva = float(facture.get('montant_tva', 0.0) or 0.0)
        montant_ttc = float(facture.get('montant_ttc', 0.0) or 0.0)
        montant_lettres = facture.get('montant_en_lettres') or amount_to_french_words(montant_ttc)

        # 2. Build HTML Table Rows based on Type
        rows_html = ""
        table_headers = ""

        if type_fac == 'PATIENT_STANDARD':
            table_headers = """
                <tr>
                    <th style="width: 18%; text-align: center;">Date Saisie</th>
                    <th style="width: 25%;">Patient</th>
                    <th style="width: 42%;">Analyses</th>
                    <th style="width: 15%; text-align: right;">Montant</th>
                </tr>
            """
            for row in lignes:
                date_s = str(row.get('date_saisie') or '-')
                patient = str(row.get('patient') or '')
                analyses = str(row.get('designation_analyse') or row.get('code_analyse') or '')
                m_ligne = self.format_amount(row.get('montant_ht', 0.0))
                rows_html += f"""
                <tr>
                    <td style="text-align: center;">{date_s}</td>
                    <td style="font-weight: bold;">{patient}</td>
                    <td style="font-size: 8.5pt;">{analyses}</td>
                    <td style="text-align: right; font-weight: bold;">{m_ligne}</td>
                </tr>
                """
        elif type_fac == 'RECAP_ANALYSES':
            table_headers = """
                <tr>
                    <th style="width: 6%; text-align: center;">N°</th>
                    <th style="width: 16%;">Analyses</th>
                    <th style="width: 40%;">Désignation</th>
                    <th style="width: 10%; text-align: center;">Quantité</th>
                    <th style="width: 13%; text-align: right;">Prix Unitaire</th>
                    <th style="width: 15%; text-align: right;">Montant HT</th>
                </tr>
            """
            for idx, row in enumerate(lignes):
                n_str = f"{idx + 1:02d}"
                code = str(row.get('code_analyse') or '')
                desig = str(row.get('designation_analyse') or code)
                qty = int(row.get('quantite', 1))
                pu = self.format_amount(row.get('prix_unitaire', 0.0))
                m_ligne = self.format_amount(row.get('montant_ht', 0.0))
                rows_html += f"""
                <tr>
                    <td style="text-align: center;">{n_str}</td>
                    <td style="font-weight: bold;">{code}</td>
                    <td>{desig}</td>
                    <td style="text-align: center;">{qty}</td>
                    <td style="text-align: right;">{pu}</td>
                    <td style="text-align: right; font-weight: bold;">{m_ligne}</td>
                </tr>
                """
        else:  # MUTUELLE_CONVENTION
            taux_cov_label = "Montant Mutuelle"
            if lignes and 'taux_couverture' in lignes[0] and float(lignes[0]['taux_couverture']) < 100:
                taux_cov_label = f"Montant Mutuelle {int(lignes[0]['taux_couverture'])}%"

            table_headers = f"""
                <tr>
                    <th style="width: 14%; text-align: center;">Date Saisie</th>
                    <th style="width: 15%; text-align: center;">N° Carte<br/>Traitement</th>
                    <th style="width: 18%;">Bénéficiaire</th>
                    <th style="width: 18%;">Patient</th>
                    <th style="width: 22%;">Analyses</th>
                    <th style="width: 13%; text-align: right;">{taux_cov_label}</th>
                </tr>
            """
            for row in lignes:
                date_s = str(row.get('date_saisie') or '-')
                carte = str(row.get('numero_carte') or '-')
                benef = str(row.get('beneficiaire') or '-')
                patient = str(row.get('patient') or '')
                analyses = str(row.get('designation_analyse') or row.get('code_analyse') or '')
                m_ligne = self.format_amount(row.get('montant_ht', 0.0))
                rows_html += f"""
                <tr>
                    <td style="text-align: center;">{date_s}</td>
                    <td style="text-align: center;">{carte}</td>
                    <td>{benef}</td>
                    <td style="font-weight: bold;">{patient}</td>
                    <td style="font-size: 8.5pt;">{analyses}</td>
                    <td style="text-align: right; font-weight: bold;">{m_ligne}</td>
                </tr>
                """

        # Format totals
        f_ht = self.format_amount(montant_ht)
        f_tva = self.format_amount(montant_tva)
        f_ttc = self.format_amount(montant_ttc)

        period_str = ""
        if date_debut and date_fin:
            period_str = f"<b>Du :</b> {date_debut} &nbsp;&nbsp;&nbsp;&nbsp; <b>Au :</b> {date_fin}"
        elif date_debut:
            period_str = f"<b>Date :</b> {date_debut}"

        # Lab left info block
        lab_info_rows = []
        if nif:
            lab_info_rows.append(f"<b>NIF :</b> {nif}")
        if nis:
            lab_info_rows.append(f"<b>NIS :</b> {nis}")
        if ai:
            lab_info_rows.append(f"<b>AI :</b> {ai}")
        if bank:
            lab_info_rows.append(f"<b>Banque :</b> {bank}")
        if rip:
            lab_info_rows.append(f"<b>N° Compte / RIB :</b> {rip}")
        lab_info_html = "<br/>".join(lab_info_rows)

        # Partner Box Block
        partner_box_content = f"<div style='font-size: 11pt; font-weight: bold; text-transform: uppercase;'>{nom_partenaire}</div>"
        if addr_partenaire:
            partner_box_content += f"<div style='font-size: 9pt; margin-top: 4px; color: #475569;'>{addr_partenaire}</div>"
        if nif_partenaire:
            partner_box_content += f"<div style='font-size: 9pt; margin-top: 2px; color: #475569;'>NIF: {nif_partenaire}</div>"

        # 3. Assemble Full HTML Document
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8"/>
        <style>
            body {{
                font-family: Arial, Helvetica, sans-serif;
                font-size: 9.5pt;
                color: #0f172a;
                margin: 0;
                padding: 0;
            }}
            .header-banner {{
                text-align: center;
                border-bottom: 2px solid {theme_color};
                padding-bottom: 8px;
                margin-bottom: 12px;
            }}
            .header-title-fr {{
                font-size: 13pt;
                font-weight: bold;
                color: {theme_color};
                letter-spacing: 1px;
            }}
            .header-title-ar {{
                font-size: 12pt;
                font-weight: bold;
                color: {theme_color};
                direction: rtl;
                margin-top: 2px;
            }}
            .header-doctor {{
                font-size: 10.5pt;
                font-weight: bold;
                color: #1e293b;
                margin-top: 3px;
            }}
            .header-specialty {{
                font-size: 8.5pt;
                color: #475569;
            }}
            .header-contacts {{
                font-size: 8pt;
                color: #64748b;
                margin-top: 3px;
            }}
            .info-grid {{
                width: 100%;
                margin-bottom: 12px;
            }}
            .partner-card {{
                border: 1.5px solid #334155;
                padding: 10px 14px;
                background-color: #f8fafc;
                min-height: 55px;
            }}
            .invoice-title {{
                font-size: 12.5pt;
                font-weight: bold;
                text-decoration: underline;
                margin-top: 6px;
                margin-bottom: 4px;
                color: #0f172a;
            }}
            table.items-table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 8px;
                margin-bottom: 12px;
            }}
            table.items-table th {{
                background-color: #f1f5f9;
                color: #0f172a;
                font-weight: bold;
                border: 1px solid #94a3b8;
                padding: 6px 5px;
                font-size: 9pt;
            }}
            table.items-table td {{
                border: 1px solid #cbd5e1;
                padding: 5px 6px;
                font-size: 9pt;
            }}
            .summary-table {{
                width: 42%;
                border-collapse: collapse;
                float: right;
                margin-top: 4px;
            }}
            .summary-table td {{
                border: 1.5px solid #334155;
                padding: 6px 8px;
                font-size: 9.5pt;
            }}
            .amount-words-box {{
                width: 54%;
                float: left;
                margin-top: 6px;
                font-size: 9pt;
                line-height: 1.4;
            }}
        </style>
        </head>
        <body>
            <!-- Top Laboratory Header -->
            <div class="header-banner">
                <div class="header-title-fr">LABORATOIRE D'ANALYSES MEDICALES</div>
                <div class="header-title-ar">{lab_ar}</div>
                <div class="header-doctor">{doc_name}</div>
                <div class="header-specialty">{doc_specialty}</div>
                <div class="header-contacts">Tel : {phone} &nbsp;|&nbsp; Email : {email} &nbsp;|&nbsp; {agrement}</div>
            </div>

            <!-- Two-Column Meta & Client Box -->
            <table class="info-grid">
                <tr>
                    <td style="width: 48%; vertical-align: top; font-size: 9pt; line-height: 1.5;">
                        {lab_info_html}
                    </td>
                    <td style="width: 52%; vertical-align: top; padding-left: 15px;">
                        <div class="partner-card">
                            {partner_box_content}
                        </div>
                    </td>
                </tr>
            </table>

            <!-- Invoice Title & Period Range -->
            <div class="invoice-title">Facture N° : {num_facture}</div>
            <table style="width: 100%; margin-bottom: 6px; font-size: 9pt;">
                <tr>
                    <td style="width: 60%;">{period_str}</td>
                    <td style="width: 40%; text-align: right;"><b>Editée le :</b> {date_facture}</td>
                </tr>
            </table>

            <!-- Items Table -->
            <table class="items-table">
                <thead>
                    {table_headers}
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>

            <!-- Financial Summary & Amount in Words -->
            <div style="width: 100%; margin-top: 10px; page-break-inside: avoid;">
                <table style="width: 100%;">
                    <tr>
                        <td style="width: 55%; vertical-align: top; padding-right: 15px;">
                            <div style="font-size: 9pt; color: #1e293b;">
                                <u>Arrêter la présente facture à la somme de :</u><br/>
                                <div style="font-weight: bold; margin-top: 4px; font-size: 9.5pt;">{montant_lettres}</div>
                            </div>
                        </td>
                        <td style="width: 45%; vertical-align: top;">
                            <table style="width: 100%; border-collapse: collapse; border: 1.5px solid #334155;">
                                <tr>
                                    <td style="padding: 5px 8px; font-weight: bold; border-bottom: 1px solid #cbd5e1; background-color: #f8fafc;">Total HT :</td>
                                    <td style="padding: 5px 8px; text-align: right; font-weight: bold; border-bottom: 1px solid #cbd5e1;">{f_ht}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 5px 8px; font-weight: bold; border-bottom: 1.5px solid #334155; background-color: #f8fafc;">TVA ({int(taux_tva)}%) :</td>
                                    <td style="padding: 5px 8px; text-align: right; font-weight: bold; border-bottom: 1.5px solid #334155;">{f_tva}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 6px 8px; font-weight: bold; background-color: #f1f5f9; font-size: 10.5pt;">Total TTC :</td>
                                    <td style="padding: 6px 8px; text-align: right; font-weight: bold; background-color: #f1f5f9; font-size: 10.5pt; color: {theme_color};">{f_ttc}</td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                </table>
            </div>

            <!-- Signature Area -->
            <div style="margin-top: 30px; width: 100%; page-break-inside: avoid;">
                <table style="width: 100%; font-size: 9pt; font-weight: bold; color: #475569;">
                    <tr>
                        <td style="width: 50%; text-align: left;">{s.get('footer_left_label', "Signature & Cachet de l'Agent")}</td>
                        <td style="width: 50%; text-align: right;">{s.get('footer_right_label', 'Visa & Cachet de la Direction')}</td>
                    </tr>
                </table>
            </div>
        </body>
        </html>
        """

        # 4. Print with QPrinter & QPainter
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(output_path)

        page_layout = QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(12, 12, 12, 12))
        printer.setPageLayout(page_layout)

        doc = QTextDocument()
        doc.setHtml(full_html)
        doc.setPageSize(QSizeF(printer.pageRect(QPrinter.Point).size()))

        doc.print_(printer)
        return output_path
