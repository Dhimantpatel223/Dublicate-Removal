from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLabel, QListWidget, QFileDialog, QProgressBar, QMessageBox)
from PySide6.QtCore import Qt, Signal
import os

from core.scanner import ScanWorker

class ScanView(QWidget):
    scan_finished = Signal(int) # Emits scan_id

    def __init__(self, db_manager, settings_manager):
        super().__init__()
        self.db_manager = db_manager
        self.settings_manager = settings_manager
        self.scan_worker = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        # Title
        title = QLabel("New Scan")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #ffffff;")
        layout.addWidget(title)
        
        # Path Selection List
        self.path_list = QListWidget()
        self.path_list.setStyleSheet("background-color: #1e1e1e; border: 1px solid #3d3d3d; border-radius: 5px;")
        layout.addWidget(QLabel("Selected Folders/Drives:"))
        layout.addWidget(self.path_list)
        
        # Path Selection Buttons
        btn_layout = QHBoxLayout()
        self.btn_add_folder = QPushButton("+ Add Folder")
        self.btn_remove = QPushButton("- Remove Selected")
        
        button_style = """
            QPushButton {
                background-color: #3d3d3d;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton:pressed { background-color: #2d2d2d; }
            QPushButton:disabled { background-color: #1e1e1e; color: #555555; }
        """
        
        self.btn_add_folder.setStyleSheet(button_style)
        self.btn_remove.setStyleSheet(button_style)
        
        btn_layout.addWidget(self.btn_add_folder)
        btn_layout.addWidget(self.btn_remove)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Progress UI
        self.status_label = QLabel("Ready")
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.file_label = QLabel("")
        self.file_label.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.file_label)
        
        # Scan Controls
        controls_layout = QHBoxLayout()
        self.btn_start = QPushButton("Start Scan")
        self.btn_pause = QPushButton("Pause")
        self.btn_cancel = QPushButton("Cancel")
        
        self.btn_start.setStyleSheet(button_style.replace("#3d3d3d", "#0078d4").replace("#4d4d4d", "#1084d8").replace("#2d2d2d", "#006cbd"))
        self.btn_pause.setStyleSheet(button_style)
        self.btn_cancel.setStyleSheet(button_style)
        
        self.btn_pause.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        
        controls_layout.addWidget(self.btn_start)
        controls_layout.addWidget(self.btn_pause)
        controls_layout.addWidget(self.btn_cancel)
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Connect signals
        self.btn_add_folder.clicked.connect(self._add_folder)
        self.btn_remove.clicked.connect(self._remove_folder)
        self.btn_start.clicked.connect(self._start_scan)
        self.btn_pause.clicked.connect(self._pause_scan)
        self.btn_cancel.clicked.connect(self._cancel_scan)

    def _add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Directory to Scan")
        if folder:
            # Check for duplicates
            items = [self.path_list.item(i).text() for i in range(self.path_list.count())]
            if folder not in items:
                self.path_list.addItem(folder)

    def _remove_folder(self):
        for item in self.path_list.selectedItems():
            self.path_list.takeItem(self.path_list.row(item))

    def _start_scan(self):
        paths = [self.path_list.item(i).text() for i in range(self.path_list.count())]
        if not paths:
            QMessageBox.warning(self, "No paths", "Please select at least one folder to scan.")
            return
            
        self.btn_start.setEnabled(False)
        self.btn_add_folder.setEnabled(False)
        self.btn_remove.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_cancel.setEnabled(True)
        
        self.progress_bar.setValue(0)
        
        self.scan_worker = ScanWorker(paths, self.settings_manager.settings)
        self.scan_worker.status_updated.connect(self._update_status)
        self.scan_worker.progress_updated.connect(self._update_progress)
        self.scan_worker.scan_completed.connect(self._scan_completed)
        self.scan_worker.scan_error.connect(self._scan_error)
        
        self.scan_worker.start()

    def _pause_scan(self):
        if self.scan_worker:
            if self.scan_worker.is_paused:
                self.scan_worker.resume()
                self.btn_pause.setText("Pause")
                self.status_label.setText("Resumed...")
            else:
                self.scan_worker.pause()
                self.btn_pause.setText("Resume")
                self.status_label.setText("Paused...")

    def _cancel_scan(self):
        if self.scan_worker:
            self.scan_worker.cancel()
            self._reset_ui()
            self.status_label.setText("Scan cancelled.")

    def _update_status(self, text):
        self.status_label.setText(text)

    def _update_progress(self, current, total, current_file):
        if total > 0:
            percentage = int((current / total) * 100)
            self.progress_bar.setValue(percentage)
        self.file_label.setText(current_file)

    def _scan_completed(self, stats, duplicate_groups):
        scan_id = self.db_manager.save_scan_results(stats, duplicate_groups)
        self._reset_ui()
        self.status_label.setText("Scan complete!")
        self.progress_bar.setValue(100)
        self.scan_finished.emit(scan_id)

    def _scan_error(self, error_msg):
        QMessageBox.critical(self, "Scan Error", f"An error occurred during scanning:\n{error_msg}")
        self._reset_ui()

    def _reset_ui(self):
        self.btn_start.setEnabled(True)
        self.btn_add_folder.setEnabled(True)
        self.btn_remove.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_pause.setText("Pause")
        self.btn_cancel.setEnabled(False)
        self.file_label.setText("")
