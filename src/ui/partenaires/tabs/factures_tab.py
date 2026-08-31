import os
import subprocess
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QPushButton, QMessageBox, QComboBox, QLineEdit, QFileDialog
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QColor

from database import data_manager
from ui.partenaires.facture_dialog import FactureDialog
try:
    from utils.invoice_pdf_generator import InvoicePdfGenerator
except ImportError:
    from src.utils.invoice_pdf_generator import InvoicePdfGenerator


_sentinel = object()


class FacturesPartenairesTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.month = None
        self.year = None
        self.selected_partner_id = None
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # -------------------------------------------------------------
        # 1. Action Toolbar & Filters
        # -------------------------------------------------------------
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.btn_new_facture = QPushButton("➕ Nouvelle Facture")
        self.btn_new_facture.setStyleSheet("background-color: #007572; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px;")
        self.btn_new_facture.clicked.connect(self.on_new_facture)

        self.btn_edit_facture = QPushButton("✏️ Modifier")
        self.btn_edit_facture.setStyleSheet("background-color: #f57c00; color: white; font-weight: bold; padding: 6px 12px; border-radius: 4px;")
        self.btn_edit_facture.clicked.connect(self.on_edit_facture)

        self.btn_print_facture = QPushButton("🖨️ Exporter PDF")
        self.btn_print_facture.setStyleSheet("background-color: #0288d1; color: white; font-weight: bold; padding: 6px 12px; border-radius: 4px;")
        self.btn_print_facture.clicked.connect(self.on_print_facture)

        self.btn_delete_facture = QPushButton("🗑️ Supprimer")
        self.btn_delete_facture.setStyleSheet("background-color: #d32f2f; color: white; font-weight: bold; padding: 6px 12px; border-radius: 4px;")
        self.btn_delete_facture.clicked.connect(self.on_delete_facture)

        self.btn_payment = QPushButton("💳 Enregistrer Règlement")
        self.btn_payment.setStyleSheet("background-color: #37474f; color: white; font-weight: bold; padding: 6px 12px; border-radius: 4px;")
        self.btn_payment.clicked.connect(self.on_add_payment)

        toolbar.addWidget(self.btn_new_facture)
        toolbar.addWidget(self.btn_edit_facture)
        toolbar.addWidget(self.btn_print_facture)
        toolbar.addWidget(self.btn_delete_facture)
        toolbar.addWidget(self.btn_payment)
        toolbar.addStretch()

        # Type Filter
        lbl_type = QLabel("Type:")
        lbl_type.setStyleSheet("font-weight: 500; color: #475569;")
        self.cb_filter_type = QComboBox()
        self.cb_filter_type.addItem("Tous les types", "TOUS")
        self.cb_filter_type.addItem("Patient / Standard", "PATIENT_STANDARD")
        self.cb_filter_type.addItem("Récap. par Analyse", "RECAP_ANALYSES")
        self.cb_filter_type.addItem("Convention Mutuelle", "MUTUELLE_CONVENTION")
        self.cb_filter_type.currentIndexChanged.connect(lambda: self.load_data())

        # Search box
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Rechercher facture, client...")
        self.txt_search.setFixedWidth(200)
        self.txt_search.textChanged.connect(lambda: self.load_data())

        toolbar.addWidget(lbl_type)
        toolbar.addWidget(self.cb_filter_type)
        toolbar.addWidget(self.txt_search)
        layout.addLayout(toolbar)

        # -------------------------------------------------------------
        # 2. Invoices List Table
        # -------------------------------------------------------------
        self.tbl_factures = QTableWidget()
        self.tbl_factures.setColumnCount(9)
        self.tbl_factures.setHorizontalHeaderLabels([
            "N° Facture", "Partenaire / Convention", "Modèle", "Date Facture", "Période",
            "Montant HT", "TVA", "Montant TTC", "Paiement"
        ])
        self.tbl_factures.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.tbl_factures.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeToContents)
        self.tbl_factures.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_factures.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl_factures.doubleClicked.connect(self.on_edit_facture)
        layout.addWidget(self.tbl_factures)

        # -------------------------------------------------------------
        # 3. Bottom Summary Totals Table
        # -------------------------------------------------------------
        self.tbl_totals = QTableWidget()
        self.tbl_totals.setColumnCount(9)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeToContents)
        self.tbl_totals.horizontalHeader().setVisible(False)
        self.tbl_totals.verticalHeader().setVisible(False)
        self.tbl_totals.setRowCount(1)
        self.tbl_totals.setFixedHeight(32)
        self.tbl_totals.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_totals.setStyleSheet("QTableWidget { border-top: none; background-color: #f8fafc; }")
        layout.addWidget(self.tbl_totals)

    def set_partner_filter(self, id_partenaire):
        self.selected_partner_id = id_partenaire
        self.load_data()

    def load_data(self, month=_sentinel, year=_sentinel):
        if month is not _sentinel:
            self.month = month
        if year is not _sentinel:
            self.year = year

        m = self.month
        y = self.year
        type_fac = self.cb_filter_type.currentData()
        search_txt = self.txt_search.text().strip() if hasattr(self, 'txt_search') else None

        factures = data_manager.partenaires.get_factures(
            id_partenaire=self.selected_partner_id,
            month=m,
            year=y,
            type_facture=type_fac,
            search=search_txt
        )

        self.tbl_factures.setRowCount(len(factures))
        tot_ht = 0.0
        tot_tva = 0.0
        tot_ttc = 0.0

        for i, row in enumerate(factures):
            fid = row['id_facture']
            num = str(row['numero_facture'])
            partner = str(row['nom_partenaire'])
            raw_type = row.get('type_facture', 'PATIENT_STANDARD')
            type_labels = {
                'PATIENT_STANDARD': 'Patient / Standard',
                'RECAP_ANALYSES': 'Récap. par Analyse',
                'MUTUELLE_CONVENTION': 'Convention Mutuelle'
            }
            type_display = type_labels.get(raw_type, raw_type)
            date_fac = str(row['date_facture'])
            
            p_deb = str(row['date_debut'] or '')
            p_fin = str(row['date_fin'] or '')
            if p_deb and p_fin:
                periode = f"{p_deb} au {p_fin}"
            elif p_deb:
                periode = p_deb
            else:
                periode = "-"

            m_ht = float(row['montant_ht'])
            m_tva = float(row['montant_tva'])
            m_ttc = float(row['montant_ttc'])
            statut = str(row['statut_paiement'] or 'NON_PAYE')

            tot_ht += m_ht
            tot_tva += m_tva
            tot_ttc += m_ttc

            item_num = QTableWidgetItem(num)
            item_num.setData(Qt.UserRole, fid)
            item_num.setFont(QFont("Arial", 9, QFont.Bold))

            item_ht = QTableWidgetItem(f"{m_ht:,.2f}".replace(',', ' ').replace('.', ','))
            item_tva = QTableWidgetItem(f"{m_tva:,.2f}".replace(',', ' ').replace('.', ','))
            item_ttc = QTableWidgetItem(f"{m_ttc:,.2f}".replace(',', ' ').replace('.', ','))
            item_ttc.setFont(QFont("Arial", 9, QFont.Bold))
            item_ttc.setForeground(QColor("#007572"))

            item_statut = QTableWidgetItem(statut)
            if statut == "PAYE":
                item_statut.setForeground(QColor("#2e7d32"))
            elif statut == "PARTIEL":
                item_statut.setForeground(QColor("#f57c00"))
            else:
                item_statut.setForeground(QColor("#d32f2f"))

            self.tbl_factures.setItem(i, 0, item_num)
            self.tbl_factures.setItem(i, 1, QTableWidgetItem(partner))
            self.tbl_factures.setItem(i, 2, QTableWidgetItem(type_display))
            self.tbl_factures.setItem(i, 3, QTableWidgetItem(date_fac))
            self.tbl_factures.setItem(i, 4, QTableWidgetItem(periode))
            self.tbl_factures.setItem(i, 5, item_ht)
            self.tbl_factures.setItem(i, 6, item_tva)
            self.tbl_factures.setItem(i, 7, item_ttc)
            self.tbl_factures.setItem(i, 8, item_statut)

        # Update Totals Row
        self.tbl_totals.clear()
        font_b = QFont("Arial", 9, QFont.Bold)
        item_tot_lbl = QTableWidgetItem("TOTAL FACTURES")
        item_tot_lbl.setFont(font_b)

        item_tot_ht = QTableWidgetItem(f"{tot_ht:,.2f}".replace(',', ' ').replace('.', ','))
        item_tot_ht.setFont(font_b)

        item_tot_tva = QTableWidgetItem(f"{tot_tva:,.2f}".replace(',', ' ').replace('.', ','))
        item_tot_tva.setFont(font_b)

        item_tot_ttc = QTableWidgetItem(f"{tot_ttc:,.2f}".replace(',', ' ').replace('.', ','))
        item_tot_ttc.setFont(font_b)
        item_tot_ttc.setForeground(QColor("#007572"))

        self.tbl_totals.setItem(0, 1, item_tot_lbl)
        self.tbl_totals.setItem(0, 5, item_tot_ht)
        self.tbl_totals.setItem(0, 6, item_tot_tva)
        self.tbl_totals.setItem(0, 7, item_tot_ttc)

    def on_new_facture(self, default_partner_id=None):
        pid = default_partner_id or self.selected_partner_id
        dlg = FactureDialog(self, id_partenaire=pid)
        if dlg.exec():
            self.load_data()

    def on_edit_facture(self):
        row = self.tbl_factures.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner une facture à modifier.")
            return

        fid = self.tbl_factures.item(row, 0).data(Qt.UserRole)
        if not fid:
            return

        record = data_manager.partenaires.get_facture(fid)
        if not record:
            return

        dlg = FactureDialog(self, record=record)
        if dlg.exec():
            self.load_data()

    def on_print_facture(self):
        row = self.tbl_factures.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner une facture à exporter en PDF.")
            return

        fid = self.tbl_factures.item(row, 0).data(Qt.UserRole)
        if not fid:
            return

        facture = data_manager.partenaires.get_facture(fid)
        if not facture:
            return

        partner = data_manager.partenaires.get_partner_info(facture['id_partenaire'])
        lignes = data_manager.partenaires.get_facture_lignes(fid)

        default_name = f"Facture_{facture['numero_facture'].replace('/', '_')}.pdf"
        file_path, _ = QFileDialog.getSaveFileName(self, "Exporter la Facture en PDF", default_name, "PDF Files (*.pdf)")
        if not file_path:
            return

        try:
            gen = InvoicePdfGenerator()
            gen.generate_invoice_pdf(file_path, facture, partner, lignes)
            QMessageBox.information(self, "Facture PDF", f"La facture PDF a été générée avec succès :\n{file_path}")
            if os.path.exists(file_path):
                os.startfile(file_path)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Échec de l'exportation PDF : {e}")

    def on_delete_facture(self):
        row = self.tbl_factures.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner une facture à supprimer.")
            return

        fid = self.tbl_factures.item(row, 0).data(Qt.UserRole)
        num = self.tbl_factures.item(row, 0).text()
        
        ans = QMessageBox.question(
            self, "Confirmation",
            f"Voulez-vous vraiment supprimer la facture N° {num} ?\nCela supprimera toutes ses lignes de prestations associées.",
            QMessageBox.Yes | QMessageBox.No
        )
        if ans == QMessageBox.Yes:
            success = data_manager.partenaires.delete_facture(fid)
            if success:
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur", "Impossible de supprimer la facture.")

    def on_add_payment(self):
        row = self.tbl_factures.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner une facture pour enregistrer un paiement.")
            return

        fid = self.tbl_factures.item(row, 0).data(Qt.UserRole)
        facture = data_manager.partenaires.get_facture(fid)
        if not facture:
            return

        from ui.partenaires.dialogs import PaiementPartenaireDialog
        dlg = PaiementPartenaireDialog(
            self, id_partenaire=facture['id_partenaire'], id_operation=facture.get('id_operation')
        )
        if dlg.exec():
            self.load_data()
