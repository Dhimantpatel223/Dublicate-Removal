import os
import csv
import json
from typing import List, Dict, Any

try:
    from send2trash import send2trash
except ImportError:
    # Fallback to permanent delete if send2trash is not installed
    # We will print a warning
    print("WARNING: send2trash module not found. Falling back to os.remove (PERMANENT DELETE)!")
    def send2trash(path):
        os.remove(path)

class FileActions:
    @staticmethod
    def safe_delete(filepaths: List[str]) -> Dict[str, str]:
        """
        Sends files to the Recycle Bin.
        Returns a dictionary of paths and their status/error message.
        """
        results = {}
        for path in filepaths:
            try:
                if os.path.exists(path):
                    send2trash(path)
                    results[path] = "Success"
                else:
                    results[path] = "File not found"
            except Exception as e:
                results[path] = f"Error: {e}"
        return results

    @staticmethod
    def permanent_delete(filepaths: List[str]) -> Dict[str, str]:
        """
        Permanently deletes files using os.remove.
        Returns a dictionary of paths and their status/error message.
        """
        results = {}
        for path in filepaths:
            try:
                if os.path.exists(path):
                    os.remove(path)
                    results[path] = "Success"
                else:
                    results[path] = "File not found"
            except Exception as e:
                results[path] = f"Error: {e}"
        return results

    @staticmethod
    def export_csv(filepath: str, duplicate_groups: Dict[str, List[Dict[str, Any]]]):
        """Exports duplicate groups to a CSV file."""
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Group Hash', 'File Path', 'File Name', 'Extension', 'Size (Bytes)', 'Created Date', 'Modified Date'])
                
                for hash_val, files in duplicate_groups.items():
                    for file in files:
                        writer.writerow([
                            hash_val,
                            file['path'],
                            file['name'],
                            file['extension'],
                            file['size'],
                            file['created'],
                            file['modified']
                        ])
            return True, "Export successful"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def export_json(filepath: str, duplicate_groups: Dict[str, List[Dict[str, Any]]]):
        """Exports duplicate groups to a JSON file."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(duplicate_groups, f, indent=4)
            return True, "Export successful"
        except Exception as e:
            return False, str(e)
