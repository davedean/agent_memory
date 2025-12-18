"""
Configuration management for memory CLI.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any

DEFAULT_CONFIG = {
    "database": {
        "path": "~/.memory/memory.db",
        "backup_enabled": True,
        "backup_interval_hours": 24,
    },
    "cli": {
        "output_format": "rich",
        "page_size": 20,
        "max_results": 100,
    },
    "features": {
        "auto_classify": True,
        "consolidate_duplicates": False,
        "memory_decay": False,
    }
}

class Config:
    def __init__(self, config_path: str | None = None):
        self.config_path = Path(config_path) if config_path else Path.home() / ".memory" / "config.yaml"
        self.config = DEFAULT_CONFIG.copy()
        self.load()
    
    def load(self):
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    user_config = yaml.safe_load(f)
                    self._merge_config(self.config, user_config)
            except Exception as e:
                print(f"Warning: Could not load config from {self.config_path}: {e}")
    
    def save(self):
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
    
    def get(self, key_path: str, default=None):
        """Get configuration value by dot-separated path."""
        keys = key_path.split('.')
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value
    
    def set(self, key_path: str, value: Any):
        """Set configuration value by dot-separated path."""
        keys = key_path.split('.')
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
    
    def _merge_config(self, base: Dict, override: Dict):
        """Recursively merge config dictionaries."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value
    
    @property
    def database_path(self) -> str:
        """Get the database path, expanding user directory."""
        path = self.get("database.path", "~/.memory/memory.db")
        if path is None:
            path = "~/.memory/memory.db"
        return os.path.expanduser(str(path))

# Global config instance
config = Config()