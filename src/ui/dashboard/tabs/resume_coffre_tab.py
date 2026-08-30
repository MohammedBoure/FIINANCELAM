from datetime import date
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton,
    QFormLayout, QMessageBox, QAbstractItemView
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from database import data_manager
from ui.caisse.dialogs import MouvementProfitabiliteDialog


class ResumeCoffreProfitabiliteTab(QWidget):
    """Comprehensive Safe Summary (Résumé Coffre) and Profitability Analysis Tab."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 12, 15, 15)
        main_layout.setSpacing(12)
        main_layout.setAlignment(Qt.AlignTop)

        # 1. Top Filter Bar (Month & Year selectors + Refresh button)
        filter_bar_layout = QHBoxLayout()
        filter_bar_layout.setContentsMargins(0, 0, 0, 0)
        filter_bar_layout.setSpacing(10)

        lbl_filter_title = QLabel("Période Comptable :")
        lbl_filter_title.setStyleSheet("font-weight: bold; color: #007572; font-size: 13px;")
        filter_bar_layout.addWidget(lbl_filter_title)

        lbl_month = QLabel("Mois:")
        lbl_month.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 500;")
        filter_bar_layout.addWidget(lbl_month)

        self.cb_month = QComboBox()
        self.cb_month.addItems([
            "Tous", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
        ])
        self.cb_month.setStyleSheet("""
            QComboBox {
                padding: 4px 10px;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                background-color: #ffffff;
                font-size: 12px;
                min-width: 120px;
            }
        """)
        self.cb_month.setCurrentIndex(date.today().month)
        self.cb_month.currentIndexChanged.connect(self.load_data)
        filter_bar_layout.addWidget(self.cb_month)

        lbl_year = QLabel("Année:")
        lbl_year.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 500;")
        filter_bar_layout.addWidget(lbl_year)

        self.cb_year = QComboBox()
        self.cb_year.addItems(["Tous", "2024", "2025", "2026", "2027", "2028"])
        self.cb_year.setStyleSheet("""
            QComboBox {
                padding: 4px 10px;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                background-color: #ffffff;
                font-size: 12px;
                min-width: 90px;
            }
        """)
        current_year_str = str(date.today().year)
        idx = self.cb_year.findText(current_year_str)
        if idx >= 0:
            self.cb_year.setCurrentIndex(idx)
        self.cb_year.currentIndexChanged.connect(self.load_data)
        filter_bar_layout.addWidget(self.cb_year)

        filter_bar_layout.addStretch()

        self.btn_refresh = QPushButton("🔄 Actualiser")
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                padding: 6px 16px;
                font-weight: bold;
                background-color: #007572;
                color: #ffffff;
                border: none;
                border-radius: 5px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #005a58; }
            QPushButton:pressed { background-color: #004341; }
        """)
        self.btn_refresh.clicked.connect(self.load_data)
        filter_bar_layout.addWidget(self.btn_refresh)

        main_layout.addLayout(filter_bar_layout)

        # 2. Main 2-Column Content Layout
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(18)
        content_layout.setAlignment(Qt.AlignTop)

        card_style = (
            "QGroupBox { "
            "  font-weight: bold; font-size: 13px; color: #007572; "
            "  border: 1px solid #e2e8f0; border-radius: 8px; "
            "  margin-top: 8px; padding-top: 14px; padding-bottom: 10px; background-color: #ffffff; "
            "} "
            "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #007572; }"
        )

        def make_desc_lbl(txt):
            lbl = QLabel(txt)
            lbl.setStyleSheet("color: #64748b; font-size: 12px;")
            return lbl

        # --- Left Panel: Coffre & Profitability Summaries ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        left_layout.setAlignment(Qt.AlignTop)

        # Card 1: MOUVEMENT COFFRE (RÉSUMÉ)
        form_group = QGroupBox("MOUVEMENT COFFRE (RÉSUMÉ)")
        form_group.setStyleSheet(card_style)
        form_layout = QFormLayout(form_group)
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setContentsMargins(15, 12, 15, 12)
        form_layout.setSpacing(8)

        self.lbl_coffre_total_tous_mois = QLabel("0.00 DZD")
        self.lbl_coffre_total_tous_mois.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_coffre_total_tous_mois.setStyleSheet("color: #007572; background-color: #f0fdfa; padding: 4px 8px; border-radius: 4px;")

        self.lbl_coffre_net = QLabel("0.00 DZD")
        self.lbl_coffre_net.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_coffre_net.setStyleSheet("color: #007572; background-color: #f0fdfa; padding: 4px 8px; border-radius: 4px;")

        self.lbl_ca_lam = QLabel("0.00")
        self.lbl_ca_lam.setStyleSheet("color: #334155; font-size: 12px;")
        self.lbl_ca_conv = QLabel("0.00")
        self.lbl_ca_conv.setStyleSheet("color: #334155; font-size: 12px;")
        self.lbl_ca_st = QLabel("0.00")
        self.lbl_ca_st.setStyleSheet("color: #334155; font-size: 12px;")
        self.lbl_ca_supp = QLabel("0.00")
        self.lbl_ca_supp.setStyleSheet("color: #334155; font-size: 12px;")

        self.lbl_ca_globale = QLabel("0.00")
        self.lbl_ca_globale.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_ca_globale.setStyleSheet("color: #007572; background-color: #f0fdfa; padding: 4px 8px; border-radius: 4px;")

        form_layout.addRow(QLabel("<b style='color:#007572; font-size:12px;'>Coffre Stratégique:</b>"), self.lbl_coffre_total_tous_mois)
        form_layout.addRow(QLabel("<b style='color:#0f172a; font-size:12px;'>Coffre Net Réel:</b>"), self.lbl_coffre_net)
        form_layout.addRow(QLabel(""), QLabel("")) # Spacer
        form_layout.addRow(make_desc_lbl("Chiffre d'affaire LAM:"), self.lbl_ca_lam)
        form_layout.addRow(make_desc_lbl("Chiffre d'affaire Convention:"), self.lbl_ca_conv)
        form_layout.addRow(make_desc_lbl("Chiffre d'affaire ST:"), self.lbl_ca_st)
        form_layout.addRow(make_desc_lbl("Chiffre d'Affaire Entrées Supp.:"), self.lbl_ca_supp)
        form_layout.addRow(QLabel("<b style='color:#0f172a; font-size:12px;'>Chiffre D'affaire Global:</b>"), self.lbl_ca_globale)

        left_layout.addWidget(form_group)

        # Card 2: CALCUL PROFITABILITÉ
        prof_group = QGroupBox("CALCUL PROFITABILITÉ")
        prof_group.setStyleSheet(card_style)
        prof_layout = QFormLayout(prof_group)
        prof_layout.setLabelAlignment(Qt.AlignRight)
        prof_layout.setContentsMargins(15, 12, 15, 12)
        prof_layout.setSpacing(8)

        self.lbl_prof_paie = QLabel("0.00")
        self.lbl_prof_paie.setStyleSheet("color: #334155; font-size: 12px;")
        self.lbl_prof_dep = QLabel("0.00")
        self.lbl_prof_dep.setStyleSheet("color: #334155; font-size: 12px;")

        self.lbl_prof_costs = QLabel("0.00")
        self.lbl_prof_costs.setFont(QFont("Arial", 12, QFont.Bold))
        self.lbl_prof_costs.setStyleSheet("color: #334155; background-color: #f1f5f9; padding: 3px 6px; border-radius: 4px;")

        self.lbl_prof_val = QLabel("0.00")
        self.lbl_prof_val.setFont(QFont("Arial", 14, QFont.Bold))

        self.lbl_prof_pct = QLabel("0.00 %")
        self.lbl_prof_pct.setFont(QFont("Arial", 13, QFont.Bold))

        prof_layout.addRow(make_desc_lbl("Paie (Estimation):"), self.lbl_prof_paie)
        prof_layout.addRow(make_desc_lbl("Dépenses Interne:"), self.lbl_prof_dep)
        prof_layout.addRow(QLabel("<b style='color:#0f172a; font-size:12px;'>Total Charges:</b>"), self.lbl_prof_costs)
        prof_layout.addRow(QLabel("<b style='color:#0f172a; font-size:12px;'>Profitabilité Nette:</b>"), self.lbl_prof_val)
        prof_layout.addRow(QLabel("<b style='color:#0f172a; font-size:12px;'>Marge (%):</b>"), self.lbl_prof_pct)

        left_layout.addWidget(prof_group)
        left_layout.addStretch()

        content_layout.addWidget(left_panel, stretch=4)

        # --- Right Panel: Profitability Movement Tables ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        right_layout.setAlignment(Qt.AlignTop)

        # Card 3: PROFITABILITÉ RÉELLE DU MOIS (ENTRÉES)
        box_prof_reel = QGroupBox("PROFITABILITÉ RÉELLE DU MOIS (ENTRÉES)")
        box_prof_reel.setStyleSheet(card_style)
        layout_prof_reel = QVBoxLayout(box_prof_reel)
        layout_prof_reel.setContentsMargins(12, 14, 12, 12)
        layout_prof_reel.setSpacing(6)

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
                border: 1px solid #e2e8f0;
                gridline-color: #f1f5f9;
                background-color: #ffffff;
                border-radius: 6px;
            }
        """)
        layout_prof_reel.addWidget(self.tbl_profitabilite_reel)
        right_layout.addWidget(box_prof_reel)

        # Card 4: MOUVEMENTS DE PROFITABILITÉ (SORTIES)
        box_mvt_prof = QGroupBox("MOUVEMENTS DE PROFITABILITÉ (SORTIES)")
        box_mvt_prof.setStyleSheet(card_style)
        layout_mvt_prof = QVBoxLayout(box_mvt_prof)
        layout_mvt_prof.setContentsMargins(12, 14, 12, 12)
        layout_mvt_prof.setSpacing(8)

        # Action Toolbar
        prof_tb_layout = QHBoxLayout()
        prof_tb_layout.setContentsMargins(0, 0, 0, 0)
        prof_tb_layout.setSpacing(8)

        self.btn_add_prof_mvt = QPushButton("➕ Transférer Profitabilité")
        self.btn_add_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_add_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #007572;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 14px;
                border: none;
                border-radius: 5px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #005a58; }
            QPushButton:pressed { background-color: #004341; }
        """)
        self.btn_add_prof_mvt.clicked.connect(self.add_prof_mvt)

        self.btn_edit_prof_mvt = QPushButton("✏️ Modifier")
        self.btn_edit_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_edit_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #f8fafc;
                color: #1e293b;
                font-weight: bold;
                padding: 6px 14px;
                border: 1px solid #cbd5e1;
                border-radius: 5px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #f1f5f9; border-color: #94a3b8; }
            QPushButton:pressed { background-color: #e2e8f0; }
        """)
        self.btn_edit_prof_mvt.clicked.connect(self.edit_prof_mvt)

        self.btn_del_prof_mvt = QPushButton("🗑️ Supprimer")
        self.btn_del_prof_mvt.setCursor(Qt.PointingHandCursor)
        self.btn_del_prof_mvt.setStyleSheet("""
            QPushButton {
                background-color: #fef2f2;
                color: #991b1b;
                font-weight: bold;
                padding: 6px 14px;
                border: 1px solid #fca5a5;
                border-radius: 5px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #fee2e2; border-color: #f87171; }
            QPushButton:pressed { background-color: #fecaca; }
        """)
        self.btn_del_prof_mvt.clicked.connect(self.delete_prof_mvt)

        prof_tb_layout.addWidget(self.btn_add_prof_mvt)
        prof_tb_layout.addWidget(self.btn_edit_prof_mvt)
        prof_tb_layout.addWidget(self.btn_del_prof_mvt)
        prof_tb_layout.addStretch()
        layout_mvt_prof.addLayout(prof_tb_layout)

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
                border: 1px solid #e2e8f0;
                gridline-color: #f1f5f9;
                background-color: #ffffff;
                border-radius: 6px;
            }
        """)
        self.tbl_mouvement_prof.cellDoubleClicked.connect(self.on_mouvement_prof_double_clicked)
        layout_mvt_prof.addWidget(self.tbl_mouvement_prof)
        right_layout.addWidget(box_mvt_prof)

        right_layout.addStretch()
        content_layout.addWidget(right_panel, stretch=6)

        main_layout.addLayout(content_layout)

    def get_filter_dates(self):
        month = self.cb_month.currentIndex()
        year_str = self.cb_year.currentText()
        if month == 0 or year_str == "Tous":
            return None, None
        return month, int(year_str)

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
        stats = data_manager.statistics.get_monthly_statistics(month, year)
        s = stats["summary"]

        # 1. Update Safe Box Indicators
        self.lbl_coffre_total_tous_mois.setText(f"{s['coffre_strategique']:,.2f} DZD")

        coffre_net_val = s['coffre_net_reel']
        net_color = "#007572" if coffre_net_val >= 0 else "#dc2626"
        net_bg = "#f0fdfa" if coffre_net_val >= 0 else "#fef2f2"
        self.lbl_coffre_net.setText(f"{coffre_net_val:,.2f} DZD")
        self.lbl_coffre_net.setStyleSheet(f"color: {net_color}; background-color: {net_bg}; padding: 4px 8px; border-radius: 4px;")

        self.lbl_ca_lam.setText(f"{s['ca_lam']:,.2f}")
        self.lbl_ca_conv.setText(f"{s['ca_convention']:,.2f}")
        self.lbl_ca_st.setText(f"{s['ca_st']:,.2f}")
        self.lbl_ca_supp.setText(f"{s['ca_supp']:,.2f}")
        self.lbl_ca_globale.setText(f"{s['ca_global']:,.2f}")

        # 2. Update Profitability Indicators
        base_profit = s['profitabilite_base']
        self.lbl_prof_paie.setText(f"{s['total_paie']:,.2f} DA")
        self.lbl_prof_dep.setText(f"{s['depenses_internes']:,.2f} DA")
        self.lbl_prof_costs.setText(f"{s['total_charges']:,.2f} DA")

        prof_color = "#16a34a" if base_profit >= 0 else "#dc2626"
        prof_bg = "#f0fdf4" if base_profit >= 0 else "#fef2f2"
        self.lbl_prof_val.setText(f"{base_profit:,.2f} DA")
        self.lbl_prof_val.setStyleSheet(f"color: {prof_color}; background-color: {prof_bg}; padding: 4px 8px; border-radius: 4px;")

        self.lbl_prof_pct.setText(f"{s['marge_pct']:.2f} %")
        self.lbl_prof_pct.setStyleSheet(f"color: {prof_color}; background-color: {prof_bg}; padding: 4px 8px; border-radius: 4px;")

        # 3. Populate Inflows (Profitabilité réel)
        inflows = stats["entrees"]["items"]
        outflows = stats["sorties"]["items"]
        profitabilite_reel = s["profitabilite_reelle"]
        reste_profit = s["reste_profitabilite"]
        ca_total = s["ca_global"]

        f_hdr = QFont("Arial", 11, QFont.Bold)
        f_bold = QFont("Arial", 10, QFont.Bold)
        f_regular = QFont("Arial", 10)
        f_italic = QFont("Arial", 10)
        f_italic.setItalic(True)
        months_names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
                        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]

        # Top Table: Profitabilité réel
        top_rows = 2 + len(inflows) + (1 if len(inflows) > 0 else 0)
        self.tbl_profitabilite_reel.setRowCount(top_rows)
        self.tbl_profitabilite_reel.setFixedHeight(top_rows * 34 + 2)

        # Header Row 0
        header_item = QTableWidgetItem("Profitabilité réel")
        header_item.setFont(f_hdr)
        header_item.setTextAlignment(Qt.AlignCenter)
        header_item.setBackground(QColor("#007572"))
        header_item.setForeground(QColor("#ffffff"))
        self.tbl_profitabilite_reel.setItem(0, 0, header_item)
        header_item_r = QTableWidgetItem("")
        header_item_r.setBackground(QColor("#007572"))
        self.tbl_profitabilite_reel.setItem(0, 1, header_item_r)
        self.tbl_profitabilite_reel.setSpan(0, 0, 1, 2)

        # Row 1: Profitabilité Base
        it_lbl = QTableWidgetItem("Profitabilité (Mois actif)")
        it_lbl.setFont(f_bold)
        it_lbl.setBackground(QColor("#f8fafc"))
        it_lbl.setForeground(QColor("#1e293b"))
        self.tbl_profitabilite_reel.setItem(1, 0, it_lbl)

        val_str = f"{base_profit:,.2f} DA" if base_profit != 0 else "-"
        it_val = QTableWidgetItem(val_str)
        it_val.setFont(f_bold)
        it_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        it_val.setBackground(QColor("#f8fafc"))
        it_val.setForeground(QColor("#007572" if base_profit >= 0 else "#dc2626"))
        self.tbl_profitabilite_reel.setItem(1, 1, it_val)

        # Inflow rows
        cur_r = 2
        for inf in inflows:
            src_m = inf.get('source_mois', 1)
            src_y = inf.get('source_annee', '')
            src_name = months_names[src_m - 1].upper() if (isinstance(src_m, int) and 1 <= src_m <= 12) else str(src_m)
            des = inf.get('designation') or f"MOUVEMENT PROFITABILITÉ - REÇU DE {src_name} {src_y}"

            it_inf_lbl = QTableWidgetItem(f"📥 {des}")
            it_inf_lbl.setFont(f_regular)
            it_inf_lbl.setBackground(QColor("#ffffff"))
            it_inf_lbl.setForeground(QColor("#0f766e"))
            self.tbl_profitabilite_reel.setItem(cur_r, 0, it_inf_lbl)

            it_inf_val = QTableWidgetItem(f"{float(inf['amount']):,.2f} DA")
            it_inf_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it_inf_val.setBackground(QColor("#ffffff"))
            it_inf_val.setForeground(QColor("#0f766e"))
            it_inf_val.setFont(f_bold)
            self.tbl_profitabilite_reel.setItem(cur_r, 1, it_inf_val)
            cur_r += 1

        if inflows:
            it_tot_lbl = QTableWidgetItem("Total Profitabilité Réelle (avec Entrées)")
            it_tot_lbl.setFont(f_bold)
            it_tot_lbl.setBackground(QColor("#f0fdfa"))
            it_tot_lbl.setForeground(QColor("#004d40"))
            self.tbl_profitabilite_reel.setItem(cur_r, 0, it_tot_lbl)

            it_tot_val = QTableWidgetItem(f"{profitabilite_reel:,.2f} DA")
            it_tot_val.setFont(f_bold)
            it_tot_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it_tot_val.setBackground(QColor("#f0fdfa"))
            it_tot_val.setForeground(QColor("#004d40"))
            self.tbl_profitabilite_reel.setItem(cur_r, 1, it_tot_val)

        # 4. Populate Outflows (MOUVEMENT PROFITABILITÉ)
        outflow_count = len(outflows)
        bot_rows = 1 + (outflow_count if outflow_count > 0 else 1) + 2
        self.tbl_mouvement_prof.setRowCount(bot_rows)
        self.tbl_mouvement_prof.setFixedHeight(bot_rows * 34 + 2)

        # Header Row 0
        hdr_mvt = QTableWidgetItem("MOUVEMENT PROFITABILITÉ")
        hdr_mvt.setFont(f_hdr)
        hdr_mvt.setTextAlignment(Qt.AlignCenter)
        hdr_mvt.setBackground(QColor("#007572"))
        hdr_mvt.setForeground(QColor("#ffffff"))
        self.tbl_mouvement_prof.setItem(0, 0, hdr_mvt)
        hdr_mvt_r = QTableWidgetItem("")
        hdr_mvt_r.setBackground(QColor("#007572"))
        self.tbl_mouvement_prof.setItem(0, 1, hdr_mvt_r)
        self.tbl_mouvement_prof.setSpan(0, 0, 1, 2)

        row_idx = 1
        if outflows:
            for out in outflows:
                des_item = QTableWidgetItem(f"📤 {out.get('designation', '')}")
                des_item.setFont(f_regular)
                des_item.setData(Qt.UserRole, out)
                des_item.setBackground(QColor("#ffffff"))
                des_item.setForeground(QColor("#1e293b"))
                self.tbl_mouvement_prof.setItem(row_idx, 0, des_item)

                amt_item = QTableWidgetItem(f"{float(out.get('amount', 0.0)):,.2f} DA")
                amt_item.setFont(f_bold)
                amt_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                amt_item.setData(Qt.UserRole, out)
                amt_item.setBackground(QColor("#ffffff"))
                amt_item.setForeground(QColor("#0f172a"))
                self.tbl_mouvement_prof.setItem(row_idx, 1, amt_item)
                row_idx += 1
        else:
            it_empty = QTableWidgetItem("Aucun mouvement de profitabilité transféré ce mois")
            it_empty.setFont(f_italic)
            it_empty.setForeground(QColor("#94a3b8"))
            it_empty.setBackground(QColor("#ffffff"))
            self.tbl_mouvement_prof.setItem(row_idx, 0, it_empty)

            it_empty_dash = QTableWidgetItem("-")
            it_empty_dash.setTextAlignment(Qt.AlignCenter)
            it_empty_dash.setForeground(QColor("#94a3b8"))
            it_empty_dash.setBackground(QColor("#ffffff"))
            self.tbl_mouvement_prof.setItem(row_idx, 1, it_empty_dash)
            row_idx += 1

        # Summary Row: Reste Profitabilité
        it_reste_lbl = QTableWidgetItem("Reste Profitabilité")
        it_reste_lbl.setFont(f_bold)
        it_reste_lbl.setBackground(QColor("#e0f2f1"))
        it_reste_lbl.setForeground(QColor("#004d40"))
        self.tbl_mouvement_prof.setItem(row_idx, 0, it_reste_lbl)

        val_reste_str = f"{reste_profit:,.2f} DA" if reste_profit != 0 else "-"
        it_reste_val = QTableWidgetItem(val_reste_str)
        it_reste_val.setFont(f_bold)
        it_reste_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        it_reste_val.setBackground(QColor("#e0f2f1"))
        it_reste_val.setForeground(QColor("#004d40" if reste_profit >= 0 else "#dc2626"))
        self.tbl_mouvement_prof.setItem(row_idx, 1, it_reste_val)
        row_idx += 1

        # Summary Row: % Reste Profitabilité / Chiffre d'Affaire
        it_pct_lbl = QTableWidgetItem("% Reste Profitabilité / Chiffre d'Affaire")
        it_pct_lbl.setFont(f_bold)
        it_pct_lbl.setBackground(QColor("#f0fdfa"))
        it_pct_lbl.setForeground(QColor("#004d40"))
        self.tbl_mouvement_prof.setItem(row_idx, 0, it_pct_lbl)

        if ca_total > 0:
            pct_val = (reste_profit / ca_total) * 100.0
            pct_str = f"{pct_val:.2f} %"
            pct_color = "#16a34a" if pct_val >= 0 else "#dc2626"
        else:
            pct_str = "#DIV/0!"
            pct_color = "#94a3b8"

        it_pct_val = QTableWidgetItem(pct_str)
        it_pct_val.setFont(f_bold)
        it_pct_val.setTextAlignment(Qt.AlignCenter)
        it_pct_val.setBackground(QColor("#f0fdfa"))
        it_pct_val.setForeground(QColor(pct_color))
        self.tbl_mouvement_prof.setItem(row_idx, 1, it_pct_val)
