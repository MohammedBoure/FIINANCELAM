import os
import json
import logging
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QGroupBox, QFormLayout, QSpinBox, QMessageBox,
    QSizePolicy, QScrollArea, QTabWidget
)
from PySide6.QtCore import Qt
from database import data_manager
from ui.settings.pdf_config_tab import PdfConfigWidget
from ui.settings.app_db_config_tab import AppDbConfigWidget
from ui.table_helper import get_svg_icon

PATH_COG = "M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z"
PATH_DATABASE = "M12 2C6.48 2 2 4.02 2 6.5v11c0 2.48 4.48 4.5 10 4.5s10-2.02 10-4.5v-11C22 4.02 17.52 2 12 2zm0 18c-4.42 0-8-1.57-8-3.5v-1.58c1.92 1.06 4.8 1.58 8 1.58s6.08-.52 8-1.58v1.58c0 1.93-3.58 3.5-8 3.5zm0-4.5c-4.42 0-8-1.57-8-3.5v-1.58c1.92 1.06 4.8 1.58 8 1.58s6.08-.52 8-1.58v1.58c0 1.93-3.58 3.5-8 3.5zm0-4.5c-4.42 0-8-1.57-8-3.5V5.92c1.92 1.06 4.8 1.58 8 1.58s6.08-.52 8-1.58v1.58c0 1.93-3.58 3.5-8 3.5zm0-4.5c-4.42 0-8-1.57-8-3.5S7.58 3 12 3s8 1.57 8 3.5-3.58 3.5-8 3.5z"

class SettingsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 15)
        layout.setSpacing(10)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabBar::tab { height: 35px; width: 180px; }")

        self.tab_pdf = PdfConfigWidget(self)
        self.tab_app = AppDbConfigWidget(self)

        self.tabs.addTab(self.tab_pdf, "Paramètres PDF")
        self.tabs.setTabIcon(0, get_svg_icon(PATH_COG, "#007572", 14))

        self.tabs.addTab(self.tab_app, "Base de Données App")
        self.tabs.setTabIcon(1, get_svg_icon(PATH_DATABASE, "#007572", 14))

        layout.addWidget(self.tabs)

