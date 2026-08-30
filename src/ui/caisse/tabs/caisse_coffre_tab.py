from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, 
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton,
    QLabel, QComboBox, QGroupBox, QTabWidget, QFormLayout, QAbstractItemView,
    QMessageBox, QScrollArea, QFrame
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QColor
from database import data_manager
from ui.table_helper import make_table_editable
from ui.caisse.dialogs import (
    MouvementCaisseDialog, MouvementCoffreDialog, DepenseCaisseDialog,
    MouvementProfitabiliteDialog
)

class CaisseCoffreTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        
        # --- Top Bar Section ---
        top_bar_layout = QHBoxLayout()
        
        lbl_month = QLabel("Mois:")
        self.cb_month = QComboBox()
        self.cb_month.addItems(["Tous", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
                               "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"])
        
        lbl_year = QLabel("Année:")
        self.cb_year = QComboBox()
        current_year = QDate.currentDate().year()
        self.cb_year.addItems(["Tous"] + [str(y) for y in range(current_year - 2, current_year + 5)])
        
        # Set defaults
        self.cb_month.setCurrentIndex(QDate.currentDate().month())
        self.cb_year.setCurrentText(str(current_year))
        
        self.cb_month.currentIndexChanged.connect(self.load_data)
        self.cb_year.currentTextChanged.connect(self.load_data)
        
        top_bar_layout.addWidget(lbl_month)
        top_bar_layout.addWidget(self.cb_month)
        top_bar_layout.addWidget(lbl_year)
        top_bar_layout.addWidget(self.cb_year)
        top_bar_layout.addStretch()
        
        main_layout.addLayout(top_bar_layout)
        
        # --- Sub Tabs ---
        self.sub_tabs = QTabWidget()
        
        # 1. Tab: MOUVEMENT CAISSE
        tab_caisse = QWidget()
        caisse_layout = QVBoxLayout(tab_caisse)
        
        self.tbl_caisse = QTableWidget()
        self.tbl_caisse.setColumnCount(9)
        self.tbl_caisse.setHorizontalHeaderLabels(["DATE", "Caisse CV", "Caisse C", "TPE", "Dépenses", "Remboursement", "Convention Mutuelle", "Sous-Traitants", "Total"])
        self.tbl_caisse.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_caisse.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_caisse.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        # Setup toolbar
        self.toolbar_caisse = make_table_editable(
            self.tbl_caisse, "Mouvement_Caisse", "date_mouvement",
            lambda r: self.tbl_caisse.item(r, 0).text() if self.tbl_caisse.item(r, 0) else None,
            MouvementCaisseDialog, self.load_data, self,
            add_callback=self.add_caisse_mvt,
            add_label="Ajouter"
        )
        caisse_layout.addWidget(self.toolbar_caisse)
        caisse_layout.addWidget(self.tbl_caisse)
        
        self.tbl_caisse_summary = QTableWidget()
        self.tbl_caisse_summary.setColumnCount(9)
        self.tbl_caisse_summary.horizontalHeader().setVisible(False)
        self.tbl_caisse_summary.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_caisse_summary.verticalHeader().setVisible(False)
        self.tbl_caisse_summary.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_caisse_summary.setRowCount(4)
        self.tbl_caisse_summary.setFixedHeight(120)
        self.tbl_caisse_summary.setStyleSheet("QTableWidget { background-color: #e3f2fd; border: 1px solid #cfd8dc; border-bottom: none; border-top-left-radius: 8px; border-top-right-radius: 8px; border-bottom-left-radius: 0px; border-bottom-right-radius: 0px; }")
        self.tbl_caisse_summary.setSelectionMode(QAbstractItemView.NoSelection)
        caisse_layout.addWidget(self.tbl_caisse_summary)
        
        self.sub_tabs.addTab(tab_caisse, "MOUVEMENT CAISSE")
        
        # 2. Tab: RÉSUMÉ COFFRE
        tab_resume = QWidget()
        resume_layout = QHBoxLayout(tab_resume)
        resume_layout.setContentsMargins(10, 10, 10, 10)
        resume_layout.setSpacing(15)
        
        # --- Left Panel: Coffre & Profitability Summaries ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        
        form_group = QGroupBox("MOUVEMENT COFFRE (RÉSUMÉ)")
        form_group.setStyleSheet(
            "QGroupBox { font-weight: bold; font-size: 13px; border: 1px solid #cfd8dc; border-radius: 8px; margin-top: 6px; padding-top: 10px; background-color: #ffffff; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px 0 5px; color: #007572; }"
        )
        form_layout = QFormLayout(form_group)
        form_layout.setLabelAlignment(Qt.AlignRight)
        
        self.lbl_coffre_total_tous_mois = QLabel("0.00")
        self.lbl_coffre_total_tous_mois.setFont(QFont("Arial", 15, QFont.Bold))
        self.lbl_coffre_total_tous_mois.setStyleSheet("color: #2e7d32; background-color: #e8f5e9; padding: 4px; border-radius: 4px;")
        
        self.lbl_coffre_net = QLabel("0.00")
        self.lbl_coffre_net.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_coffre_net.setStyleSheet("color: #d32f2f;")
        
        self.lbl_ca_lam = QLabel("0.00")
        self.lbl_ca_conv = QLabel("0.00")
        self.lbl_ca_st = QLabel("0.00")
        self.lbl_ca_supp = QLabel("0.00")
        self.lbl_ca_globale = QLabel("0.00")
        self.lbl_ca_globale.setFont(QFont("Arial", 13, QFont.Bold))
        self.lbl_ca_globale.setStyleSheet("color: #1976d2;")
        
        form_layout.addRow(QLabel("<b style='color:#2e7d32;'>Coffre Stratégique:</b>"), self.lbl_coffre_total_tous_mois)
        form_layout.addRow(QLabel("<b>Coffre Net Réel:</b>"), self.lbl_coffre_net)
        form_layout.addRow(QLabel(""), QLabel("")) # Spacer
        form_layout.addRow("Chiffre d'affaire LAM:", self.lbl_ca_lam)
        form_layout.addRow("Chiffre d'affaire Convention:", self.lbl_ca_conv)
        form_layout.addRow("Chiffre d'affaire ST:", self.lbl_ca_st)
        form_layout.addRow("Chiffre d'Affaire Entrées Supp.:", self.lbl_ca_supp)
        form_layout.addRow(QLabel("<b>Chiffre D'affaire Global:</b>"), self.lbl_ca_globale)
        
        left_layout.addWidget(form_group)
        
        prof_group = QGroupBox("CALCUL PROFITABILITÉ")
        prof_group.setStyleSheet(
            "QGroupBox { font-weight: bold; font-size: 13px; border: 1px solid #cfd8dc; border-radius: 8px; margin-top: 6px; padding-top: 10px; background-color: #ffffff; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px 0 5px; color: #37474f; }"
        )
        prof_layout = QFormLayout(prof_group)
        prof_layout.setLabelAlignment(Qt.AlignRight)
        
        self.lbl_prof_paie = QLabel("0.00")
        self.lbl_prof_dep = QLabel("0.00")
        self.lbl_prof_costs = QLabel("0.00")
        self.lbl_prof_costs.setFont(QFont("Arial", 11, QFont.Bold))
        self.lbl_prof_costs.setStyleSheet("color: #c62828;")
        
        self.lbl_prof_val = QLabel("0.00")
        self.lbl_prof_val.setFont(QFont("Arial", 13, QFont.Bold))
        
        self.lbl_prof_pct = QLabel("0.00 %")
        self.lbl_prof_pct.setFont(QFont("Arial", 13, QFont.Bold))

        prof_layout.addRow("Paie (Estimation):", self.lbl_prof_paie)
        prof_layout.addRow("Dépenses Interne:", self.lbl_prof_dep)
        prof_layout.addRow(QLabel("<b>Total Charges:</b>"), self.lbl_prof_costs)
        prof_layout.addRow(QLabel("<b>Profitabilité Nette:</b>"), self.lbl_prof_val)
        prof_layout.addRow(QLabel("<b>Marge (%):</b>"), self.lbl_prof_pct)
        
        left_layout.addWidget(prof_group)
        left_layout.addStretch()
        
        resume_layout.addWidget(left_panel, stretch=4)
        
        # --- Right Panel: Profitability Movement Tables ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)
        
        # Action Toolbar
        prof_tb_layout = QHBoxLayout()
        self.btn_add_prof_mvt = QPushButton("➕ Transférer Profitabilité")
        self.btn_add_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_add_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #007572;
                color: white;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #005a58; }
        """)
        self.btn_add_prof_mvt.clicked.connect(self.add_prof_mvt)
        
        self.btn_edit_prof_mvt = QPushButton("✏️ Modifier")
        self.btn_edit_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_edit_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #e0f2f1;
                color: #007572;
                font-weight: bold;
                padding: 6px 12px;
                border: 1px solid #80cbc4;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #b2dfdb; }
        """)
        self.btn_edit_prof_mvt.clicked.connect(self.edit_prof_mvt)

        self.btn_del_prof_mvt = QPushButton("🗑️ Supprimer")
        self.btn_del_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_del_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #ffebee;
                color: #c62828;
                font-weight: bold;
                padding: 6px 12px;
                border: 1px solid #ffcdd2;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #ffcdd2; }
        """)
        self.btn_del_prof_mvt.clicked.connect(self.delete_prof_mvt)

        prof_tb_layout.addWidget(self.btn_add_prof_mvt)
        prof_tb_layout.addWidget(self.btn_edit_prof_mvt)
        prof_tb_layout.addWidget(self.btn_del_prof_mvt)
        prof_tb_layout.addStretch()
        right_layout.addLayout(prof_tb_layout)

        # 1. Top Table: Profitabilité réel
        self.tbl_profitabilite_reel = QTableWidget()
        self.tbl_profitabilite_reel.setColumnCount(2)
        self.tbl_profitabilite_reel.horizontalHeader().setVisible(False)
        self.tbl_profitabilite_reel.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl_profitabilite_reel.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tbl_profitabilite_reel.verticalHeader().setVisible(False)
        self.tbl_profitabilite_reel.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_profitabilite_reel.setSelectionMode(QAbstractItemView.NoSelection)
        self.tbl_profitabilite_reel.setStyleSheet("""
            QTableWidget {
                border: 1px solid #80284e;
                gridline-color: #d1c4e9;
                background-color: #ffffff;
                border-radius: 4px;
            }
        """)
        right_layout.addWidget(self.tbl_profitabilite_reel)

        # 2. Bottom Table: MOUVEMENT PROFITABILITÉ
        self.tbl_mouvement_prof = QTableWidget()
        self.tbl_mouvement_prof.setColumnCount(2)
        self.tbl_mouvement_prof.horizontalHeader().setVisible(False)
        self.tbl_mouvement_prof.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl_mouvement_prof.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tbl_mouvement_prof.verticalHeader().setVisible(False)
        self.tbl_mouvement_prof.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_mouvement_prof.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_mouvement_prof.setStyleSheet("""
            QTableWidget {
                border: 1px solid #00acc1;
                gridline-color: #b2ebf2;
                background-color: #ffffff;
                border-radius: 4px;
            }
        """)
        self.tbl_mouvement_prof.cellDoubleClicked.connect(self.on_mouvement_prof_double_clicked)
        right_layout.addWidget(self.tbl_mouvement_prof)

        resume_layout.addWidget(right_panel, stretch=6)
        
        self.sub_tabs.addTab(tab_resume, "RÉSUMÉ COFFRE")
        
        # 3. Tab: ENTRÉES SUPPLÉMENTAIRES
        tab_entrees = QWidget()
        entrees_layout = QVBoxLayout(tab_entrees)
        
        self.tbl_entrees = QTableWidget()
        self.tbl_entrees.setColumnCount(4)
        self.tbl_entrees.setHorizontalHeaderLabels(["Date", "Montant", "Détail", "Payé"])
        self.tbl_entrees.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_entrees.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_entrees.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_entrees.cellDoubleClicked.connect(self.on_entree_cell_double_clicked)
        
        self.toolbar_entrees = make_table_editable(
            self.tbl_entrees, "Mouvement_Coffre", "id_transaction",
            lambda r: self.tbl_entrees.item(r, 0).data(Qt.UserRole) if self.tbl_entrees.item(r, 0) else None,
            MouvementCoffreDialog, self.load_data, self,
            add_callback=self.add_coffre_mvt_entree,
            add_label="Ajouter"
        )
        entrees_layout.addWidget(self.toolbar_entrees)
        entrees_layout.addWidget(self.tbl_entrees)
        
        self.sub_tabs.addTab(tab_entrees, "ENTRÉES SUPPLÉMENTAIRES")
        
        # 4. Tab: SORTIES COFFRE
        tab_sorties = QWidget()
        sorties_layout = QVBoxLayout(tab_sorties)
        
        self.tbl_sorties = QTableWidget()
        self.tbl_sorties.setColumnCount(3)
        self.tbl_sorties.setHorizontalHeaderLabels(["Date", "Désignation", "Montant"])
        self.tbl_sorties.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_sorties.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_sorties.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        self.toolbar_sorties = make_table_editable(
            self.tbl_sorties, "Mouvement_Coffre", "id_transaction",
            lambda r: self.tbl_sorties.item(r, 0).data(Qt.UserRole) if self.tbl_sorties.item(r, 0) else None,
            MouvementCoffreDialog, self.load_data, self,
            add_callback=self.add_coffre_mvt_sortie,
            add_label="Ajouter"
        )
        sorties_layout.addWidget(self.toolbar_sorties)
        sorties_layout.addWidget(self.tbl_sorties)
        
        self.sub_tabs.addTab(tab_sorties, "SORTIES COFFRE")
        
        # 5. Tab: DÉPENSES CAISSE
        tab_depenses = QWidget()
        depenses_layout = QVBoxLayout(tab_depenses)
        
        self.tbl_depenses = QTableWidget()
        self.tbl_depenses.setColumnCount(3)
        self.tbl_depenses.setHorizontalHeaderLabels(["DATE", "DESIGNATION", "MONTANT"])
        self.tbl_depenses.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_depenses.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_depenses.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        self.toolbar_depenses = make_table_editable(
            self.tbl_depenses, "Details_Depenses_Caisse", "id_depense_caisse",
            lambda r: self.tbl_depenses.item(r, 0).data(Qt.UserRole) if self.tbl_depenses.item(r, 0) else None,
            DepenseCaisseDialog, self.load_data, self,
            add_callback=self.add_depense_caisse,
            add_label="Ajouter"
        )
        depenses_layout.addWidget(self.toolbar_depenses)
        depenses_layout.addWidget(self.tbl_depenses)
        
        self.lbl_total_depenses = QLabel("Total: 0.00 DZD")
        self.lbl_total_depenses.setFont(QFont("Arial", 12, QFont.Bold))
        depenses_layout.addWidget(self.lbl_total_depenses, alignment=Qt.AlignRight)
        
        self.sub_tabs.addTab(tab_depenses, "DÉPENSES CAISSE")
        
        # 5. Tab: DÉPENSES ACHATS
        from ui.fournisseurs.tabs.achats_tab import AchatsTab
        self.tab_achats = AchatsTab(self)
        self.sub_tabs.addTab(self.tab_achats, "Dépenses Achats")
        
        main_layout.addWidget(self.sub_tabs)

    def set_permissions(self, allowed_tabs):
        if allowed_tabs is None:
            return
            
        for i in range(self.sub_tabs.count() - 1, -1, -1):
            tab_text = self.sub_tabs.tabText(i)
            if tab_text not in allowed_tabs:
                self.sub_tabs.removeTab(i)

    def get_filter_dates(self):
        month = self.cb_month.currentIndex()
        year = self.cb_year.currentText()
        if month == 0 or year == "Tous":
            return None, None
        return month, int(year)

    def add_caisse_mvt(self):
        from ui.caisse.dialogs import MouvementCaisseDialog
        dlg = MouvementCaisseDialog(self)
        if dlg.exec():
            self.load_data()

    def add_coffre_mvt_entree(self):
        from ui.caisse.dialogs import MouvementCoffreDialog
        dlg = MouvementCoffreDialog(self, default_type="ENTREE")
        if dlg.exec():
            self.load_data()

    def add_coffre_mvt_sortie(self):
        from ui.caisse.dialogs import MouvementCoffreDialog
        dlg = MouvementCoffreDialog(self, default_type="SORTIE")
        if dlg.exec():
            self.load_data()

    def add_depense_caisse(self):
        from ui.caisse.dialogs import DepenseCaisseDialog
        dlg = DepenseCaisseDialog(self)
        if dlg.exec():
            self.load_data()

    def add_prof_mvt(self):
        month, year = self.get_filter_dates()
        if not month or not year:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner un mois et une année spécifiques.")
            return
        dlg = MouvementProfitabiliteDialog(self, default_source_month=month, default_source_year=year)
        if dlg.exec():
            self.load_data()

    def edit_prof_mvt(self):
        selected_row = self.tbl_mouvement_prof.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Information", "Veuillez sélectionner un mouvement à modifier.")
            return
        item_0 = self.tbl_mouvement_prof.item(selected_row, 0)
        if not item_0:
            return
        record = item_0.data(Qt.UserRole)
        if not record or not isinstance(record, dict) or 'id_movement' not in record:
            QMessageBox.information(self, "Information", "Cette ligne ne correspond pas à un mouvement modifiable.")
            return
        dlg = MouvementProfitabiliteDialog(self, record=record)
        if dlg.exec():
            self.load_data()

    def delete_prof_mvt(self):
        selected_row = self.tbl_mouvement_prof.currentRow()
        if selected_row < 0:
            QMessageBox.information(self, "Information", "Veuillez sélectionner un mouvement à supprimer.")
            return
        item_0 = self.tbl_mouvement_prof.item(selected_row, 0)
        if not item_0:
            return
        record = item_0.data(Qt.UserRole)
        if not record or not isinstance(record, dict) or 'id_movement' not in record:
            QMessageBox.information(self, "Information", "Cette ligne ne correspond pas à un mouvement supprimable.")
            return
        
        reply = QMessageBox.question(
            self, "Confirmation",
            f"Voulez-vous vraiment supprimer ce mouvement de profitabilité ({record.get('designation', '')}) ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if data_manager.profitability.delete_transfer(record['id_movement']):
                self.load_data()
            else:
                QMessageBox.critical(self, "Erreur", "Impossible de supprimer ce mouvement.")

    def on_mouvement_prof_double_clicked(self, row, col):
        item_0 = self.tbl_mouvement_prof.item(row, 0)
        if item_0:
            record = item_0.data(Qt.UserRole)
            if record and isinstance(record, dict) and 'id_movement' in record:
                self.edit_prof_mvt()

    def load_data(self):
        month, year = self.get_filter_dates()
        
        # 1. Load Mouvement Caisse
        data_caisse = data_manager.caisse.get_caisse_movements(month, year)
        self.tbl_caisse.setRowCount(len(data_caisse))
        
        totals = [0.0] * 8
        mins = [float('inf')] * 8
        maxs = [float('-inf')] * 8
        counts = [0] * 8
        moyenne_sums = [0.0] * 8
        
        for i, row in enumerate(data_caisse):
            date_obj = row['date_mouvement']
            
            def safe_float(val):
                return float(val) if val is not None and str(val).strip() != "" else None
                
            c_cv = safe_float(row['caisse_cv'])
            c_c = safe_float(row['caisse_c'])
            tpe = safe_float(row['tpe'])
            dep = safe_float(row['depenses'])
            remb = safe_float(row['remboursement'])
            conv = safe_float(row['convention'])
            st = safe_float(row['sous_traitants'])
            
            row_vals = [c_cv, c_c, tpe, dep, remb, conv, st]
            total = sum([v for v in row_vals if v is not None])
            
            self.tbl_caisse.setItem(i, 0, QTableWidgetItem(str(date_obj)))
            for col_idx, val in enumerate(row_vals):
                item = QTableWidgetItem(f"{val:.2f}" if val is not None else "0.00")
                self.tbl_caisse.setItem(i, col_idx + 1, item)
            
            item_total = QTableWidgetItem(f"{total:.2f}")
            font = item_total.font()
            font.setBold(True)
            item_total.setFont(font)
            self.tbl_caisse.setItem(i, 8, item_total)
            
            # Statistics calculation (ignoring Fridays, None, and 0.0 values)
            if isinstance(date_obj, str):
                from datetime import datetime
                try:
                    date_obj = datetime.strptime(date_obj, "%Y-%m-%d").date()
                except ValueError:
                    pass
            is_friday = getattr(date_obj, "weekday", lambda: 0)() == 4
            
            stat_vals = row_vals + [total]
            for col_idx, val in enumerate(stat_vals):
                if val is not None:
                    totals[col_idx] += val
                    # Statistics exclude Friday and 0.0 / empty values
                    if not is_friday and val != 0.0:
                        if val < mins[col_idx]: 
                            mins[col_idx] = val
                        if val > maxs[col_idx]: 
                            maxs[col_idx] = val
                        moyenne_sums[col_idx] += val
                        counts[col_idx] += 1
                    
        # Populate summary table
        labels = ["Total", "Min (-Ven)", "Max (-Ven)", "Moyenne (-Ven)"]
        for r, label in enumerate(labels):
            item = QTableWidgetItem(label)
            font = item.font()
            font.setBold(True)
            if r == 0: item.setForeground(QColor("#d32f2f"))
            item.setFont(font)
            self.tbl_caisse_summary.setItem(r, 0, item)
            
            for c in range(8):
                if r == 0:
                    val = totals[c]
                elif r == 1:
                    val = mins[c] if counts[c] > 0 and mins[c] != float('inf') else 0.0
                elif r == 2:
                    val = maxs[c] if counts[c] > 0 and maxs[c] != float('-inf') else 0.0
                elif r == 3:
                    val = moyenne_sums[c] / counts[c] if counts[c] > 0 else 0.0
                
                val_item = QTableWidgetItem(f"{val:.2f}")
                if r == 0:
                    val_item.setFont(font)
                    val_item.setForeground(QColor("#d32f2f"))
                self.tbl_caisse_summary.setItem(r, c + 1, val_item)
                
        # 2. Load Résumé Coffre
        summary_selected = data_manager.caisse.get_coffre_summary(month, year)
        self.lbl_coffre_total_tous_mois.setText(f"{summary_selected['coffre_net']:,.2f} DZD")

        summary = data_manager.caisse.get_coffre_summary(month, year)
        self.lbl_coffre_net.setText(f"{summary['coffre_net']:,.2f} DZD")
        self.lbl_ca_lam.setText(f"{summary['ca_lam']:,.2f}")
        self.lbl_ca_conv.setText(f"{summary['ca_convention']:,.2f}")
        self.lbl_ca_st.setText(f"{summary['ca_st']:,.2f}")
        self.lbl_ca_supp.setText(f"{summary['ca_supp']:,.2f}")
        self.lbl_ca_globale.setText(f"{summary['global']:,.2f}")

        # 3. Load Entrées & Sorties (Mouvement Coffre)
        data_coffre = data_manager.caisse.get_coffre_movements(month, year)
        
        # Load Dépenses Caisse
        data_depenses = data_manager.caisse.get_depenses_caisse(month, year)
        self.tbl_depenses.setRowCount(len(data_depenses))
        total_depenses = 0.0
        for i, row in enumerate(data_depenses):
            item_date = QTableWidgetItem(str(row['date_mouvement']))
            item_date.setData(Qt.UserRole, row['id_depense_caisse'])
            self.tbl_depenses.setItem(i, 0, item_date)
            self.tbl_depenses.setItem(i, 1, QTableWidgetItem(str(row['designation'])))
            
            montant = float(row['montant'])
            total_depenses += montant
            self.tbl_depenses.setItem(i, 2, QTableWidgetItem(f"{montant:.2f}"))
        
        self.lbl_total_depenses.setText(f"Total: {total_depenses:,.2f} DZD")
        
        entrees = [d for d in data_coffre if d['type_operation'] == 'ENTREE']
        sorties = [d for d in data_coffre if d['type_operation'] == 'SORTIE']
        
        # Entrées (now showing all ENTREE instead of only ENTREES_SUPP)
        self.tbl_entrees.setRowCount(len(entrees))
        for i, row in enumerate(entrees):
            item_date = QTableWidgetItem(str(row['date_transaction']))
            item_date.setData(Qt.UserRole, row['id_transaction'])
            self.tbl_entrees.setItem(i, 0, item_date)
            self.tbl_entrees.setItem(i, 1, QTableWidgetItem(f"{row['montant']:.2f}"))
            self.tbl_entrees.setItem(i, 2, QTableWidgetItem(str(row['designation'])))
            
            is_paid = bool(row.get('est_paye', 1) if row.get('est_paye') is not None else 1)
            item_paid = QTableWidgetItem("Oui" if is_paid else "Non")
            item_paid.setTextAlignment(Qt.AlignCenter)
            if is_paid:
                item_paid.setForeground(QColor("#2e7d32"))
            else:
                item_paid.setForeground(QColor("#c62828"))
            self.tbl_entrees.setItem(i, 3, item_paid)
            
        # Sorties
        self.tbl_sorties.setRowCount(len(sorties))
        for i, row in enumerate(sorties):
            item_date = QTableWidgetItem(str(row['date_transaction']))
            item_date.setData(Qt.UserRole, row['id_transaction'])
            self.tbl_sorties.setItem(i, 0, item_date)
            self.tbl_sorties.setItem(i, 1, QTableWidgetItem(str(row['designation'])))
            self.tbl_sorties.setItem(i, 2, QTableWidgetItem(f"{row['montant']:.2f}"))

        # 4. Load Achats
        self.tab_achats.load_data(month, year)
        
        # 5. Load Profitabilite in Resume tab
        prof_summary = data_manager.fournisseurs.get_profitability_summary(month, year)
        base_profit = float(prof_summary.get('profitability', 0.0))
        ca_total = float(prof_summary.get('chiffre_affaire', 0.0))

        self.lbl_prof_paie.setText(f"{prof_summary['total_paie']:,.2f}")
        self.lbl_prof_dep.setText(f"{prof_summary['total_dep_int']:,.2f}")
        self.lbl_prof_costs.setText(f"{prof_summary['total_costs']:,.2f}")
        
        prof_color = "#2e7d32" if base_profit >= 0 else "#c62828"
        self.lbl_prof_val.setText(f"{base_profit:,.2f}")
        self.lbl_prof_val.setStyleSheet(f"color: {prof_color};")
        
        self.lbl_prof_pct.setText(f"{prof_summary['profitability_pct']:.2f} %")
        self.lbl_prof_pct.setStyleSheet(f"color: {prof_color};")

        # 6. Load Profitability Movements (Inflows & Outflows)
        inflows = data_manager.profitability.get_inflow_movements(month, year)
        outflows = data_manager.profitability.get_outflow_movements(month, year)
        
        total_inflows = sum(float(m['amount']) for m in inflows)
        profitabilite_reel = base_profit + total_inflows
        total_outflows = sum(float(m['amount']) for m in outflows)
        reste_profit = profitabilite_reel - total_outflows

        f_hdr = QFont("Arial", 11, QFont.Bold)
        f_bold = QFont("Arial", 10, QFont.Bold)
        months_names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
                        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]

        # --- Populate Top Table: Profitabilité réel ---
        top_rows = 2 + len(inflows) + (1 if len(inflows) > 0 else 0)
        self.tbl_profitabilite_reel.setRowCount(top_rows)
        self.tbl_profitabilite_reel.setFixedHeight(max(85, top_rows * 32 + 6))

        # Row 0: Header
        header_item = QTableWidgetItem("Profitabilité réel")
        header_item.setFont(f_hdr)
        header_item.setTextAlignment(Qt.AlignCenter)
        header_item.setBackground(QColor("#80284e"))
        header_item.setForeground(QColor("#ffffff"))
        self.tbl_profitabilite_reel.setItem(0, 0, header_item)
        header_item_r = QTableWidgetItem("")
        header_item_r.setBackground(QColor("#80284e"))
        self.tbl_profitabilite_reel.setItem(0, 1, header_item_r)
        self.tbl_profitabilite_reel.setSpan(0, 0, 1, 2)

        # Row 1: Profitabilité (Base)
        it_lbl = QTableWidgetItem("Profitabilité")
        it_lbl.setFont(f_bold)
        it_lbl.setBackground(QColor("#fce4ec"))
        it_lbl.setForeground(QColor("#000000"))
        self.tbl_profitabilite_reel.setItem(1, 0, it_lbl)

        val_str = f"{base_profit:,.2f}" if base_profit != 0 else "-"
        it_val = QTableWidgetItem(val_str)
        it_val.setFont(f_bold)
        it_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        it_val.setBackground(QColor("#fce4ec"))
        it_val.setForeground(QColor("#000000"))
        self.tbl_profitabilite_reel.setItem(1, 1, it_val)

        # Inflow rows
        cur_r = 2
        for inf in inflows:
            src_m = inf.get('source_mois', 1)
            src_y = inf.get('source_annee', '')
            src_name = months_names[src_m - 1].upper() if 1 <= src_m <= 12 else str(src_m)
            des = inf.get('designation') or f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name} {src_y}"
            
            it_inf_lbl = QTableWidgetItem(f"📥 {des}")
            it_inf_lbl.setBackground(QColor("#f8bbd0"))
            self.tbl_profitabilite_reel.setItem(cur_r, 0, it_inf_lbl)
            
            it_inf_val = QTableWidgetItem(f"{float(inf['amount']):,.2f}")
            it_inf_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it_inf_val.setBackground(QColor("#f8bbd0"))
            it_inf_val.setFont(f_bold)
            self.tbl_profitabilite_reel.setItem(cur_r, 1, it_inf_val)
            cur_r += 1

        if inflows:
            it_tot_lbl = QTableWidgetItem("Total Profitabilité Réel (avec Entrées)")
            it_tot_lbl.setFont(f_bold)
            it_tot_lbl.setBackground(QColor("#f48fb1"))
            self.tbl_profitabilite_reel.setItem(cur_r, 0, it_tot_lbl)

            it_tot_val = QTableWidgetItem(f"{profitabilite_reel:,.2f}")
            it_tot_val.setFont(f_bold)
            it_tot_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it_tot_val.setBackground(QColor("#f48fb1"))
            self.tbl_profitabilite_reel.setItem(cur_r, 1, it_tot_val)

        # --- Populate Bottom Table: MOUVEMENT PROFITABILITÉ ---
        outflow_count = len(outflows)
        blank_rows = max(0, 2 - outflow_count) if outflow_count == 0 else 0
        bot_rows = 1 + outflow_count + blank_rows + 2  # Header + Outflows/Blanks + Reste + %
        self.tbl_mouvement_prof.setRowCount(bot_rows)
        self.tbl_mouvement_prof.setFixedHeight(max(170, bot_rows * 32 + 6))

        # Header Row 0
        hdr_mvt = QTableWidgetItem("MOUVEMENT PROFITABILITÉ")
        hdr_mvt.setFont(f_hdr)
        hdr_mvt.setTextAlignment(Qt.AlignCenter)
        hdr_mvt.setBackground(QColor("#26c6da"))
        hdr_mvt.setForeground(QColor("#000000"))
        self.tbl_mouvement_prof.setItem(0, 0, hdr_mvt)
        hdr_mvt_r = QTableWidgetItem("")
        hdr_mvt_r.setBackground(QColor("#26c6da"))
        self.tbl_mouvement_prof.setItem(0, 1, hdr_mvt_r)
        self.tbl_mouvement_prof.setSpan(0, 0, 1, 2)

        row_idx = 1
        for out in outflows:
            des_item = QTableWidgetItem(str(out.get('designation', '')))
            des_item.setData(Qt.UserRole, out)
            self.tbl_mouvement_prof.setItem(row_idx, 0, des_item)

            amt_item = QTableWidgetItem(f"{float(out.get('amount', 0.0)):,.2f}")
            amt_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            amt_item.setData(Qt.UserRole, out)
            self.tbl_mouvement_prof.setItem(row_idx, 1, amt_item)
            row_idx += 1

        for _ in range(blank_rows):
            it_b1 = QTableWidgetItem("")
            it_b1.setBackground(QColor("#ffffff"))
            self.tbl_mouvement_prof.setItem(row_idx, 0, it_b1)
            it_b2 = QTableWidgetItem("-")
            it_b2.setTextAlignment(Qt.AlignCenter)
            it_b2.setBackground(QColor("#ffffff"))
            self.tbl_mouvement_prof.setItem(row_idx, 1, it_b2)
            row_idx += 1

        # Summary Row: Reste Profitabilité
        it_reste_lbl = QTableWidgetItem("Reste Profitabilité")
        it_reste_lbl.setFont(f_bold)
        it_reste_lbl.setBackground(QColor("#80deea"))
        it_reste_lbl.setForeground(QColor("#000000"))
        self.tbl_mouvement_prof.setItem(row_idx, 0, it_reste_lbl)

        val_reste_str = f"{reste_profit:,.2f}" if reste_profit != 0 else "-"
        it_reste_val = QTableWidgetItem(val_reste_str)
        it_reste_val.setFont(f_bold)
        it_reste_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        it_reste_val.setBackground(QColor("#80deea"))
        it_reste_val.setForeground(QColor("#000000"))
        self.tbl_mouvement_prof.setItem(row_idx, 1, it_reste_val)
        row_idx += 1

        # Summary Row: % Reste Profitabilité / Chiffre d'Affaire
        it_pct_lbl = QTableWidgetItem("% Reste Profitabilité / Chiffre d'Affaire")
        it_pct_lbl.setFont(f_bold)
        it_pct_lbl.setBackground(QColor("#e0f7fa"))
        it_pct_lbl.setForeground(QColor("#000000"))
        self.tbl_mouvement_prof.setItem(row_idx, 0, it_pct_lbl)

        if ca_total > 0:
            pct_val = (reste_profit / ca_total) * 100.0
            pct_str = f"{pct_val:.2f} %"
            pct_color = "#2e7d32" if pct_val >= 0 else "#c62828"
        else:
            pct_str = "#DIV/0!"
            pct_color = "#c62828"

        it_pct_val = QTableWidgetItem(pct_str)
        it_pct_val.setFont(f_bold)
        it_pct_val.setTextAlignment(Qt.AlignCenter)
        it_pct_val.setBackground(QColor("#e0f7fa"))
        it_pct_val.setForeground(QColor(pct_color))
        self.tbl_mouvement_prof.setItem(row_idx, 1, it_pct_val)

    def on_entree_cell_double_clicked(self, row, col):
        if col == 3:  # Toggle Payé column
            item_date = self.tbl_entrees.item(row, 0)
            if not item_date:
                return
            id_transaction = item_date.data(Qt.UserRole)
            item_paid = self.tbl_entrees.item(row, 3)
            current_is_paid = item_paid and item_paid.text() == "Oui"
            new_val = 0 if current_is_paid else 1
            data_manager.db.update_record("Mouvement_Coffre", "id_transaction", id_transaction, {"est_paye": new_val})
            self.load_data()

