import os
import time
from collections import defaultdict
from typing import List, Dict, Any

try:
    from PySide6.QtCore import QThread, Signal
except ImportError:
    # Fallback for testing without PySide6
    class Signal:
        def __init__(self, *args): pass
        def emit(self, *args): pass
    class QThread:
        def __init__(self): pass
        def start(self): pass
        def quit(self): pass
        def wait(self): pass

from core.hashers import get_file_hash

class ScanWorker(QThread):
    # Signals for UI updates
    progress_updated = Signal(int, int, str) # current, total, current_file
    status_updated = Signal(str)
    scan_completed = Signal(dict, dict) # stats, duplicate_groups
    scan_error = Signal(str)

    def __init__(self, paths: List[str], settings: dict):
        super().__init__()
        self.paths = paths
        self.settings = settings
        self.is_paused = False
        self.is_cancelled = False
        
    def pause(self):
        self.is_paused = True
        
    def resume(self):
        self.is_paused = False
        
    def cancel(self):
        self.is_cancelled = True

    def run(self):
        try:
            self._do_scan()
        except Exception as e:
            self.scan_error.emit(str(e))

    def _do_scan(self):
        start_time = time.time()
        self.status_updated.emit("Stage 1: Indexing files and grouping by size...")
        
        # Stage 1: Group by size
        size_groups = defaultdict(list)
        total_files = 0
        total_folders = 0
        total_size = 0
        
        min_size = self.settings.get('min_size', 0)
        max_size = self.settings.get('max_size', float('inf'))
        ignore_exts = [ext.lower() for ext in self.settings.get('ignore_exts', [])]
        
        for path in self.paths:
            for root, dirs, files in os.walk(path):
                if self.is_cancelled:
                    return
                while self.is_paused:
                    time.sleep(0.1)
                    if self.is_cancelled: return
                    
                total_folders += 1
                for file in files:
                    try:
                        filepath = os.path.join(root, file)
                        ext = os.path.splitext(file)[1].lower()
                        
                        if ext in ignore_exts:
                            continue
                            
                        # Ensure it's a file and not a symlink to a dir, etc.
                        if not os.path.isfile(filepath):
                            continue
                            
                        size = os.path.getsize(filepath)
                        if min_size <= size <= max_size:
                            size_groups[size].append({
                                'path': filepath,
                                'name': file,
                                'extension': ext,
                                'size': size,
                                'created': os.path.getctime(filepath),
                                'modified': os.path.getmtime(filepath)
                            })
                            total_files += 1
                            total_size += size
                            
                            # Update UI occasionally during indexing
                            if total_files % 1000 == 0:
                                self.status_updated.emit(f"Indexed {total_files} files...")
                    except Exception as e:
                        # Skip files we can't access
                        continue

        # Filter out unique sizes (cannot be duplicates)
        candidate_groups = {size: files for size, files in size_groups.items() if len(files) > 1}
        
        candidate_file_count = sum(len(files) for files in candidate_groups.values())
        
        # Stage 2: Hashing
        self.status_updated.emit(f"Stage 2: Hashing {candidate_file_count} candidate files...")
        
        hash_groups = defaultdict(list)
        processed_count = 0
        
        for size, files in candidate_groups.items():
            for file_info in files:
                if self.is_cancelled:
                    return
                while self.is_paused:
                    time.sleep(0.1)
                    if self.is_cancelled: return
                
                filepath = file_info['path']
                self.progress_updated.emit(processed_count, candidate_file_count, filepath)
                
                file_hash = get_file_hash(filepath)
                if file_hash: # If not empty (error)
                    hash_groups[file_hash].append(file_info)
                    
                processed_count += 1
                
        # Final filtering for true duplicates
        duplicate_groups = {h: files for h, files in hash_groups.items() if len(files) > 1}
        
        duplicate_file_count = sum(len(files) for files in duplicate_groups.values())
        wasted_size = sum((len(files) - 1) * files[0]['size'] for files in duplicate_groups.values())
        
        duration = time.time() - start_time
        
        stats = {
            'paths': self.paths,
            'total_files': total_files,
            'total_folders': total_folders,
            'total_size': total_size,
            'duplicate_files': duplicate_file_count,
            'duplicate_groups': len(duplicate_groups),
            'wasted_size': wasted_size,
            'duration': duration
        }
        
        self.progress_updated.emit(candidate_file_count, candidate_file_count, "Scan Complete")
        self.scan_completed.emit(stats, duplicate_groups)
