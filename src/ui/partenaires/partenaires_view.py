from PySide6.QtWidgets import QWidget, QVBoxLayout
from .tabs.sous_traitants_tab import SousTraitantsTab

class PartenairesView(QWidget):
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.on_filter_changed()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 15)
        layout.setSpacing(0)
        
        self.tab_sous_traitants = SousTraitantsTab(self)
        layout.addWidget(self.tab_sous_traitants)

    @property
    def cb_month(self):
        return getattr(self.tab_sous_traitants, 'cb_month', None)

    @property
    def cb_year(self):
        return getattr(self.tab_sous_traitants, 'cb_year', None)

    def on_filter_changed(self):
        if hasattr(self, 'tab_sous_traitants') and hasattr(self.tab_sous_traitants, 'on_filter_changed'):
            self.tab_sous_traitants.on_filter_changed()

    def load_data(self):
        self.on_filter_changed()

