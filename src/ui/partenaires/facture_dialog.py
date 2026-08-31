import datetime
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QDoubleSpinBox, QDateEdit, QTextEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QGroupBox, QFormLayout,
    QCheckBox, QFileDialog, QCompleter
)
from PySide6.QtCore import Qt, QDate, QStringListModel
from PySide6.QtGui import QFont, QColor

from database import data_manager
try:
    from utils.number_to_words import amount_to_french_words
    from utils.invoice_pdf_generator import InvoicePdfGenerator
except ImportError:
    from src.utils.number_to_words import amount_to_french_words
    from src.utils.invoice_pdf_generator import InvoicePdfGenerator


class FactureDialog(QDialog):
    def __init__(self, parent=None, record=None, id_partenaire=None, default_type=None):
        super().__init__(parent)
        self.record = record
        self.id_partenaire_init = id_partenaire
        self.default_type = default_type or "PATIENT_STANDARD"
        
        self.setWindowTitle("Modifier la Facture" if record else "Nouvelle Facture Partenaire / Convention")
        self.resize(1000, 700)
        self.setMinimumSize(850, 600)
        
        self.pdf_settings = self.load_pdf_settings()
        self.analyses_catalog = data_manager.partenaires.get_analyses_catalog()
        
        self.setup_ui()
        
        if record:
            self.load_record_data()
        else:
            self.init_new_facture()

    def load_pdf_settings(self):
        try:
            gen = InvoicePdfGenerator()
            return gen.settings
        except Exception:
            return {"default_tva": 9.0}

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)

        # -------------------------------------------------------------
        # 1. Header Information GroupBox
        # -------------------------------------------------------------
        grp_header = QGroupBox("Informations Générales de la Facture")
        lay_header = QHBoxLayout(grp_header)
        lay_header.setSpacing(15)

        form_left = QFormLayout()
        self.cb_partenaire = QComboBox()
        self.load_partenaires()
        self.cb_type_facture = QComboBox()
        self.cb_type_facture.addItem("1. Facture Patient / Médecine de Travail", "PATIENT_STANDARD")
        self.cb_type_facture.addItem("2. Facture Récapitulative par Analyse (Quantité & PU)", "RECAP_ANALYSES")
        self.cb_type_facture.addItem("3. Facture Convention Mutuelle / Œuvre Sociale", "MUTUELLE_CONVENTION")
        self.cb_type_facture.currentIndexChanged.connect(self.on_type_changed)

        self.txt_num_facture = QLineEdit()
        self.txt_num_facture.setPlaceholderText("Ex: 2026/001")

        form_left.addRow("Partenaire / Convention :", self.cb_partenaire)
        form_left.addRow("Modèle de Facture :", self.cb_type_facture)
        form_left.addRow("N° de Facture :", self.txt_num_facture)

        form_right = QFormLayout()
        self.dt_facture = QDateEdit(QDate.currentDate())
        self.dt_facture.setCalendarPopup(True)
        self.dt_facture.setDisplayFormat("dd/MM/yyyy")

        lay_period = QHBoxLayout()
        self.dt_debut = QDateEdit(QDate.currentDate())
        self.dt_debut.setCalendarPopup(True)
        self.dt_debut.setDisplayFormat("dd/MM/yyyy")
        self.dt_fin = QDateEdit(QDate.currentDate())
        self.dt_fin.setCalendarPopup(True)
        self.dt_fin.setDisplayFormat("dd/MM/yyyy")
        lay_period.addWidget(QLabel("Du:"))
        lay_period.addWidget(self.dt_debut)
        lay_period.addWidget(QLabel("Au:"))
        lay_period.addWidget(self.dt_fin)

        self.sp_tva = QDoubleSpinBox()
        self.sp_tva.setRange(0.0, 100.0)
        self.sp_tva.setValue(float(self.pdf_settings.get('default_tva', 9.0)))
        self.sp_tva.setSuffix(" %")
        self.sp_tva.valueChanged.connect(self.recalculate_totals)

        form_right.addRow("Date d'Édition :", self.dt_facture)
        form_right.addRow("Période Facturée :", lay_period)
        form_right.addRow("Taux TVA :", self.sp_tva)

        lay_header.addLayout(form_left, stretch=1)
        lay_header.addLayout(form_right, stretch=1)
        main_layout.addWidget(grp_header)

        # -------------------------------------------------------------
        # 2. Line Items Table & Toolbar
        # -------------------------------------------------------------
        grp_table = QGroupBox("Détail des Prestations / Lignes de Facture")
        lay_table = QVBoxLayout(grp_table)

        table_bar = QHBoxLayout()
        self.btn_add_row = QPushButton("➕ Ajouter une Ligne")
        self.btn_add_row.setStyleSheet("background-color: #007572; color: white; font-weight: bold; padding: 5px 12px; border-radius: 4px;")
        self.btn_add_row.clicked.connect(self.add_empty_row)

        self.btn_del_row = QPushButton("🗑️ Supprimer Ligne")
        self.btn_del_row.setStyleSheet("background-color: #d32f2f; color: white; font-weight: bold; padding: 5px 12px; border-radius: 4px;")
        self.btn_del_row.clicked.connect(self.delete_current_row)

        self.btn_paste = QPushButton("📋 Coller depuis Presse-papiers / Excel")
        self.btn_paste.setStyleSheet("background-color: #37474f; color: white; font-weight: bold; padding: 5px 12px; border-radius: 4px;")
        self.btn_paste.clicked.connect(self.paste_from_clipboard)

        table_bar.addWidget(self.btn_add_row)
        table_bar.addWidget(self.btn_del_row)
        table_bar.addWidget(self.btn_paste)
        table_bar.addStretch()

        self.tbl_items = QTableWidget()
        self.tbl_items.setStyleSheet("QTableWidget { gridline-color: #cfd8dc; } QHeaderView::section { background-color: #f1f5f9; font-weight: bold; }")
        self.tbl_items.cellChanged.connect(self.on_cell_changed)
        
        lay_table.addLayout(table_bar)
        lay_table.addWidget(self.tbl_items)
        main_layout.addWidget(grp_table, stretch=1)

        # -------------------------------------------------------------
        # 3. Totals & Notes Section
        # -------------------------------------------------------------
        grp_totals = QGroupBox("Totaux & Arrêté en Toutes Lettres")
        lay_totals = QHBoxLayout(grp_totals)

        lay_left_totals = QVBoxLayout()
        self.lbl_montant_lettres = QLabel("Trois mille trois cent vingt-quatre dinars algériens et cinquante centimes")
        self.lbl_montant_lettres.setWordWrap(True)
        self.lbl_montant_lettres.setStyleSheet("font-weight: bold; color: #007572; font-size: 11px; padding: 4px;")

        self.chk_sync_op = QCheckBox("Synchroniser avec le compte de résultat & opérations partenaires")
        self.chk_sync_op.setChecked(True)

        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText("Observations / Remarques complémentaires...")

        lay_left_totals.addWidget(QLabel("<b>Arrêter la présente facture à la somme de :</b>"))
        lay_left_totals.addWidget(self.lbl_montant_lettres)
        lay_left_totals.addWidget(self.txt_notes)
        lay_left_totals.addWidget(self.chk_sync_op)
        lay_totals.addLayout(lay_left_totals, stretch=2)

        form_totals = QFormLayout()
        self.val_total_ht = QLabel("0,00 DA")
        self.val_total_ht.setStyleSheet("font-size: 13px; font-weight: bold;")
        self.val_total_tva = QLabel("0,00 DA")
        self.val_total_tva.setStyleSheet("font-size: 13px; font-weight: bold;")
        self.val_total_ttc = QLabel("0,00 DA")
        self.val_total_ttc.setStyleSheet("font-size: 15px; font-weight: bold; color: #007572;")

        form_totals.addRow("Total HT :", self.val_total_ht)
        form_totals.addRow("Total TVA :", self.val_total_tva)
        form_totals.addRow("Total TTC :", self.val_total_ttc)
        lay_totals.addLayout(form_totals, stretch=1)
        main_layout.addWidget(grp_totals)

        # -------------------------------------------------------------
        # 4. Action Buttons (Save, Print, Cancel)
        # -------------------------------------------------------------
        btn_box = QHBoxLayout()
        self.btn_print = QPushButton("🖨️ Enregistrer & Exporter PDF")
        self.btn_print.setStyleSheet("background-color: #0288d1; color: white; font-weight: bold; padding: 8px 16px; border-radius: 4px;")
        self.btn_print.clicked.connect(self.save_and_print)

        self.btn_save = QPushButton("💾 Enregistrer la Facture")
        self.btn_save.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 8px 16px; border-radius: 4px;")
        self.btn_save.clicked.connect(self.save_data)

        self.btn_cancel = QPushButton("Annuler")
        self.btn_cancel.setStyleSheet("background-color: #78909c; color: white; font-weight: bold; padding: 8px 16px; border-radius: 4px;")
        self.btn_cancel.clicked.connect(self.reject)

        btn_box.addWidget(self.btn_print)
        btn_box.addStretch()
        btn_box.addWidget(self.btn_save)
        btn_box.addWidget(self.btn_cancel)
        main_layout.addLayout(btn_box)

        # Setup table headers for initial type
        self.setup_table_columns()

    def load_partenaires(self):
        parts = data_manager.partenaires.get_partenaires()
        self.cb_partenaire.clear()
        for p in parts:
            label = f"{p['nom_partenaire']} ({p['type_partenaire']})"
            self.cb_partenaire.addItem(label, p['id_partenaire'])

    def init_new_facture(self):
        if self.id_partenaire_init:
            idx = self.cb_partenaire.findData(self.id_partenaire_init)
            if idx >= 0:
                self.cb_partenaire.setCurrentIndex(idx)
        
        idx_type = self.cb_type_facture.findData(self.default_type)
        if idx_type >= 0:
            self.cb_type_facture.setCurrentIndex(idx_type)

        next_num = data_manager.partenaires.get_next_invoice_number(datetime.date.today().year)
        self.txt_num_facture.setText(next_num)
        self.add_empty_row()

    def setup_table_columns(self):
        self.tbl_items.blockSignals(True)
        type_fac = self.cb_type_facture.currentData()
        
        if type_fac == "PATIENT_STANDARD":
            headers = ["Date Saisie", "Patient", "Analyses", "Montant HT"]
            self.tbl_items.setColumnCount(4)
            self.tbl_items.setHorizontalHeaderLabels(headers)
            header = self.tbl_items.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.Interactive)
            header.setSectionResizeMode(2, QHeaderView.Stretch)
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        elif type_fac == "RECAP_ANALYSES":
            headers = ["N°", "Code Analyse", "Désignation", "Quantité", "Prix Unitaire", "Montant HT"]
            self.tbl_items.setColumnCount(6)
            self.tbl_items.setHorizontalHeaderLabels(headers)
            header = self.tbl_items.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(2, QHeaderView.Stretch)
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        else:  # MUTUELLE_CONVENTION
            headers = ["Date Saisie", "N° Carte Traitement", "Bénéficiaire", "Patient", "Analyses", "Taux (%)", "Montant Mutuelle"]
            self.tbl_items.setColumnCount(7)
            self.tbl_items.setHorizontalHeaderLabels(headers)
            header = self.tbl_items.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(2, QHeaderView.Interactive)
            header.setSectionResizeMode(3, QHeaderView.Interactive)
            header.setSectionResizeMode(4, QHeaderView.Stretch)
            header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
            header.setSectionResizeMode(6, QHeaderView.ResizeToContents)

        self.tbl_items.blockSignals(False)

    def on_type_changed(self):
        # Save existing data if possible, then reconstruct columns
        lines = self.extract_lines_from_table()
        self.setup_table_columns()
        self.populate_table_with_lines(lines)

    def add_empty_row(self):
        self.tbl_items.blockSignals(True)
        r = self.tbl_items.rowCount()
        self.tbl_items.insertRow(r)
        type_fac = self.cb_type_facture.currentData()

        today_str = QDate.currentDate().toString("dd/MM/yyyy")
        if type_fac == "PATIENT_STANDARD":
            self.tbl_items.setItem(r, 0, QTableWidgetItem(f"{today_str}-{r+1:03d}"))
            self.tbl_items.setItem(r, 1, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 2, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 3, QTableWidgetItem("0.00"))
        elif type_fac == "RECAP_ANALYSES":
            self.tbl_items.setItem(r, 0, QTableWidgetItem(f"{r+1:02d}"))
            self.tbl_items.setItem(r, 1, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 2, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 3, QTableWidgetItem("1"))
            self.tbl_items.setItem(r, 4, QTableWidgetItem("0.00"))
            self.tbl_items.setItem(r, 5, QTableWidgetItem("0.00"))
        else:  # MUTUELLE_CONVENTION
            self.tbl_items.setItem(r, 0, QTableWidgetItem(f"{today_str}-{r+1:03d}"))
            self.tbl_items.setItem(r, 1, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 2, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 3, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 4, QTableWidgetItem(""))
            self.tbl_items.setItem(r, 5, QTableWidgetItem("50"))
            self.tbl_items.setItem(r, 6, QTableWidgetItem("0.00"))

        self.tbl_items.blockSignals(False)
        self.recalculate_totals()

    def delete_current_row(self):
        r = self.tbl_items.currentRow()
        if r >= 0:
            self.tbl_items.removeRow(r)
            self.recalculate_totals()

    def on_cell_changed(self, row, col):
        type_fac = self.cb_type_facture.currentData()
        self.tbl_items.blockSignals(True)
        try:
            if type_fac == "RECAP_ANALYSES":
                # Auto-fill designation and price if code entered
                if col == 1:
                    code_item = self.tbl_items.item(row, 1)
                    if code_item:
                        code_txt = code_item.text().strip().upper()
                        code_item.setText(code_txt)
                        for a in self.analyses_catalog:
                            if a['code_analyse'].upper() == code_txt:
                                if not self.tbl_items.item(row, 2) or not self.tbl_items.item(row, 2).text():
                                    self.tbl_items.setItem(row, 2, QTableWidgetItem(a['designation']))
                                if not self.tbl_items.item(row, 4) or float(self.tbl_items.item(row, 4).text() or 0) == 0:
                                    self.tbl_items.setItem(row, 4, QTableWidgetItem(f"{float(a['prix_unitaire']):.2f}"))
                                break
                
                # Recalculate line total: Qty * PU
                qty = float(self.tbl_items.item(row, 3).text() if self.tbl_items.item(row, 3) else 1.0)
                pu = float(self.tbl_items.item(row, 4).text() if self.tbl_items.item(row, 4) else 0.0)
                m_ht = qty * pu
                self.tbl_items.setItem(row, 5, QTableWidgetItem(f"{m_ht:.2f}"))
            elif type_fac == "MUTUELLE_CONVENTION":
                # If patient empty, sync with beneficiary
                if col == 2:
                    b_item = self.tbl_items.item(row, 2)
                    p_item = self.tbl_items.item(row, 3)
                    if b_item and (not p_item or not p_item.text().strip()):
                        self.tbl_items.setItem(row, 3, QTableWidgetItem(b_item.text()))
        except Exception:
            pass
        finally:
            self.tbl_items.blockSignals(False)

        self.recalculate_totals()

    def recalculate_totals(self):
        type_fac = self.cb_type_facture.currentData()
        tot_ht = 0.0
        
        for r in range(self.tbl_items.rowCount()):
            try:
                if type_fac == "PATIENT_STANDARD":
                    item = self.tbl_items.item(r, 3)
                elif type_fac == "RECAP_ANALYSES":
                    item = self.tbl_items.item(r, 5)
                else:  # MUTUELLE_CONVENTION
                    item = self.tbl_items.item(r, 6)
                if item and item.text():
                    tot_ht += float(item.text().replace(',', '.').replace(' ', ''))
            except Exception:
                pass

        tva_rate = self.sp_tva.value()
        tot_tva = tot_ht * (tva_rate / 100.0)
        tot_ttc = tot_ht + tot_tva

        self.val_total_ht.setText(f"{tot_ht:,.2f} DA".replace(',', ' ').replace('.', ','))
        self.val_total_tva.setText(f"{tot_tva:,.2f} DA".replace(',', ' ').replace('.', ','))
        self.val_total_ttc.setText(f"{tot_ttc:,.2f} DA".replace(',', ' ').replace('.', ','))

        words = amount_to_french_words(tot_ttc)
        self.lbl_montant_lettres.setText(words)

    def extract_lines_from_table(self):
        lines = []
        type_fac = self.cb_type_facture.currentData()

        for r in range(self.tbl_items.rowCount()):
            line = {"numero_ordre": r + 1}
            try:
                if type_fac == "PATIENT_STANDARD":
                    line['date_saisie'] = self.tbl_items.item(r, 0).text() if self.tbl_items.item(r, 0) else ''
                    line['patient'] = self.tbl_items.item(r, 1).text() if self.tbl_items.item(r, 1) else ''
                    line['designation_analyse'] = self.tbl_items.item(r, 2).text() if self.tbl_items.item(r, 2) else ''
                    val_str = self.tbl_items.item(r, 3).text() if self.tbl_items.item(r, 3) else '0'
                    line['montant_ht'] = float(val_str.replace(',', '.').replace(' ', '') or 0.0)
                    line['quantite'] = 1.0
                    line['prix_unitaire'] = line['montant_ht']
                    line['taux_couverture'] = 100.0
                elif type_fac == "RECAP_ANALYSES":
                    line['numero_ordre'] = int(self.tbl_items.item(r, 0).text() if self.tbl_items.item(r, 0) else r + 1)
                    line['code_analyse'] = self.tbl_items.item(r, 1).text() if self.tbl_items.item(r, 1) else ''
                    line['designation_analyse'] = self.tbl_items.item(r, 2).text() if self.tbl_items.item(r, 2) else ''
                    line['quantite'] = float(self.tbl_items.item(r, 3).text() if self.tbl_items.item(r, 3) else 1.0)
                    line['prix_unitaire'] = float(self.tbl_items.item(r, 4).text() if self.tbl_items.item(r, 4) else 0.0)
                    line['montant_ht'] = float(self.tbl_items.item(r, 5).text() if self.tbl_items.item(r, 5) else line['quantite'] * line['prix_unitaire'])
                    line['taux_couverture'] = 100.0
                else:  # MUTUELLE_CONVENTION
                    line['date_saisie'] = self.tbl_items.item(r, 0).text() if self.tbl_items.item(r, 0) else ''
                    line['numero_carte'] = self.tbl_items.item(r, 1).text() if self.tbl_items.item(r, 1) else ''
                    line['beneficiaire'] = self.tbl_items.item(r, 2).text() if self.tbl_items.item(r, 2) else ''
                    line['patient'] = self.tbl_items.item(r, 3).text() if self.tbl_items.item(r, 3) else ''
                    line['designation_analyse'] = self.tbl_items.item(r, 4).text() if self.tbl_items.item(r, 4) else ''
                    line['taux_couverture'] = float(self.tbl_items.item(r, 5).text() if self.tbl_items.item(r, 5) else 50.0)
                    val_str = self.tbl_items.item(r, 6).text() if self.tbl_items.item(r, 6) else '0'
                    line['montant_ht'] = float(val_str.replace(',', '.').replace(' ', '') or 0.0)
                    line['quantite'] = 1.0
                    line['prix_unitaire'] = line['montant_ht']
            except Exception:
                pass
            lines.append(line)
        return lines

    def populate_table_with_lines(self, lines):
        self.tbl_items.blockSignals(True)
        self.tbl_items.setRowCount(len(lines))
        type_fac = self.cb_type_facture.currentData()

        for r, line in enumerate(lines):
            if type_fac == "PATIENT_STANDARD":
                self.tbl_items.setItem(r, 0, QTableWidgetItem(str(line.get('date_saisie', ''))))
                self.tbl_items.setItem(r, 1, QTableWidgetItem(str(line.get('patient', ''))))
                self.tbl_items.setItem(r, 2, QTableWidgetItem(str(line.get('designation_analyse', '') or line.get('code_analyse', ''))))
                self.tbl_items.setItem(r, 3, QTableWidgetItem(f"{float(line.get('montant_ht', 0.0)):.2f}"))
            elif type_fac == "RECAP_ANALYSES":
                self.tbl_items.setItem(r, 0, QTableWidgetItem(f"{r+1:02d}"))
                self.tbl_items.setItem(r, 1, QTableWidgetItem(str(line.get('code_analyse', ''))))
                self.tbl_items.setItem(r, 2, QTableWidgetItem(str(line.get('designation_analyse', ''))))
                self.tbl_items.setItem(r, 3, QTableWidgetItem(str(int(line.get('quantite', 1)))))
                self.tbl_items.setItem(r, 4, QTableWidgetItem(f"{float(line.get('prix_unitaire', 0.0)):.2f}"))
                self.tbl_items.setItem(r, 5, QTableWidgetItem(f"{float(line.get('montant_ht', 0.0)):.2f}"))
            else:  # MUTUELLE_CONVENTION
                self.tbl_items.setItem(r, 0, QTableWidgetItem(str(line.get('date_saisie', ''))))
                self.tbl_items.setItem(r, 1, QTableWidgetItem(str(line.get('numero_carte', ''))))
                self.tbl_items.setItem(r, 2, QTableWidgetItem(str(line.get('beneficiaire', ''))))
                self.tbl_items.setItem(r, 3, QTableWidgetItem(str(line.get('patient', ''))))
                self.tbl_items.setItem(r, 4, QTableWidgetItem(str(line.get('designation_analyse', '') or line.get('code_analyse', ''))))
                self.tbl_items.setItem(r, 5, QTableWidgetItem(str(int(line.get('taux_couverture', 50)))))
                self.tbl_items.setItem(r, 6, QTableWidgetItem(f"{float(line.get('montant_ht', 0.0)):.2f}"))

        self.tbl_items.blockSignals(False)
        self.recalculate_totals()

    def paste_from_clipboard(self):
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            QMessageBox.information(self, "Information", "Le presse-papiers est vide.")
            return

        rows = text.strip().split('\n')
        self.tbl_items.blockSignals(True)
        type_fac = self.cb_type_facture.currentData()
        
        for row_str in rows:
            if not row_str.strip():
                continue
            cols = [c.strip() for c in row_str.split('\t')]
            r = self.tbl_items.rowCount()
            self.tbl_items.insertRow(r)
            
            for c_idx, val in enumerate(cols):
                if c_idx < self.tbl_items.columnCount():
                    self.tbl_items.setItem(r, c_idx, QTableWidgetItem(val))

        self.tbl_items.blockSignals(False)
        self.recalculate_totals()

    def load_record_data(self):
        f = self.record
        idx_p = self.cb_partenaire.findData(f.get('id_partenaire'))
        if idx_p >= 0:
            self.cb_partenaire.setCurrentIndex(idx_p)
            
        type_fac = f.get('type_facture', 'PATIENT_STANDARD')
        idx_t = self.cb_type_facture.findData(type_fac)
        if idx_t >= 0:
            self.cb_type_facture.setCurrentIndex(idx_t)
            
        self.txt_num_facture.setText(f.get('numero_facture', ''))
        if f.get('date_facture'):
            self.dt_facture.setDate(QDate.fromString(str(f.get('date_facture')), "yyyy-MM-dd"))
        if f.get('date_debut'):
            self.dt_debut.setDate(QDate.fromString(str(f.get('date_debut')), "yyyy-MM-dd"))
        if f.get('date_fin'):
            self.dt_fin.setDate(QDate.fromString(str(f.get('date_fin')), "yyyy-MM-dd"))
            
        self.sp_tva.setValue(float(f.get('taux_tva', 9.0) or 9.0))
        self.txt_notes.setText(f.get('notes', '') or '')
        self.chk_sync_op.setChecked(f.get('id_operation') is not None)

        lignes = data_manager.partenaires.get_facture_lignes(f['id_facture'])
        self.populate_table_with_lines(lignes)

    def save_data(self):
        id_partenaire = self.cb_partenaire.currentData()
        if not id_partenaire:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner un partenaire.")
            return False

        num_facture = self.txt_num_facture.text().strip()
        if not num_facture:
            QMessageBox.warning(self, "Attention", "Le numéro de facture est requis.")
            return False

        lignes = self.extract_lines_from_table()
        if not lignes:
            QMessageBox.warning(self, "Attention", "Veuillez ajouter au moins une ligne de prestation.")
            return False

        type_facture = self.cb_type_facture.currentData()
        date_facture = self.dt_facture.date().toString("yyyy-MM-dd")
        date_debut = self.dt_debut.date().toString("yyyy-MM-dd")
        date_fin = self.dt_fin.date().toString("yyyy-MM-dd")
        taux_tva = self.sp_tva.value()

        tot_ht = sum(line['montant_ht'] for line in lignes)
        tot_tva = tot_ht * (taux_tva / 100.0)
        tot_ttc = tot_ht + tot_tva
        montant_en_lettres = amount_to_french_words(tot_ttc)

        notes = self.txt_notes.text().strip()
        statut_paiement = self.record.get('statut_paiement', 'NON_PAYE') if self.record else 'NON_PAYE'
        sync_op = self.chk_sync_op.isChecked()

        if self.record:
            success = data_manager.partenaires.update_facture(
                self.record['id_facture'], id_partenaire, num_facture, type_facture,
                date_facture, date_debut, date_fin, taux_tva,
                tot_ht, tot_tva, tot_ttc, montant_en_lettres,
                statut_paiement, notes, lignes, sync_operation=sync_op
            )
            saved_id = self.record['id_facture'] if success else None
        else:
            saved_id = data_manager.partenaires.add_facture(
                id_partenaire, num_facture, type_facture,
                date_facture, date_debut, date_fin, taux_tva,
                tot_ht, tot_tva, tot_ttc, montant_en_lettres,
                statut_paiement, notes, lignes, sync_operation=sync_op
            )
            success = saved_id is not None

        if success:
            self.saved_facture_id = saved_id
            self.accept()
            return True
        else:
            QMessageBox.critical(self, "Erreur", "Une erreur est survenue lors de l'enregistrement de la facture.")
            return False

    def save_and_print(self):
        if not self.save_data():
            return
        
        # Open file dialog to save PDF
        default_name = f"Facture_{self.txt_num_facture.text().replace('/', '_')}.pdf"
        file_path, _ = QFileDialog.getSaveFileName(self, "Exporter la Facture en PDF", default_name, "PDF Files (*.pdf)")
        if not file_path:
            return

        try:
            facture = data_manager.partenaires.get_facture(self.saved_facture_id)
            partner = data_manager.partenaires.get_partner_info(facture['id_partenaire'])
            lignes = data_manager.partenaires.get_facture_lignes(self.saved_facture_id)

            gen = InvoicePdfGenerator()
            gen.generate_invoice_pdf(file_path, facture, partner, lignes)
            
            QMessageBox.information(self, "Facture Générée", f"La facture PDF a été générée avec succès :\n{file_path}")
            
            # Open PDF with default OS viewer
            import subprocess, os
            if os.path.exists(file_path):
                os.startfile(file_path)
        except Exception as e:
            QMessageBox.critical(self, "Erreur PDF", f"Échec de génération du PDF : {e}")
