"""Executive Financial Dashboard View with Responsive Tabs, Pastel Styling, and Interactive Charts."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton,
    QScrollArea, QFrame, QSplitter, QAbstractItemView, QTabWidget, QGridLayout,
    QToolTip
)
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QFont, QColor, QPainter, QPen, QBrush, QCursor
from PySide6.QtCharts import (
    QChart, QChartView, QBarSeries, QBarSet, QPieSeries, QPieSlice,
    QLineSeries, QValueAxis, QBarCategoryAxis, QCategoryAxis
)
from database import data_manager


class DashboardView(QWidget):
    """Comprehensive Executive Dashboard with responsive tabs, KPI summary cards, and interactive charts."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(15, 10, 15, 15)
        root_layout.setSpacing(10)

        # -------------------------------------------------------------
        # 1. Top Control Bar (Title, Year Selector, Refresh)
        # -------------------------------------------------------------
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(12)

        lbl_page_title = QLabel("TABLEAU DE BORD EXÉCUTIF & BILAN ANNUEL")
        lbl_page_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #007572;")
        top_bar.addWidget(lbl_page_title)

        top_bar.addStretch()

        lbl_year = QLabel("Exercice (Année) :")
        lbl_year.setStyleSheet("font-size: 13px; font-weight: bold; color: #334155;")
        top_bar.addWidget(lbl_year)

        self.cb_year = QComboBox()
        self.cb_year.addItems(["2024", "2025", "2026", "2027", "2028"])
        self.cb_year.setStyleSheet("""
            QComboBox {
                padding: 5px 14px;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background-color: #ffffff;
                font-weight: bold;
                font-size: 13px;
                min-width: 90px;
                color: #007572;
            }
            QComboBox:hover { border-color: #007572; }
        """)
        curr_year_str = str(date.today().year)
        idx = self.cb_year.findText(curr_year_str)
        if idx >= 0:
            self.cb_year.setCurrentIndex(idx)
        self.cb_year.currentIndexChanged.connect(self.load_data)
        top_bar.addWidget(self.cb_year)

        self.btn_refresh = QPushButton("🔄 Actualiser")
        self.btn_refresh.setCursor(Qt.PointingHandCursor)
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                padding: 6px 18px;
                font-weight: bold;
                background-color: #007572;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #005a58; }
            QPushButton:pressed { background-color: #004341; }
        """)
        self.btn_refresh.clicked.connect(self.load_data)
        top_bar.addWidget(self.btn_refresh)

        root_layout.addLayout(top_bar)

        # -------------------------------------------------------------
        # 2. Executive KPI Cards (Top 4 Metrics)
        # -------------------------------------------------------------
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(12)

        self.card_ca = self.create_kpi_card("Chiffre d'Affaire Global", "0,00 DZD", "#007572", "#f0fdfa")
        self.card_dep = self.create_kpi_card("Total Dépenses Annuelles", "0,00 DZD", "#b91c1c", "#fef2f2")
        self.card_profit = self.create_kpi_card("Profitabilité Nette", "0,00 DZD", "#16a34a", "#f0fdf4")
        self.card_prel = self.create_kpi_card("Total Prélèvements / Analyses", "0", "#0284c7", "#f0f9ff")

        kpi_layout.addWidget(self.card_ca)
        kpi_layout.addWidget(self.card_dep)
        kpi_layout.addWidget(self.card_profit)
        kpi_layout.addWidget(self.card_prel)

        root_layout.addLayout(kpi_layout)

        # -------------------------------------------------------------
        # 3. Main Multi-Tab Navigation
        # -------------------------------------------------------------
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #e2e8f0;
                background-color: #ffffff;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #f1f5f9;
                color: #475569;
                padding: 9px 22px;
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #cbd5e1;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #007572;
                color: #ffffff;
                border-color: #007572;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e2e8f0;
                color: #1e293b;
            }
        """)

        # Tab 1: Detailed Table
        self.tab_table = self.create_table_tab()
        self.tabs.addTab(self.tab_table, "📋 TABLEAU ANNUEL DÉTAILLÉ")

        # Tab 2: Visual Charts
        self.tab_charts = self.create_charts_tab()
        self.tabs.addTab(self.tab_charts, "📈 GRAPHIQUES & STATISTIQUES")

        # Tab 3: Monthly History
        self.tab_history = self.create_history_tab()
        self.tabs.addTab(self.tab_history, "📌 HISTORIQUE & TENDANCES")

        root_layout.addWidget(self.tabs)

    def create_kpi_card(self, title: str, initial_value: str, text_color: str, bg_color: str) -> QGroupBox:
        card = QGroupBox()
        card.setStyleSheet(f"""
            QGroupBox {{
                background-color: {bg_color};
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 6px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #64748b; font-size: 11px; font-weight: 600;")
        lbl_title.setAlignment(Qt.AlignCenter)

        lbl_value = QLabel(initial_value)
        lbl_value.setStyleSheet(f"color: {text_color}; font-size: 17px; font-weight: bold;")
        lbl_value.setAlignment(Qt.AlignCenter)

        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)

        card.value_label = lbl_value
        return card

    def create_table_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)

        # Header Info Banner
        lbl_banner = QLabel("ℹ️ <b>Bilan Annuel Complet</b> — Tous les montants sont exprimés en Dinars Algériens (DZD). Les valeurs nulles sont masquées pour faciliter la lecture.")
        lbl_banner.setStyleSheet("color: #475569; font-size: 11px; padding: 4px 8px; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 4px;")
        layout.addWidget(lbl_banner)

        # Main Table Widget with Scrollbars
        self.tbl_bilan = QTableWidget()
        self.tbl_bilan.setColumnCount(14)
        self.tbl_bilan.setRowCount(28)
        self.tbl_bilan.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_bilan.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_bilan.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tbl_bilan.verticalHeader().setVisible(False)
        self.tbl_bilan.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tbl_bilan.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tbl_bilan.setStyleSheet("""
            QTableWidget {
                border: 1px solid #cbd5e1;
                gridline-color: #e2e8f0;
                background-color: #ffffff;
                font-size: 11px;
                selection-background-color: #e0f2fe;
                selection-color: #0f172a;
            }
            QHeaderView::section {
                background-color: #007572;
                color: #ffffff;
                font-weight: bold;
                font-size: 11px;
                padding: 6px 4px;
                border: 1px solid #005a58;
            }
        """)

        self.setup_table_headers()
        layout.addWidget(self.tbl_bilan)
        return widget

    def create_charts_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background-color: #ffffff;")

        container = QWidget()
        layout = QGridLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(14)

        chart_frame_style = "border: 1px solid #e2e8f0; border-radius: 8px; background-color: #ffffff;"

        # 1. Bilan Multi-Bar Chart (Top Left)
        self.chart_bilan = QChart()
        self.chart_bilan.setTitle("Bilan Comparatif Mensuel")
        self.chart_bilan.setTitleFont(QFont("Arial", 11, QFont.Bold))
        self.chart_bilan.legend().setVisible(True)
        self.chart_bilan.legend().setAlignment(Qt.AlignTop)

        self.chart_bilan_view = QChartView(self.chart_bilan)
        self.chart_bilan_view.setRenderHint(QPainter.Antialiasing)
        self.chart_bilan_view.setMinimumHeight(350)
        self.chart_bilan_view.setStyleSheet(chart_frame_style)
        layout.addWidget(self.chart_bilan_view, 0, 0)

        # 2. Chiffre d'Affaire Pie Chart (Top Right)
        self.chart_ca = QChart()
        self.chart_ca.setTitle("Répartition du Chiffre d'Affaire")
        self.chart_ca.setTitleFont(QFont("Arial", 11, QFont.Bold))
        self.chart_ca.legend().setVisible(True)
        self.chart_ca.legend().setAlignment(Qt.AlignRight)

        self.chart_ca_view = QChartView(self.chart_ca)
        self.chart_ca_view.setRenderHint(QPainter.Antialiasing)
        self.chart_ca_view.setMinimumHeight(350)
        self.chart_ca_view.setStyleSheet(chart_frame_style)
        layout.addWidget(self.chart_ca_view, 0, 1)

        # 3. Prélèvements Multi-Line Trend Chart (Bottom Left)
        self.chart_prel = QChart()
        self.chart_prel.setTitle("Évolution des Prélèvements & Échantillons")
        self.chart_prel.setTitleFont(QFont("Arial", 11, QFont.Bold))
        self.chart_prel.legend().setVisible(True)
        self.chart_prel.legend().setAlignment(Qt.AlignTop)

        self.chart_prel_view = QChartView(self.chart_prel)
        self.chart_prel_view.setRenderHint(QPainter.Antialiasing)
        self.chart_prel_view.setMinimumHeight(350)
        self.chart_prel_view.setStyleSheet(chart_frame_style)
        layout.addWidget(self.chart_prel_view, 1, 0)

        # 4. Dépenses Donut Chart (Bottom Right)
        self.chart_dep = QChart()
        self.chart_dep.setTitle("Structure des Dépenses & Charges")
        self.chart_dep.setTitleFont(QFont("Arial", 11, QFont.Bold))
        self.chart_dep.legend().setVisible(True)
        self.chart_dep.legend().setAlignment(Qt.AlignRight)

        self.chart_dep_view = QChartView(self.chart_dep)
        self.chart_dep_view.setRenderHint(QPainter.Antialiasing)
        self.chart_dep_view.setMinimumHeight(350)
        self.chart_dep_view.setStyleSheet(chart_frame_style)
        layout.addWidget(self.chart_dep_view, 1, 1)

        scroll.setWidget(container)
        return scroll

    def create_history_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        lbl_hist_title = QLabel("Historique de Profitabilité Mensuelle des 12 Derniers Mois")
        lbl_hist_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #007572;")
        layout.addWidget(lbl_hist_title)

        self.tbl_history = QTableWidget()
        self.tbl_history.setColumnCount(6)
        self.tbl_history.setHorizontalHeaderLabels([
            "Année", "Mois", "Chiffre d'Affaire", "Total Dépenses", "Masse Salariale (Paie)", "Profitabilité Nette"
        ])
        self.tbl_history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_history.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_history.verticalHeader().setVisible(False)
        self.tbl_history.setStyleSheet("""
            QTableWidget {
                border: 1px solid #cbd5e1;
                gridline-color: #f1f5f9;
                background-color: #ffffff;
                border-radius: 6px;
            }
            QHeaderView::section {
                background-color: #007572;
                color: white;
                font-weight: bold;
                padding: 6px;
                border: none;
            }
        """)
        layout.addWidget(self.tbl_history)
        return widget

    def setup_table_headers(self):
        year_str = self.cb_year.currentText()
        short_yr = year_str[-2:]
        month_abbrs = ["JAN", "FÉV", "MAR", "AVR", "MAI", "JUIN", "JUIL", "AOÛT", "SEPT", "OCT", "NOV", "DÉC"]
        headers = ["MOIS / RUBRIQUE"] + [f"{m} {short_yr}" for m in month_abbrs] + [f"TOTAL {year_str}"]

        self.tbl_bilan.setHorizontalHeaderLabels(headers)
        self.tbl_bilan.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tbl_bilan.horizontalHeader().setMinimumSectionSize(95)
        for col in range(1, 14):
            self.tbl_bilan.horizontalHeader().setSectionResizeMode(col, QHeaderView.Stretch)

    def load_data(self):
        try:
            year = int(self.cb_year.currentText())
        except ValueError:
            year = date.today().year

        self.setup_table_headers()
        data = data_manager.dashboard.get_annual_bilan(year)
        self.update_kpis(data)
        self.populate_table(data)
        self.update_charts(data)
        self.populate_history_table()

    def update_kpis(self, data: dict):
        totals = data.get("totals", {})
        tot_ca = totals.get("chiffre_affaire", 0.0)
        tot_dep = totals.get("total_depenses", 0.0)
        tot_prof = totals.get("profitabilite_base", 0.0)
        tot_prel = totals.get("total_prelevements", 0)

        self.card_ca.value_label.setText(f"{tot_ca:,.2f} DZD".replace(",", " ").replace(".", ","))
        self.card_dep.value_label.setText(f"{tot_dep:,.2f} DZD".replace(",", " ").replace(".", ","))

        prof_str = f"{tot_prof:,.2f} DZD".replace(",", " ").replace(".", ",")
        self.card_profit.value_label.setText(prof_str)
        if tot_prof >= 0:
            self.card_profit.value_label.setStyleSheet("color: #16a34a; font-size: 17px; font-weight: bold;")
        else:
            self.card_profit.value_label.setStyleSheet("color: #dc2626; font-size: 17px; font-weight: bold;")

        self.card_prel.value_label.setText(f"{tot_prel:,}".replace(",", " "))

    def populate_table(self, data: dict):
        months = data.get("months", [])
        totals = data.get("totals", {})

        f_regular = QFont("Arial", 9)
        f_bold = QFont("Arial", 9, QFont.Bold)

        # Row definitions with calm pastel background tones
        rows_def = [
            # Section 1: Revenue & Prélèvements
            (0, "Caisse Clientèle Ville", "caisse_clientele", "#ffffff", "#1e293b", False, "money"),
            (1, "Conventions", "conventions", "#ffffff", "#1e293b", False, "money"),
            (2, "Sous-Traitants", "sous_traitants", "#ffffff", "#1e293b", False, "money"),
            (3, "Entrées Supplémentaires", "entrees_supp", "#ffffff", "#1e293b", False, "money"),
            (4, "Chiffre d'Affaire / Mois", "chiffre_affaire", "#dcfce7", "#14532d", True, "money"),  # Calm Pastel Green
            (5, "Prélèvements Clientèle Ville", "prelevements_clientele", "#ffffff", "#1e293b", False, "int"),
            (6, "Prélèvements Conventions", "prelevements_conventions", "#ffffff", "#1e293b", False, "int"),
            (7, "Prélèvements Sous-Traitants", "prelevements_sous_traitants", "#ffffff", "#1e293b", False, "int"),
            (8, "Total Prélèvements", "total_prelevements", "#e0f2fe", "#075985", True, "int"),        # Calm Pastel Cyan

            # Section 2: Dépenses Categories (Clean White rows, calm pastel for total)
            (9, "RÉACTIFS & CONSOMMABLE", "reactifs_consommable", "#ffffff", "#334155", False, "dep_money"),
            (10, "SOUS-TRAITANCES", "sous_traitances", "#ffffff", "#334155", False, "dep_money"),
            (11, "IMPÔTS", "impots", "#ffffff", "#334155", False, "dep_money"),
            (12, "INFORMATIQUE & BUREAUTIQUE", "informatique_bureautique", "#ffffff", "#334155", False, "dep_money"),
            (13, "VÉHICULE DE SERVICE", "vehicule_service", "#ffffff", "#334155", False, "dep_money"),
            (14, "LOCATION", "location", "#ffffff", "#334155", False, "dep_money"),
            (15, "ÉNERGIE LABO", "energie_labo", "#ffffff", "#334155", False, "dep_money"),
            (16, "DÉPENSES INTERNES", "depenses_internes", "#ffffff", "#334155", False, "dep_money"),
            (17, "SALAIRES", "salaires", "#ffffff", "#334155", False, "dep_money"),
            (18, "TRANSPORT SOUS-TRAITANTS", "transport_sous_traitants", "#ffffff", "#334155", False, "dep_money"),
            (19, "AUTRES DÉPENSES", "autres_depenses", "#ffffff", "#334155", False, "dep_money"),
            (20, "INVESTISSEMENT", "investissement", "#ffffff", "#334155", False, "dep_money"),
            (21, "Total Dépenses", "total_depenses", "#fee2e2", "#991b1b", True, "money"),            # Calm Pastel Rose

            # Section 3: Bilan & Profitabilité (Calm Warm/Cyan tones)
            (22, "Chiffre d'Affaire", "chiffre_affaire", "#fef9c3", "#713f12", True, "money"),         # Soft Yellow
            (23, "Dépenses", "total_depenses", "#fef9c3", "#713f12", True, "money"),
            (24, "Profitabilité (CA+ST)-(FR+DEP+PAIE)", "profitabilite_base", "#fef9c3", "#713f12", True, "money"),
            (25, "% Profitabilité / Chiffre d'Affaire", "marge_pct", "#fef9c3", "#713f12", True, "pct"),
            (26, "Reste Profitabilité", "reste_profitabilite", "#e0f2fe", "#075985", True, "money"),   # Soft Sky Blue
            (27, "% Reste Profitabilité / Chiffre d'Affaire", "reste_pct", "#e0f2fe", "#075985", True, "pct"),
        ]

        def fmt_val(val, vtype, ca_val=None):
            if vtype == "money" or vtype == "dep_money":
                num = float(val or 0.0)
                if num == 0.0:
                    return ""
                return f"{num:,.2f}".replace(",", " ").replace(".", ",")
            elif vtype == "int":
                cnt = int(val or 0)
                return str(cnt) if cnt > 0 else ""
            elif vtype == "pct":
                if ca_val is not None and ca_val == 0.0:
                    return ""
                pct = float(val or 0.0)
                return f"{pct:.2f}%" if pct != 0.0 else ""
            return str(val)

        for r_idx, title, key, bg_color, fg_color, is_bold, vtype in rows_def:
            # Col 0: Title Label
            it_title = QTableWidgetItem(f" {title}")
            it_title.setFont(f_bold if is_bold else f_regular)
            it_title.setBackground(QColor(bg_color))
            it_title.setForeground(QColor(fg_color))
            self.tbl_bilan.setItem(r_idx, 0, it_title)

            # Cols 1 to 12: Months
            for m_idx in range(12):
                m_data = months[m_idx] if m_idx < len(months) else {}
                ca_val = m_data.get("chiffre_affaire", 0.0)

                if vtype == "dep_money":
                    val = m_data.get("depenses", {}).get(key, 0.0)
                else:
                    val = m_data.get(key, 0.0)

                txt = fmt_val(val, vtype, ca_val)
                it_val = QTableWidgetItem(txt)
                it_val.setFont(f_bold if is_bold else f_regular)
                it_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if vtype != "int" else Qt.AlignCenter)
                it_val.setBackground(QColor(bg_color))
                it_val.setForeground(QColor(fg_color))
                self.tbl_bilan.setItem(r_idx, m_idx + 1, it_val)

            # Col 13: Total Column
            tot_ca = totals.get("chiffre_affaire", 0.0)
            if vtype == "dep_money":
                tot_val = totals.get("depenses", {}).get(key, 0.0)
            else:
                tot_val = totals.get(key, 0.0)

            tot_txt = fmt_val(tot_val, vtype, tot_ca)
            it_tot = QTableWidgetItem(tot_txt)
            it_tot.setFont(f_bold)
            it_tot.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if vtype != "int" else Qt.AlignCenter)
            it_tot.setBackground(QColor(bg_color))
            it_tot.setForeground(QColor(fg_color))
            self.tbl_bilan.setItem(r_idx, 13, it_tot)

    def update_charts(self, data: dict):
        months = data.get("months", [])
        totals = data.get("totals", {})
        year = data.get("year", date.today().year)

        month_labels = ["JAN", "FÉV", "MAR", "AVR", "MAI", "JUIN", "JUIL", "AOÛT", "SEPT", "OCT", "NOV", "DÉC"]

        # -------------------------------------------------------------
        # 1. Bilan Multi-Bar Chart with Shortened Scaled Axis
        # -------------------------------------------------------------
        self.chart_bilan.removeAllSeries()
        for ax in self.chart_bilan.axes():
            self.chart_bilan.removeAxis(ax)

        self.chart_bilan.setTitle(f"Bilan Comparatif Mensuel {year}")

        series_bilan = QBarSeries()
        set_ca = QBarSet("Chiffre d'Affaire")
        set_ca.setColor(QColor("#15803d"))

        set_dep = QBarSet("Dépenses")
        set_dep.setColor(QColor("#dc2626"))

        set_prof = QBarSet("Profitabilité")
        set_prof.setColor(QColor("#f59e0b"))

        set_reste = QBarSet("Reste Profitabilité")
        set_reste.setColor(QColor("#0284c7"))

        max_val = 1000.0
        for m in months:
            ca_v = float(m.get("chiffre_affaire", 0.0))
            dep_v = float(m.get("total_depenses", 0.0))
            prof_v = float(m.get("profitabilite_base", 0.0))
            reste_v = float(m.get("reste_profitabilite", 0.0))

            set_ca.append(ca_v)
            set_dep.append(dep_v)
            set_prof.append(prof_v)
            set_reste.append(reste_v)

            max_val = max(max_val, ca_v, dep_v, prof_v, reste_v)

        series_bilan.append(set_ca)
        series_bilan.append(set_dep)
        series_bilan.append(set_prof)
        series_bilan.append(set_reste)

        # Hover Tooltip Handler for Bars
        def on_bar_hovered(status, index, barset):
            if status and 0 <= index < len(month_labels):
                amt = barset.at(index)
                m_name = month_labels[index]
                QToolTip.showText(QCursor.pos(), f"{barset.label()} ({m_name} {year}): {amt:,.2f} DZD")
            else:
                QToolTip.hideText()

        set_ca.hovered.connect(lambda s, idx, b=set_ca: on_bar_hovered(s, idx, b))
        set_dep.hovered.connect(lambda s, idx, b=set_dep: on_bar_hovered(s, idx, b))
        set_prof.hovered.connect(lambda s, idx, b=set_prof: on_bar_hovered(s, idx, b))
        set_reste.hovered.connect(lambda s, idx, b=set_reste: on_bar_hovered(s, idx, b))

        self.chart_bilan.addSeries(series_bilan)

        axis_x = QBarCategoryAxis()
        axis_x.append(month_labels)
        self.chart_bilan.addAxis(axis_x, Qt.AlignBottom)
        series_bilan.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setRange(0, max_val * 1.15)
        if max_val >= 1_000_000:
            axis_y.setLabelFormat("%.1f M")
        elif max_val >= 1_000:
            axis_y.setLabelFormat("%.0f k")
        else:
            axis_y.setLabelFormat("%.0f")
        self.chart_bilan.addAxis(axis_y, Qt.AlignLeft)
        series_bilan.attachAxis(axis_y)

        # -------------------------------------------------------------
        # 2. Chiffre d'Affaire Pie Chart (Hover Tooltips & Filter Zero)
        # -------------------------------------------------------------
        self.chart_ca.removeAllSeries()
        self.chart_ca.setTitle(f"Répartition du Chiffre d'Affaire {year}")

        series_ca_pie = QPieSeries()
        tot_ca = totals.get("chiffre_affaire", 0.0)

        ca_components = [
            ("Caisse Clientèle Ville", totals.get("caisse_clientele", 0.0), "#1d4ed8"),
            ("Conventions", totals.get("conventions", 0.0), "#c2410c"),
            ("Sous-Traitants", totals.get("sous_traitants", 0.0), "#15803d"),
            ("Entrées Supplémentaires", totals.get("entrees_supp", 0.0), "#ca8a04"),
        ]

        for name, val, color in ca_components:
            if val > 0:
                pct = (val / tot_ca * 100.0) if tot_ca > 0 else 0.0
                sl = series_ca_pie.append(name, val)
                sl.setColor(QColor(color))
                # Only show permanent label if slice is significant (>= 3%)
                if pct >= 3.0:
                    sl.setLabel(f"{name}\n{pct:.1f}%")
                    sl.setLabelVisible(True)
                else:
                    sl.setLabelVisible(False)

                # Connect hover tooltip
                def make_pie_hover(target_slice, n_val=name, a_val=val, p_val=pct):
                    def handle_hover(state):
                        target_slice.setExploded(state)
                        if state:
                            QToolTip.showText(QCursor.pos(), f"{n_val}: {a_val:,.2f} DZD ({p_val:.1f}%)")
                        else:
                            QToolTip.hideText()
                    return handle_hover

                sl.hovered.connect(make_pie_hover(sl))

        if not series_ca_pie.slices():
            sl = series_ca_pie.append("Aucune recette", 1)
            sl.setColor(QColor("#cbd5e1"))

        self.chart_ca.addSeries(series_ca_pie)

        # -------------------------------------------------------------
        # 3. Prélèvements Multi-Line Trend Chart
        # -------------------------------------------------------------
        self.chart_prel.removeAllSeries()
        for ax in self.chart_prel.axes():
            self.chart_prel.removeAxis(ax)

        self.chart_prel.setTitle(f"Évolution des Prélèvements {year}")

        line_cv = QLineSeries()
        line_cv.setName("Clientèle Ville")
        line_cv.setColor(QColor("#0284c7"))
        line_cv.setPointsVisible(True)

        line_conv = QLineSeries()
        line_conv.setName("Conventions")
        line_conv.setColor(QColor("#f97316"))
        line_conv.setPointsVisible(True)

        line_st = QLineSeries()
        line_st.setName("Sous-Traitants")
        line_st.setColor(QColor("#16a34a"))
        line_st.setPointsVisible(True)

        max_prel = 5
        for i, m in enumerate(months):
            c_cv = m.get("prelevements_clientele", 0)
            c_conv = m.get("prelevements_conventions", 0)
            c_st = m.get("prelevements_sous_traitants", 0)
            line_cv.append(i, c_cv)
            line_conv.append(i, c_conv)
            line_st.append(i, c_st)
            max_prel = max(max_prel, c_cv, c_conv, c_st)

        # Tooltip on points
        def connect_line_hover(line, name):
            def on_point_hover(point, state):
                if state:
                    idx = int(point.x())
                    m_lbl = month_labels[idx] if 0 <= idx < len(month_labels) else ""
                    QToolTip.showText(QCursor.pos(), f"{name} ({m_lbl}): {int(point.y())} prélèvements")
                else:
                    QToolTip.hideText()
            line.hovered.connect(on_point_hover)

        connect_line_hover(line_cv, "Clientèle Ville")
        connect_line_hover(line_conv, "Conventions")
        connect_line_hover(line_st, "Sous-Traitants")

        self.chart_prel.addSeries(line_cv)
        self.chart_prel.addSeries(line_conv)
        self.chart_prel.addSeries(line_st)

        axis_prel_x = QCategoryAxis()
        for i, lbl in enumerate(month_labels):
            axis_prel_x.append(lbl, i)
        axis_prel_x.setRange(0, 11)
        self.chart_prel.addAxis(axis_prel_x, Qt.AlignBottom)
        line_cv.attachAxis(axis_prel_x)
        line_conv.attachAxis(axis_prel_x)
        line_st.attachAxis(axis_prel_x)

        axis_prel_y = QValueAxis()
        axis_prel_y.setRange(0, max_prel + 4)
        axis_prel_y.setLabelFormat("%d")
        self.chart_prel.addAxis(axis_prel_y, Qt.AlignLeft)
        line_cv.attachAxis(axis_prel_y)
        line_conv.attachAxis(axis_prel_y)
        line_st.attachAxis(axis_prel_y)

        # -------------------------------------------------------------
        # 4. Dépenses Donut Chart (Filter Zero & Slices < 4% from Labels)
        # -------------------------------------------------------------
        self.chart_dep.removeAllSeries()
        self.chart_dep.setTitle(f"Structure des Dépenses {year}")

        series_dep = QPieSeries()
        series_dep.setHoleSize(0.45)

        tot_dep = totals.get("total_depenses", 0.0)
        dep_dict = totals.get("depenses", {})

        dep_palette = [
            ("#475569", "RÉACTIFS & CONSOMMABLE", dep_dict.get("reactifs_consommable", 0.0)),
            ("#ea580c", "SOUS-TRAITANCES", dep_dict.get("sous_traitances", 0.0)),
            ("#b91c1c", "IMPÔTS", dep_dict.get("impots", 0.0)),
            ("#ca8a04", "INFORMATIQUE & BUREAUTIQUE", dep_dict.get("informatique_bureautique", 0.0)),
            ("#0284c7", "VÉHICULE DE SERVICE", dep_dict.get("vehicule_service", 0.0)),
            ("#9333ea", "LOCATION", dep_dict.get("location", 0.0)),
            ("#0d9488", "ÉNERGIE LABO", dep_dict.get("energie_labo", 0.0)),
            ("#f43f5e", "DÉPENSES INTERNES", dep_dict.get("depenses_internes", 0.0)),
            ("#15803d", "SALAIRES", dep_dict.get("salaires", 0.0)),
            ("#eab308", "TRANSPORT SOUS-TRAITANTS", dep_dict.get("transport_sous_traitants", 0.0)),
            ("#64748b", "AUTRES DÉPENSES", dep_dict.get("autres_depenses", 0.0)),
            ("#94a3b8", "INVESTISSEMENT", dep_dict.get("investissement", 0.0)),
        ]

        for color, label, amt in dep_palette:
            if amt > 0:
                pct = (amt / tot_dep * 100.0) if tot_dep > 0 else 0.0
                sl = series_dep.append(label, amt)
                sl.setColor(QColor(color))
                # Only show permanent label if slice is >= 4% to avoid overlapping
                if pct >= 4.0:
                    sl.setLabel(f"{label}\n{pct:.1f}%")
                    sl.setLabelVisible(True)
                else:
                    sl.setLabelVisible(False)

                # Connect hover tooltip
                def make_dep_hover(target_slice, n_lbl=label, a_val=amt, p_val=pct):
                    def handle_hover(state):
                        target_slice.setExploded(state)
                        if state:
                            QToolTip.showText(QCursor.pos(), f"{n_lbl}: {a_val:,.2f} DZD ({p_val:.1f}%)")
                        else:
                            QToolTip.hideText()
                    return handle_hover

                sl.hovered.connect(make_dep_hover(sl))

        if not series_dep.slices():
            sl = series_dep.append("Aucune dépense", 1)
            sl.setColor(QColor("#cbd5e1"))

        self.chart_dep.addSeries(series_dep)

    def populate_history_table(self):
        data = data_manager.dashboard.get_monthly_profitability()
        self.tbl_history.setRowCount(len(data))
        months_names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
                        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]

        for row_idx, row in enumerate(data):
            annee = row.get('annee', '')
            mois_num = row.get('mois', 1)
            mois_name = months_names[mois_num - 1] if (isinstance(mois_num, int) and 1 <= mois_num <= 12) else str(mois_num)

            ca = float(row.get('chiffre_affaire_total') or 0.0)
            dep = float(row.get('total_depenses') or 0.0)
            paie = float(row.get('total_paie') or 0.0)
            prof = float(row.get('profitabilite_nette') or 0.0)

            it_annee = QTableWidgetItem(str(annee))
            it_annee.setTextAlignment(Qt.AlignCenter)

            it_mois = QTableWidgetItem(mois_name)
            it_mois.setTextAlignment(Qt.AlignCenter)

            it_ca = QTableWidgetItem(f"{ca:,.2f} DZD".replace(",", " ").replace(".", ","))
            it_ca.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            it_dep = QTableWidgetItem(f"{dep:,.2f} DZD".replace(",", " ").replace(".", ","))
            it_dep.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            it_paie = QTableWidgetItem(f"{paie:,.2f} DZD".replace(",", " ").replace(".", ","))
            it_paie.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            it_prof = QTableWidgetItem(f"{prof:,.2f} DZD".replace(",", " ").replace(".", ","))
            it_prof.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it_prof.setFont(QFont("Arial", 9, QFont.Bold))
            if prof >= 0:
                it_prof.setForeground(QColor("#16a34a"))
            else:
                it_prof.setForeground(QColor("#dc2626"))

            self.tbl_history.setItem(row_idx, 0, it_annee)
            self.tbl_history.setItem(row_idx, 1, it_mois)
            self.tbl_history.setItem(row_idx, 2, it_ca)
            self.tbl_history.setItem(row_idx, 3, it_dep)
            self.tbl_history.setItem(row_idx, 4, it_paie)
            self.tbl_history.setItem(row_idx, 5, it_prof)

