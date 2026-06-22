from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout)
from PySide6.QtCore import Qt

class StatsCard(QFrame):
    def __init__(self, title, value, color="#0078d4"):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{
                background-color: #2b2b2b;
                border-radius: 8px;
                border-top: 4px solid {color};
            }}
        """)
        layout = QVBoxLayout(self)
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #aaaaaa; font-size: 14px;")
        title_label.setAlignment(Qt.AlignCenter)
        
        self.value_label = QLabel(str(value))
        self.value_label.setStyleSheet("color: white; font-size: 24px; font-weight: bold;")
        self.value_label.setAlignment(Qt.AlignCenter)
        
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value):
        self.value_label.setText(str(value))

class StatsView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        title = QLabel("Dashboard & Statistics")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title)
        
        # Grid layout for cards
        grid = QGridLayout()
        grid.setSpacing(15)
        
        self.card_total_scans = StatsCard("Total Scans", "0", "#0078d4")
        self.card_total_files = StatsCard("Files Scanned", "0", "#107c10")
        self.card_duplicates = StatsCard("Duplicates Found", "0", "#d13438")
        self.card_wasted_space = StatsCard("Wasted Space", "0 Bytes", "#ffb900")
        
        grid.addWidget(self.card_total_scans, 0, 0)
        grid.addWidget(self.card_total_files, 0, 1)
        grid.addWidget(self.card_duplicates, 1, 0)
        grid.addWidget(self.card_wasted_space, 1, 1)
        
        layout.addLayout(grid)
        layout.addStretch()

    def refresh_stats(self):
        scans = self.db_manager.get_recent_scans()
        
        total_scans = len(scans)
        total_files = sum(s['total_files'] for s in scans)
        total_duplicates = sum(s['duplicate_files'] for s in scans)
        total_wasted = sum(s['wasted_size'] for s in scans)
        
        # Format wasted space
        def format_size(size_bytes):
            if size_bytes == 0: return "0 B"
            sizes = ["B", "KB", "MB", "GB", "TB"]
            i = 0
            while size_bytes >= 1024 and i < len(sizes) - 1:
                size_bytes /= 1024.0
                i += 1
            return f"{size_bytes:.2f} {sizes[i]}"
            
        self.card_total_scans.set_value(total_scans)
        self.card_total_files.set_value(f"{total_files:,}")
        self.card_duplicates.set_value(f"{total_duplicates:,}")
        self.card_wasted_space.set_value(format_size(total_wasted))
