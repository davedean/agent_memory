import pytest
import tempfile
import os
from unittest.mock import patch

from memory_cli.config import Config


class TestConfig:
    def setup_method(self):
        """Setup test configuration."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.temp_dir, 'config.yaml')
    
    def teardown_method(self):
        """Cleanup temp directory."""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_default_config_creation(self):
        """Test creating config with defaults."""
        config = Config(self.config_path)
        
        assert config.get('database.path') == '~/.memory/memory.db'
        assert config.get('cli.page_size') == 20
        assert config.get('features.auto_classify') is True
    
    def test_config_load_from_file(self):
        """Test loading config from existing file."""
        # Create config file
        with open(self.config_path, 'w') as f:
            f.write('database:\n  path: /custom/path.db\ncli:\n  page_size: 50\n')
        
        config = Config(self.config_path)
        
        assert config.get('database.path') == '/custom/path.db'
        assert config.get('cli.page_size') == 50
    
    def test_config_set_and_save(self):
        """Test setting and saving config values."""
        config = Config(self.config_path)
        
        config.set('database.path', '/new/path.db')
        config.set('cli.page_size', 100)
        config.save()
        
        # Load again to verify persistence
        config2 = Config(self.config_path)
        assert config2.get('database.path') == '/new/path.db'
        assert config2.get('cli.page_size') == 100
    
    def test_database_path_expansion(self):
        """Test database path expansion."""
        config = Config(self.config_path)
        
        path = config.database_path
        assert path.startswith(os.path.expanduser('~'))
        assert path.endswith('.memory/memory.db')
    
    def test_nested_config_access(self):
        """Test accessing nested config values."""
        config = Config(self.config_path)
        
        # Test existing path
        assert config.get('cli.page_size') == 20
        assert config.get('database.backup_enabled') == True
        
        # Test non-existent path with default
        assert config.get('nonexistent.key', 'default') == 'default'
        assert config.get('nonexistent.deep.key', 'fallback') == 'fallback'
    
    def test_config_merge(self):
        """Test merging user config with defaults."""
        # Create partial config file
        with open(self.config_path, 'w') as f:
            f.write('database:\n  path: /custom/path\n  backup_enabled: false\n')
        
        config = Config(self.config_path)
        
        # User values should override defaults
        assert config.get('database.path') == '/custom/path'
        assert config.get('database.backup_enabled') is False
        
        # Defaults should remain for unspecified values
        assert config.get('database.backup_interval_hours') == 24
        assert config.get('cli.page_size') == 20