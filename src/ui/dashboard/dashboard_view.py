from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget
from .tabs.overview_tab import OverviewTab
from .tabs.resume_coffre_tab import ResumeCoffreProfitabiliteTab


class DashboardView(QWidget):
    """Main Dashboard View featuring multiple tabs for overview and deep coffre/profitability analysis."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 10, 15, 15)
        main_layout.setSpacing(10)

        # Tab Widget
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #e2e8f0;
                background-color: #ffffff;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #f1f5f9;
                color: #475569;
                padding: 8px 20px;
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

        # Tab 1: VUE D'ENSEMBLE
        self.tab_overview = OverviewTab(self)
        self.tabs.addTab(self.tab_overview, "📊 VUE D'ENSEMBLE")

        # Tab 2: RÉSUMÉ COFFRE & PROFITABILITÉ
        self.tab_resume_coffre = ResumeCoffreProfitabiliteTab(self)
        self.tabs.addTab(self.tab_resume_coffre, "💰 RÉSUMÉ COFFRE & PROFITABILITÉ")

        main_layout.addWidget(self.tabs)

    def load_data(self):
        """Reload data on all dashboard sub-tabs."""
        if hasattr(self, 'tab_overview') and hasattr(self.tab_overview, 'load_data'):
            self.tab_overview.load_data()
        if hasattr(self, 'tab_resume_coffre') and hasattr(self.tab_resume_coffre, 'load_data'):
            self.tab_resume_coffre.load_data()

    def set_permissions(self, allowed_tabs):
        if allowed_tabs is None:
            return
        for i in range(self.tabs.count() - 1, -1, -1):
            tab_text = self.tabs.tabText(i)
            if tab_text not in allowed_tabs:
                self.tabs.removeTab(i)

