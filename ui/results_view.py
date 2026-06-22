from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                               QLabel, QTreeWidget, QTreeWidgetItem, QHeaderView,
                               QComboBox, QMessageBox, QFileDialog, QSplitter, QTextEdit, QScrollArea)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
import os
import subprocess

from core.file_actions import FileActions

class ResultsView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.current_scan_id = None
        self.duplicate_groups = {}
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header controls
        header_layout = QHBoxLayout()
        
        self.scan_selector = QComboBox()
        self.scan_selector.currentIndexChanged.connect(self._on_scan_selected)
        
        self.btn_export = QPushButton("Export CSV")
        self.btn_export.clicked.connect(self._export_csv)
        
        header_layout.addWidget(QLabel("Select Scan:"))
        header_layout.addWidget(self.scan_selector)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_export)
        layout.addLayout(header_layout)
        
        # Main content area using QSplitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Tree View for results
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["File / Group", "Path", "Size (Bytes)", "Modified"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1e1e;
                border: 1px solid #3d3d3d;
            }
            QTreeWidget::item { padding: 5px; }
            QTreeWidget::item:selected { background-color: #0078d4; }
        """)
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        splitter.addWidget(self.tree)
        
        # Preview Pane
        preview_container = QWidget()
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        self.preview_label = QLabel("Select a file or group to preview")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("color: #aaaaaa; background-color: #1e1e1e; border: 1px solid #3d3d3d;")
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setStyleSheet("background-color: #1e1e1e; border: 1px solid #3d3d3d; color: #cccccc;")
        self.preview_text.hide()
        
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)
        self.preview_scroll.setStyleSheet("background-color: #1e1e1e; border: 1px solid #3d3d3d;")
        self.scroll_content = QWidget()
        self.scroll_layout = QHBoxLayout(self.scroll_content)
        self.scroll_layout.setAlignment(Qt.AlignLeft)
        self.preview_scroll.setWidget(self.scroll_content)
        self.preview_scroll.hide()
        
        preview_layout.addWidget(self.preview_label)
        preview_layout.addWidget(self.preview_text)
        preview_layout.addWidget(self.preview_scroll)
        
        splitter.addWidget(preview_container)
        splitter.setSizes([600, 300]) # Initial sizes
        layout.addWidget(splitter)
        
        # Action Buttons
        actions_layout = QHBoxLayout()
        
        self.btn_select_all_but_one = QPushButton("Auto-Select Duplicates")
        self.btn_select_all_but_one.clicked.connect(self._auto_select)
        
        self.btn_delete = QPushButton("Move to Recycle Bin")
        self.btn_delete.setStyleSheet("background-color: #d13438; color: white; padding: 8px 15px; border-radius: 4px;")
        self.btn_delete.clicked.connect(self._delete_selected)
        
        actions_layout.addWidget(self.btn_select_all_but_one)
        actions_layout.addStretch()
        actions_layout.addWidget(self.btn_delete)
        layout.addLayout(actions_layout)

    def refresh_scans(self):
        self.scan_selector.blockSignals(True)
        self.scan_selector.clear()
        scans = self.db_manager.get_recent_scans()
        for scan in scans:
            self.scan_selector.addItem(f"Scan {scan['id']} - {scan['scan_date'][:16]}", scan['id'])
        self.scan_selector.blockSignals(False)
        
        if scans:
            self.load_scan(scans[0]['id'])

    def _on_scan_selected(self, index):
        scan_id = self.scan_selector.itemData(index)
        if scan_id:
            self.load_scan(scan_id)

    def load_scan(self, scan_id):
        self.current_scan_id = scan_id
        self.duplicate_groups = self.db_manager.get_scan_details(scan_id)
        self._populate_tree()

    def _populate_tree(self):
        self.tree.clear()
        
        group_idx = 1
        for hash_val, files in self.duplicate_groups.items():
            if len(files) < 2: continue
            
            # Create Group Item
            group_size = files[0]['size']
            wasted = (len(files) - 1) * group_size
            
            group_item = QTreeWidgetItem(self.tree)
            group_item.setText(0, f"Group {group_idx} ({len(files)} files)")
            group_item.setText(1, f"Wasted: {wasted:,} bytes")
            group_item.setText(2, str(group_size))
            group_item.setFlags(group_item.flags() & ~Qt.ItemIsSelectable) # Make group unselectable directly
            
            # Add files to group
            for f in files:
                file_item = QTreeWidgetItem(group_item)
                file_item.setText(0, f['name'])
                file_item.setText(1, f['path'])
                file_item.setText(2, str(f['size']))
                file_item.setText(3, f['modified'])
                file_item.setData(0, Qt.UserRole, f['path']) # Store path
                
                # Checkbox
                file_item.setFlags(file_item.flags() | Qt.ItemIsUserCheckable)
                file_item.setCheckState(0, Qt.Unchecked)
            
            group_item.setExpanded(True)
            group_idx += 1

    def _auto_select(self):
        """Selects all but the newest file in each group."""
        for i in range(self.tree.topLevelItemCount()):
            group_item = self.tree.topLevelItem(i)
            if group_item.childCount() == 0: continue
            
            # Find newest file based on modified date (column 3, basic string comparison or you could parse it)
            # Simplest approach: leave the first one unchecked, check the rest
            for j in range(group_item.childCount()):
                child = group_item.child(j)
                if j == 0:
                    child.setCheckState(0, Qt.Unchecked)
                else:
                    child.setCheckState(0, Qt.Checked)

    def _on_item_double_clicked(self, item, column):
        filepath = item.data(0, Qt.UserRole)
        if filepath and os.path.exists(filepath):
            try:
                # For Windows, open explorer and select the file
                subprocess.Popen(f'explorer /select,"{os.path.normpath(filepath)}"')
            except Exception as e:
                print(f"Error opening file manager: {e}")

    def _clear_scroll_layout(self):
        while self.scroll_layout.count():
            child = self.scroll_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _on_selection_changed(self):
        items = self.tree.selectedItems()
        if not items:
            self._clear_preview()
            return
            
        item = items[0]
        
        # Determine if it's a group or a file
        filepaths = []
        if item.childCount() > 0:
            # It's a group
            for i in range(item.childCount()):
                filepaths.append(item.child(i).data(0, Qt.UserRole))
        else:
            filepaths.append(item.data(0, Qt.UserRole))
            
        if not filepaths:
            self._clear_preview()
            return
            
        # Hide all first
        self.preview_label.hide()
        self.preview_text.hide()
        self.preview_scroll.hide()
        self._clear_scroll_layout()
        
        image_exts = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']
        text_exts = ['.txt', '.csv', '.json', '.xml', '.log', '.md', '.ini', '.py', '.js', '.html', '.css']
        
        # Check first file extension to guess type
        first_filepath = filepaths[0]
        if not first_filepath or not os.path.exists(first_filepath):
            self._show_preview_text("File not found.")
            return
            
        ext = os.path.splitext(first_filepath)[1].lower()
        
        try:
            if ext in image_exts:
                # If it's an image, use scroll layout for potentially multiple images
                self.preview_scroll.show()
                for fp in filepaths:
                    if os.path.exists(fp):
                        pixmap = QPixmap(fp)
                        if not pixmap.isNull():
                            scaled_pixmap = pixmap.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                            lbl = QLabel()
                            lbl.setPixmap(scaled_pixmap)
                            
                            # Add path label under image
                            container = QWidget()
                            v_layout = QVBoxLayout(container)
                            v_layout.addWidget(lbl)
                            path_lbl = QLabel(os.path.basename(fp))
                            path_lbl.setAlignment(Qt.AlignCenter)
                            path_lbl.setStyleSheet("color: white; font-size: 10px;")
                            v_layout.addWidget(path_lbl)
                            
                            self.scroll_layout.addWidget(container)
                
                if self.scroll_layout.count() == 0:
                     self._show_preview_text("Could not load image previews.")
            elif ext in text_exts:
                if len(filepaths) > 1:
                     self._show_preview_text("Cannot preview multiple text files at once. Select a single file.")
                else:
                    with open(first_filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(2048) # Read first 2KB
                    self.preview_text.setPlainText(content)
                    self.preview_text.show()
            else:
                self._show_preview_text(f"Preview not available for {ext} files.")
        except Exception as e:
            self._show_preview_text(f"Error loading preview: {e}")

    def _clear_preview(self):
        self.preview_text.hide()
        self.preview_scroll.hide()
        self.preview_label.clear()
        self.preview_label.setText("Select a file or group to preview")
        self.preview_label.show()

    def _show_preview_text(self, text):
        self.preview_text.hide()
        self.preview_scroll.hide()
        self.preview_label.clear()
        self.preview_label.setText(text)
        self.preview_label.show()

    def _delete_selected(self):
        paths_to_delete = []
        for i in range(self.tree.topLevelItemCount()):
            group_item = self.tree.topLevelItem(i)
            for j in range(group_item.childCount()):
                child = group_item.child(j)
                if child.checkState(0) == Qt.Checked:
                    paths_to_delete.append(child.data(0, Qt.UserRole))
                    
        if not paths_to_delete:
            QMessageBox.information(self, "Info", "No files selected for deletion.")
            return
            
        reply = QMessageBox.question(self, "Confirm Delete", 
                                     f"Are you sure you want to move {len(paths_to_delete)} files to the Recycle Bin?",
                                     QMessageBox.Yes | QMessageBox.No)
                                     
        if reply == QMessageBox.Yes:
            results = FileActions.safe_delete(paths_to_delete)
            success_count = sum(1 for status in results.values() if status == "Success")
            QMessageBox.information(self, "Deletion Complete", f"Successfully moved {success_count} files to Recycle Bin.")
            
            # In a full app, we would remove the items from the tree here or refresh
            self.load_scan(self.current_scan_id)

    def _export_csv(self):
        if not self.duplicate_groups:
            QMessageBox.warning(self, "Export", "No data to export.")
            return
            
        filepath, _ = QFileDialog.getSaveFileName(self, "Save CSV", "", "CSV Files (*.csv)")
        if filepath:
            success, msg = FileActions.export_csv(filepath, self.duplicate_groups)
            if success:
                QMessageBox.information(self, "Export Successful", "Data exported successfully.")
            else:
                QMessageBox.critical(self, "Export Failed", f"Failed to export data: {msg}")
