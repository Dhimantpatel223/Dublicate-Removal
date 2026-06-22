from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QStackedWidget, QListWidget, QListWidgetItem, QLabel)
from PySide6.QtCore import Qt

from ui.scan_view import ScanView
from ui.results_view import ResultsView
from ui.stats_view import StatsView
from db.database import DatabaseManager
from core.settings import SettingsManager

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Duplicate File Finder")
        self.resize(1000, 700)
        
        self.db_manager = DatabaseManager()
        self.settings_manager = SettingsManager()
        
        self._setup_ui()

    def _setup_ui(self):
        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(200)
        self.sidebar.setStyleSheet("""
            QListWidget {
                background-color: #2b2b2b;
                border: none;
                border-right: 1px solid #3d3d3d;
            }
            QListWidget::item {
                padding: 15px;
                color: #e0e0e0;
                font-size: 14px;
            }
            QListWidget::item:selected {
                background-color: #3d3d3d;
                border-left: 4px solid #4a90e2;
                color: white;
            }
        """)
        
        items = ["New Scan", "Results", "Statistics", "Settings"]
        for item in items:
            self.sidebar.addItem(QListWidgetItem(item))
            
        self.sidebar.currentRowChanged.connect(self._change_view)
        
        # Stacked Widget for Views
        self.stacked_widget = QStackedWidget()
        
        # Initialize Views
        self.scan_view = ScanView(self.db_manager, self.settings_manager)
        self.results_view = ResultsView(self.db_manager)
        self.stats_view = StatsView(self.db_manager)
        
        # Settings view (placeholder for now)
        self.settings_view = QWidget()
        settings_layout = QVBoxLayout(self.settings_view)
        settings_layout.addWidget(QLabel("Settings (Coming Soon)", alignment=Qt.AlignCenter))
        
        # Add views to stack
        self.stacked_widget.addWidget(self.scan_view)
        self.stacked_widget.addWidget(self.results_view)
        self.stacked_widget.addWidget(self.stats_view)
        self.stacked_widget.addWidget(self.settings_view)
        
        # Connect signals
        self.scan_view.scan_finished.connect(self._on_scan_finished)
        
        # Assemble
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stacked_widget)
        
        # Select first item
        self.sidebar.setCurrentRow(0)

    def _change_view(self, index):
        self.stacked_widget.setCurrentIndex(index)
        # If switching to results or stats, refresh them
        if index == 1:
            self.results_view.refresh_scans()
        elif index == 2:
            self.stats_view.refresh_stats()

    def _on_scan_finished(self, scan_id):
        # Automatically switch to results view
        self.results_view.load_scan(scan_id)
        self.sidebar.setCurrentRow(1) # Switch to Results tab
