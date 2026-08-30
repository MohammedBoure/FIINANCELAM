from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from database import data_manager

class OverviewTab(QWidget):
    """General Overview Tab showing high-level KPI cards and monthly trends."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 15)
        layout.setSpacing(15)
        
        # Top Bar
        top_bar_layout = QHBoxLayout()
        lbl_intro = QLabel("Tableau de bord financier & Indicateurs de performance")
        lbl_intro.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 500;")
        top_bar_layout.addWidget(lbl_intro)
        top_bar_layout.addStretch()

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
        top_bar_layout.addWidget(self.btn_refresh)
        layout.addLayout(top_bar_layout)

        # Summary Cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)
        
        self.card_ca = self.create_card("Chiffre d'Affaire (Ce Mois)", "0.00 DZD", "#007572", "#f0fdfa")
        self.card_profit = self.create_card("Profitabilité (Ce Mois)", "0.00 DZD", "#16a34a", "#f0fdf4")
        self.card_depenses = self.create_card("Total Dépenses", "0.00 DZD", "#334155", "#f8fafc")
        self.card_coffre = self.create_card("Coffre Stratégique (Global)", "0.00 DZD", "#007572", "#f0fdfa")
        
        cards_layout.addWidget(self.card_ca)
        cards_layout.addWidget(self.card_profit)
        cards_layout.addWidget(self.card_depenses)
        cards_layout.addWidget(self.card_coffre)
        
        layout.addLayout(cards_layout)
        
        # Table Profitabilité
        group_table = QGroupBox("HISTORIQUE DE LA PROFITABILITÉ MENSUELLE")
        group_table.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                color: #007572;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 14px;
                background-color: #ffffff;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #007572; }
        """)
        table_layout = QVBoxLayout(group_table)
        table_layout.setContentsMargins(12, 12, 12, 12)
        
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Année", "Mois", "CA Total", "Dépenses Achats", "Total Paie", "Profitabilité Nette"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #e2e8f0;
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
        
        table_layout.addWidget(self.table)
        layout.addWidget(group_table)
        
    def create_card(self, title, value, text_color="#1e293b", bg_color="#ffffff"):
        card = QGroupBox()
        card.setStyleSheet(f"""
            QGroupBox {{
                background-color: {bg_color};
                border-radius: 8px;
                border: 1px solid #e2e8f0;
                padding: 10px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(4)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #64748b; font-size: 12px; font-weight: 500;")
        lbl_title.setAlignment(Qt.AlignCenter)
        
        lbl_value = QLabel(value)
        lbl_value.setStyleSheet(f"color: {text_color}; font-size: 18px; font-weight: bold;")
        lbl_value.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        
        card.value_label = lbl_value
        return card
        
    def load_data(self):
        data = data_manager.dashboard.get_monthly_profitability()
        
        self.table.setRowCount(len(data))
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
            
            it_ca = QTableWidgetItem(f"{ca:,.2f} DA")
            it_ca.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            
            it_dep = QTableWidgetItem(f"{dep:,.2f} DA")
            it_dep.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            it_paie = QTableWidgetItem(f"{paie:,.2f} DA")
            it_paie.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

            it_prof = QTableWidgetItem(f"{prof:,.2f} DA")
            it_prof.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            font_prof = it_prof.font()
            font_prof.setBold(True)
            it_prof.setFont(font_prof)
            it_prof.setForeground(Qt.darkGreen if prof >= 0 else Qt.red)

            self.table.setItem(row_idx, 0, it_annee)
            self.table.setItem(row_idx, 1, it_mois)
            self.table.setItem(row_idx, 2, it_ca)
            self.table.setItem(row_idx, 3, it_dep)
            self.table.setItem(row_idx, 4, it_paie)
            self.table.setItem(row_idx, 5, it_prof)
            
        if data:
            latest = data[0]
            ca_val = float(latest.get('chiffre_affaire_total') or 0.0)
            prof_val = float(latest.get('profitabilite_nette') or 0.0)
            dep_val = float(latest.get('total_depenses') or 0.0) + float(latest.get('total_paie') or 0.0)
            
            self.card_ca.value_label.setText(f"{ca_val:,.2f} DZD")
            self.card_profit.value_label.setText(f"{prof_val:,.2f} DZD")
            self.card_depenses.value_label.setText(f"{dep_val:,.2f} DZD")
            
        # Update Coffre Stratégique via financial statistics manager
        strat_balance = data_manager.statistics.get_strategic_coffre_balance()
        self.card_coffre.value_label.setText(f"{strat_balance:,.2f} DZD")
