from __future__ import annotations

from datetime import date
from decimal import Decimal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton,
    QScrollArea, QFrame, QSplitter, QAbstractItemView
)
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QFont, QColor, QPainter, QPen, QBrush
from PySide6.QtCharts import (
    QChart, QChartView, QBarSeries, QBarSet, QPieSeries, QPieSlice,
    QLineSeries, QValueAxis, QBarCategoryAxis, QCategoryAxis
)
from database import data_manager


class DashboardView(QWidget):
    """Annual Financial Balance and Executive Dashboard (Bilan Annuel & Détails par Mois)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 8, 10, 10)
        root_layout.setSpacing(8)

        # 1. Top Filter & Action Bar
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(5, 0, 5, 0)
        top_bar.setSpacing(12)

        lbl_page_title = QLabel("BILAN ANNUEL & DÉTAILS PAR MOIS")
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
                padding: 5px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 5px;
                background-color: #ffffff;
                font-weight: bold;
                font-size: 13px;
                min-width: 90px;
                color: #007572;
            }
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
        top_bar.addWidget(self.btn_refresh)

        root_layout.addLayout(top_bar)

        # 2. Scrollable Dashboard Area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background-color: #f8fafc;")

        container = QWidget()
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(5, 5, 5, 5)
        container_layout.setSpacing(12)

        # --- LEFT SIDE: Table + Bilan Multi-Bar Chart ---
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        # Main Bilan Table
        self.tbl_bilan = QTableWidget()
        self.tbl_bilan.setColumnCount(14)
        self.tbl_bilan.setRowCount(28)
        self.tbl_bilan.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_bilan.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tbl_bilan.verticalHeader().setVisible(False)
        self.tbl_bilan.setStyleSheet("""
            QTableWidget {
                border: 1px solid #000000;
                gridline-color: #000000;
                background-color: #ffffff;
                font-size: 11px;
            }
            QHeaderView::section {
                border: 1px solid #000000;
                padding: 4px;
                font-weight: bold;
            }
        """)
        self.setup_table_headers()
        self.tbl_bilan.setFixedHeight(750)
        left_layout.addWidget(self.tbl_bilan)

        # Bottom Bar Chart: Bilan 2026
        self.chart_bilan = QChart()
        self.chart_bilan.setTitle("Bilan")
        self.chart_bilan.setTitleFont(QFont("Arial", 12, QFont.Bold))
        self.chart_bilan.legend().setVisible(True)
        self.chart_bilan.legend().setAlignment(Qt.AlignTop)

        self.chart_bilan_view = QChartView(self.chart_bilan)
        self.chart_bilan_view.setRenderHint(QPainter.Antialiasing)
        self.chart_bilan_view.setFixedHeight(380)
        self.chart_bilan_view.setStyleSheet("border: 1px solid #000000; background-color: #ffffff;")
        left_layout.addWidget(self.chart_bilan_view)

        container_layout.addWidget(left_widget, stretch=6)

        # --- RIGHT SIDE: 3 Charts (CA Pie, Prélèvements Line, Dépenses Donut) ---
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        # Top Right: Chiffre d'Affaire Pie Chart
        self.chart_ca = QChart()
        self.chart_ca.setTitle("Chiffre d'Affaire")
        self.chart_ca.setTitleFont(QFont("Arial", 12, QFont.Bold))
        self.chart_ca.legend().setVisible(True)
        self.chart_ca.legend().setAlignment(Qt.AlignRight)

        self.chart_ca_view = QChartView(self.chart_ca)
        self.chart_ca_view.setRenderHint(QPainter.Antialiasing)
        self.chart_ca_view.setFixedHeight(360)
        self.chart_ca_view.setStyleSheet("border: 1px solid #000000; background-color: #ffffff;")
        right_layout.addWidget(self.chart_ca_view)

        # Middle Right: Prélèvements Line Chart
        self.chart_prel = QChart()
        self.chart_prel.setTitle("Prélèvements")
        self.chart_prel.setTitleFont(QFont("Arial", 12, QFont.Bold))
        self.chart_prel.legend().setVisible(True)
        self.chart_prel.legend().setAlignment(Qt.AlignTop)

        self.chart_prel_view = QChartView(self.chart_prel)
        self.chart_prel_view.setRenderHint(QPainter.Antialiasing)
        self.chart_prel_view.setFixedHeight(360)
        self.chart_prel_view.setStyleSheet("border: 1px solid #000000; background-color: #ffffff;")
        right_layout.addWidget(self.chart_prel_view)

        # Bottom Right: Dépenses Donut Chart
        self.chart_dep = QChart()
        self.chart_dep.setTitle("Dépenses")
        self.chart_dep.setTitleFont(QFont("Arial", 12, QFont.Bold))
        self.chart_dep.legend().setVisible(True)
        self.chart_dep.legend().setAlignment(Qt.AlignRight)

        self.chart_dep_view = QChartView(self.chart_dep)
        self.chart_dep_view.setRenderHint(QPainter.Antialiasing)
        self.chart_dep_view.setFixedHeight(380)
        self.chart_dep_view.setStyleSheet("border: 1px solid #000000; background-color: #ffffff;")
        right_layout.addWidget(self.chart_dep_view)

        container_layout.addWidget(right_widget, stretch=4)

        scroll_area.setWidget(container)
        root_layout.addWidget(scroll_area)

    def setup_table_headers(self):
        year_str = self.cb_year.currentText()
        short_yr = year_str[-2:]
        headers = [
            "MOIS",
            f"janv.-{short_yr}", f"févr.-{short_yr}", f"mars-{short_yr}", f"avr.-{short_yr}",
            f"mai-{short_yr}", f"juin-{short_yr}", f"juil.-{short_yr}", f"août-{short_yr}",
            f"sept.-{short_yr}", f"oct.-{short_yr}", f"nov.-{short_yr}", f"déc.-{short_yr}",
            f"TOTAL\n/{year_str}"
        ]
        self.tbl_bilan.setHorizontalHeaderLabels(headers)
        self.tbl_bilan.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for col in range(1, 14):
            self.tbl_bilan.horizontalHeader().setSectionResizeMode(col, QHeaderView.Stretch)

    def load_data(self):
        try:
            year = int(self.cb_year.currentText())
        except ValueError:
            year = date.today().year

        self.setup_table_headers()
        data = data_manager.dashboard.get_annual_bilan(year)
        self.populate_table(data)
        self.update_charts(data)

    def populate_table(self, data: dict):
        months = data.get("months", [])
        totals = data.get("totals", {})
        year = data.get("year", date.today().year)

        f_regular = QFont("Arial", 9)
        f_bold = QFont("Arial", 9, QFont.Bold)

        # Row definitions: (RowIndex, RowTitle, KeyOrType, BgColor, FgColor, IsTotalOrHighlight)
        rows_def = [
            # Section 1: Revenue & Prélèvements
            (0, "Caisse Clientèle Ville", "caisse_clientele", "#ffffff", "#000000", False, "money"),
            (1, "Conventions", "conventions", "#ffffff", "#000000", False, "money"),
            (2, "Sous-Traitants", "sous_traitants", "#ffffff", "#000000", False, "money"),
            (3, "Entrées Supplémentaires", "entrees_supp", "#ffffff", "#000000", False, "money"),
            (4, "Chiffre d'Affaire / Mois", "chiffre_affaire", "#a7f3d0", "#000000", True, "money"),
            (5, "Prélèvements Clientèle Ville", "prelevements_clientele", "#ffffff", "#000000", False, "int"),
            (6, "Prélèvements Conventions", "prelevements_conventions", "#ffffff", "#000000", False, "int"),
            (7, "Prélèvements Sous-Traitants", "prelevements_sous_traitants", "#ffffff", "#000000", False, "int"),
            (8, "Total Prélèvements", "total_prelevements", "#bae6fd", "#000000", True, "int"),

            # Section 2: Dépenses Categories
            (9, "RÉACTIFS & CONSOMMABLE", "reactifs_consommable", "#fee2e2", "#000000", False, "dep_money"),
            (10, "SOUS-TRAITANCES", "sous_traitances", "#fee2e2", "#000000", False, "dep_money"),
            (11, "IMPÔTS", "impots", "#fee2e2", "#000000", False, "dep_money"),
            (12, "INFORMATIQUE & BUREAUTIQUE", "informatique_bureautique", "#fee2e2", "#000000", False, "dep_money"),
            (13, "VÉHICULE DE SERVICE", "vehicule_service", "#fee2e2", "#000000", False, "dep_money"),
            (14, "LOCATION", "location", "#fee2e2", "#000000", False, "dep_money"),
            (15, "ÉNERGIE LABO", "energie_labo", "#fee2e2", "#000000", False, "dep_money"),
            (16, "DÉPENSES INTERNES", "depenses_internes", "#fee2e2", "#000000", False, "dep_money"),
            (17, "SALAIRES", "salaires", "#fee2e2", "#000000", False, "dep_money"),
            (18, "TRANSPORT SOUS-TRAITANTS", "transport_sous_traitants", "#fee2e2", "#000000", False, "dep_money"),
            (19, "AUTRES DÉPENSES", "autres_depenses", "#fee2e2", "#000000", False, "dep_money"),
            (20, "INVESTISSEMENT", "investissement", "#fee2e2", "#000000", False, "dep_money"),
            (21, "Total Dépenses", "total_depenses", "#fca5a5", "#000000", True, "money"),

            # Section 3: Bilan & Profitabilité
            (22, "Chiffre d'Affaire", "chiffre_affaire", "#fef08a", "#000000", True, "money"),
            (23, "Dépenses", "total_depenses", "#fef08a", "#000000", True, "money"),
            (24, "Profitabilité (CA+ST)-(FR+DEP+PAIE)", "profitabilite_base", "#fef08a", "#000000", True, "money"),
            (25, "% Profitabilité / Chiffre d'Affaire", "marge_pct", "#fef08a", "#000000", True, "pct"),
            (26, "Reste Profitabilité", "reste_profitabilite", "#bfdbfe", "#000000", True, "money"),
            (27, "% Reste Profitabilité / Chiffre d'Affaire", "reste_pct", "#bfdbfe", "#000000", True, "pct"),
        ]

        def fmt_val(val, vtype, ca_val=None):
            if vtype == "money" or vtype == "dep_money":
                num = float(val or 0.0)
                if num == 0.0:
                    return "-"
                return f"{num:,.2f} DA".replace(",", " ").replace(".", ",")
            elif vtype == "int":
                cnt = int(val or 0)
                return str(cnt) if cnt > 0 else "-"
            elif vtype == "pct":
                if ca_val is not None and ca_val == 0.0:
                    return "#DIV/0!"
                pct = float(val or 0.0)
                return f"{pct:.2f}%" if pct != 0.0 else "#DIV/0!"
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
                it_val.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if vtype != "int" and txt != "-" else Qt.AlignCenter)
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
            it_tot.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if vtype != "int" and tot_txt != "-" else Qt.AlignCenter)
            it_tot.setBackground(QColor(bg_color))
            it_tot.setForeground(QColor(fg_color))
            self.tbl_bilan.setItem(r_idx, 13, it_tot)

    def update_charts(self, data: dict):
        months = data.get("months", [])
        totals = data.get("totals", {})
        year = data.get("year", date.today().year)
        short_yr = str(year)[-2:]

        month_labels = [
            f"janv.-{short_yr}", f"févr.-{short_yr}", f"mars-{short_yr}", f"avr.-{short_yr}",
            f"mai-{short_yr}", f"juin-{short_yr}", f"juil.-{short_yr}", f"août-{short_yr}",
            f"sept.-{short_yr}", f"oct.-{short_yr}", f"nov.-{short_yr}", f"déc.-{short_yr}"
        ]

        # -------------------------------------------------------------
        # 1. Update Bilan Multi-Bar Chart (Bottom Left)
        # -------------------------------------------------------------
        self.chart_bilan.removeAllSeries()
        for ax in self.chart_bilan.axes():
            self.chart_bilan.removeAxis(ax)

        self.chart_bilan.setTitle(f"Bilan {year}")

        series_bilan = QBarSeries()
        set_ca = QBarSet("Chiffre d'Affaire")
        set_ca.setColor(QColor("#15803d"))  # Dark Green

        set_dep = QBarSet("Dépenses")
        set_dep.setColor(QColor("#b91c1c"))  # Dark Red

        set_prof = QBarSet("Profitabilité")
        set_prof.setColor(QColor("#d97706"))  # Amber / Yellow-Orange

        set_reste = QBarSet("Reste Profitabilité")
        set_reste.setColor(QColor("#0284c7"))  # Sky Blue

        for m in months:
            set_ca.append(m.get("chiffre_affaire", 0.0))
            set_dep.append(m.get("total_depenses", 0.0))
            set_prof.append(m.get("profitabilite_base", 0.0))
            set_reste.append(m.get("reste_profitabilite", 0.0))

        series_bilan.append(set_ca)
        series_bilan.append(set_dep)
        series_bilan.append(set_prof)
        series_bilan.append(set_reste)
        self.chart_bilan.addSeries(series_bilan)

        axis_x = QBarCategoryAxis()
        axis_x.append(month_labels)
        self.chart_bilan.addAxis(axis_x, Qt.AlignBottom)
        series_bilan.attachAxis(axis_x)

        axis_y = QValueAxis()
        max_val = max([set_ca.at(i) for i in range(12)] + [set_dep.at(i) for i in range(12)] + [100000.0])
        axis_y.setRange(0, max_val * 1.15)
        axis_y.setLabelFormat("%.0f DA")
        self.chart_bilan.addAxis(axis_y, Qt.AlignLeft)
        series_bilan.attachAxis(axis_y)

        # -------------------------------------------------------------
        # 2. Update Chiffre d'Affaire Pie Chart (Top Right)
        # -------------------------------------------------------------
        self.chart_ca.removeAllSeries()
        self.chart_ca.setTitle(f"Chiffre d'Affaire {year}")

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
                sl = series_ca_pie.append(f"{name}\n{pct:.1f}%", val)
                sl.setColor(QColor(color))
                sl.setLabelVisible(True)

        if not series_ca_pie.slices():
            sl = series_ca_pie.append("Aucune recette", 1)
            sl.setColor(QColor("#cbd5e1"))

        self.chart_ca.addSeries(series_ca_pie)

        # -------------------------------------------------------------
        # 3. Update Prélèvements Line Chart (Middle Right)
        # -------------------------------------------------------------
        self.chart_prel.removeAllSeries()
        for ax in self.chart_prel.axes():
            self.chart_prel.removeAxis(ax)

        self.chart_prel.setTitle(f"Prélèvements {year}")

        line_cv = QLineSeries()
        line_cv.setName("Prélèvements Clientèle Ville")
        line_cv.setColor(QColor("#0284c7"))
        line_cv.setPointsVisible(True)

        line_conv = QLineSeries()
        line_conv.setName("Prélèvements Conventions")
        line_conv.setColor(QColor("#f97316"))
        line_conv.setPointsVisible(True)

        line_st = QLineSeries()
        line_st.setName("Prélèvements Sous-Traitants")
        line_st.setColor(QColor("#16a34a"))
        line_st.setPointsVisible(True)

        max_prel = 10
        for i, m in enumerate(months):
            c_cv = m.get("prelevements_clientele", 0)
            c_conv = m.get("prelevements_conventions", 0)
            c_st = m.get("prelevements_sous_traitants", 0)
            line_cv.append(i, c_cv)
            line_conv.append(i, c_conv)
            line_st.append(i, c_st)
            max_prel = max(max_prel, c_cv, c_conv, c_st)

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
        axis_prel_y.setRange(0, max_prel + 5)
        axis_prel_y.setLabelFormat("%d")
        self.chart_prel.addAxis(axis_prel_y, Qt.AlignLeft)
        line_cv.attachAxis(axis_prel_y)
        line_conv.attachAxis(axis_prel_y)
        line_st.attachAxis(axis_prel_y)

        # -------------------------------------------------------------
        # 4. Update Dépenses Donut Chart (Bottom Right)
        # -------------------------------------------------------------
        self.chart_dep.removeAllSeries()
        self.chart_dep.setTitle(f"Dépenses {year}")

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
                sl = series_dep.append(f"{label}\n{pct:.1f}%", amt)
                sl.setColor(QColor(color))
                sl.setLabelVisible(True)

        if not series_dep.slices():
            sl = series_dep.append("Aucune dépense", 1)
            sl.setColor(QColor("#cbd5e1"))

        self.chart_dep.addSeries(series_dep)
