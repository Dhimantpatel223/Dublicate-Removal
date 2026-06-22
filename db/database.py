import sqlite3
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

class DatabaseManager:
    def __init__(self, db_path: str = "scans.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initializes the SQLite database with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Table to store scan sessions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_date TEXT,
                paths TEXT,
                total_files INTEGER,
                total_folders INTEGER,
                total_size INTEGER,
                duplicate_files INTEGER,
                duplicate_groups INTEGER,
                wasted_size INTEGER,
                duration REAL
            )
        ''')
        
        # Table to store duplicate groups
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id INTEGER,
                hash_value TEXT,
                file_size INTEGER,
                FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE
            )
        ''')
        
        # Table to store individual files in a group
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER,
                file_path TEXT,
                file_name TEXT,
                extension TEXT,
                created_date TEXT,
                modified_date TEXT,
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
            )
        ''')
        
        conn.commit()
        conn.close()

    def save_scan_results(self, scan_stats: Dict[str, Any], duplicate_groups: Dict[str, List[Dict[str, Any]]]) -> int:
        """Saves scan results and returns the scan ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert scan session
        cursor.execute('''
            INSERT INTO scans (scan_date, paths, total_files, total_folders, total_size, duplicate_files, duplicate_groups, wasted_size, duration)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            json.dumps(scan_stats.get('paths', [])),
            scan_stats.get('total_files', 0),
            scan_stats.get('total_folders', 0),
            scan_stats.get('total_size', 0),
            scan_stats.get('duplicate_files', 0),
            scan_stats.get('duplicate_groups', 0),
            scan_stats.get('wasted_size', 0),
            scan_stats.get('duration', 0.0)
        ))
        scan_id = cursor.lastrowid
        
        # Insert groups and files
        for hash_val, files in duplicate_groups.items():
            if len(files) < 2:
                continue
                
            file_size = files[0].get('size', 0)
            cursor.execute('''
                INSERT INTO groups (scan_id, hash_value, file_size)
                VALUES (?, ?, ?)
            ''', (scan_id, hash_val, file_size))
            group_id = cursor.lastrowid
            
            for file_info in files:
                cursor.execute('''
                    INSERT INTO files (group_id, file_path, file_name, extension, created_date, modified_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    group_id,
                    file_info['path'],
                    file_info['name'],
                    file_info['extension'],
                    file_info['created'],
                    file_info['modified']
                ))
                
        conn.commit()
        conn.close()
        return scan_id

    def get_recent_scans(self) -> List[Dict[str, Any]]:
        """Returns a list of recent scans."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scans ORDER BY id DESC LIMIT 10')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_scan_details(self, scan_id: int) -> Dict[str, List[Dict[str, Any]]]:
        """Reconstructs duplicate groups for a specific scan ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT g.hash_value, g.file_size, f.* 
            FROM groups g 
            JOIN files f ON g.id = f.group_id 
            WHERE g.scan_id = ?
        ''', (scan_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        groups = {}
        for row in rows:
            hash_val = row['hash_value']
            if hash_val not in groups:
                groups[hash_val] = []
            
            groups[hash_val].append({
                'id': row['id'],
                'path': row['file_path'],
                'name': row['file_name'],
                'extension': row['extension'],
                'size': row['file_size'],
                'created': row['created_date'],
                'modified': row['modified_date']
            })
            
        return groups
