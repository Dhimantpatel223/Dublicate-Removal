import json
import os

class SettingsManager:
    def __init__(self, settings_file: str = "settings.json"):
        self.settings_file = settings_file
        self.default_settings = {
            "dark_mode": True,
            "ignore_exts": [".sys", ".dll", ".tmp", ".cache"],
            "min_size": 0,          # bytes
            "max_size": 1024**4,    # 1 TB max by default
            "auto_save": True,
            "chunk_size": 8192
        }
        self.settings = self.load_settings()

    def load_settings(self) -> dict:
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f:
                    loaded_settings = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    merged = self.default_settings.copy()
                    merged.update(loaded_settings)
                    return merged
            except Exception as e:
                print(f"Error loading settings: {e}")
                return self.default_settings.copy()
        return self.default_settings.copy()

    def save_settings(self):
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value):
        self.settings[key] = value
        self.save_settings()
