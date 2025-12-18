import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from memory_cli.cli import main
from memory_cli.database import Database
from memory_cli.config import Config
from memory_cli.models import Memory


class TestCLI:
    def setup_method(self):
        """Setup test runner and temp database."""
        self.runner = CliRunner()
        fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
    
    def teardown_method(self):
        """Cleanup temp database."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    @patch('memory_cli.cli.get_database')
    def test_init_command(self, mock_get_db):
        """Test init command."""
        mock_get_db.return_value = MagicMock()
        result = self.runner.invoke(main, ['init'])
        
        assert result.exit_code == 0
        assert 'Memory database initialized' in result.output
    
    @patch('memory_cli.cli.get_database')
    def test_create_command_interactive(self, mock_get_db):
        """Test create command with interactive input."""
        mock_db = MagicMock()
        mock_db.create_memory.return_value = Memory(
            id=1, title="Test", content="Content", tags=["test"]
        )
        mock_get_db.return_value = mock_db
        
        with patch('memory_cli.cli.Prompt.ask') as mock_prompt:
            mock_prompt.side_effect = ["Test Memory", "Test content"]
            result = self.runner.invoke(main, ['create'])
            
            assert result.exit_code == 0
            assert 'Created memory 1' in result.output
    
    @patch('memory_cli.cli.get_database')
    def test_create_command_with_options(self, mock_get_db):
        """Test create command with all options."""
        mock_db = MagicMock()
        mock_db.create_memory.return_value = Memory(
            id=1, title="Test", content="Content", tags=["test", "cli"]
        )
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, [
            'create',
            '--title', 'Test Memory',
            '--content', 'Test content',
            '--tags', 'test,cli',
            '--importance', '8.5'
        ])
        
        assert result.exit_code == 0
        assert 'Created memory 1' in result.output
        mock_db.create_memory.assert_called_once()
    
    @patch('memory_cli.cli.get_database')
    def test_list_command(self, mock_get_db):
        """Test list command."""
        mock_db = MagicMock()
        mock_db.list_memories.return_value = [
            Memory(id=1, title="Memory 1", tags=["test"]),
            Memory(id=2, title="Memory 2", tags=["cli"])
        ]
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, ['list'])
        
        assert result.exit_code == 0
        assert 'Memory 1' in result.output
        assert 'Memory 2' in result.output
    
    @patch('memory_cli.cli.get_database')
    def test_list_command_json_format(self, mock_get_db):
        """Test list command with JSON output."""
        mock_db = MagicMock()
        mock_db.list_memories.return_value = [
            Memory(id=1, title="Test", content="Content")
        ]
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, ['list', '--format', 'json'])
        
        assert result.exit_code == 0
        assert '"id": 1' in result.output
    
    @patch('memory_cli.cli.get_database')
    def test_get_command(self, mock_get_db):
        """Test get command."""
        mock_db = MagicMock()
        mock_db.get_memory.return_value = Memory(
            id=1, title="Test", content="Test content"
        )
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, ['get', '1'])
        
        assert result.exit_code == 0
        assert 'Test' in result.output
        assert 'Test content' in result.output
        mock_db.get_memory.assert_called_once_with(1)
    
    @patch('memory_cli.cli.get_database')
    def test_get_not_found(self, mock_get_db):
        """Test get command with non-existent memory."""
        mock_db = MagicMock()
        mock_db.get_memory.return_value = None
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, ['get', '999'])
        
        assert result.exit_code == 0
        assert 'not found' in result.output
    
    @patch('memory_cli.cli.get_database')
    def test_search_command(self, mock_get_db):
        """Test search command."""
        mock_db = MagicMock()
        mock_db.search_memories.return_value = [
            Memory(id=1, title="Python Learning", content="Content about Python")
        ]
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, ['search', 'python'])
        
        assert result.exit_code == 0
        assert 'Python Learning' in result.output
        assert 'Found 1 memories' in result.output
        mock_db.search_memories.assert_called_once_with('python', 20)
    
    @patch('memory_cli.cli.get_database')
    def test_update_command(self, mock_get_db):
        """Test update command."""
        mock_db = MagicMock()
        updated_memory = Memory(id=1, title="Updated Title")
        mock_db.get_memory.return_value = updated_memory
        mock_db.update_memory.return_value = updated_memory
        mock_get_db.return_value = mock_db
        
        result = self.runner.invoke(main, [
            'update', '1', '--title', 'Updated Title'
        ])
        
        assert result.exit_code == 0
        assert 'Updated memory 1' in result.output
        mock_db.update_memory.assert_called_once()
    
    @patch('memory_cli.cli.get_database')
    def test_delete_command_with_confirmation(self, mock_get_db):
        """Test delete command with confirmation."""
        mock_db = MagicMock()
        mock_db.get_memory.return_value = Memory(
            id=1, title="Test Memory"
        )
        mock_db.delete_memory.return_value = True
        mock_get_db.return_value = mock_db
        
        with patch('memory_cli.cli.Confirm.ask') as mock_confirm:
            mock_confirm.return_value = True
            result = self.runner.invoke(main, ['delete', '1'])
            
            assert result.exit_code == 0
            assert 'Archived memory 1' in result.output
            mock_db.delete_memory.assert_called_once_with(1)
    
    @patch('memory_cli.cli.get_database')
    def test_delete_command_cancelled(self, mock_get_db):
        """Test delete command when cancelled."""
        mock_db = MagicMock()
        mock_db.get_memory.return_value = Memory(id=1, title="Test")
        mock_get_db.return_value = mock_db
        
        with patch('memory_cli.cli.Confirm.ask') as mock_confirm:
            mock_confirm.return_value = False
            result = self.runner.invoke(main, ['delete', '1'])
            
            assert result.exit_code == 0
            assert 'Cancelled' in result.output
            mock_db.delete_memory.assert_not_called()


class TestConfigCLI:
    def setup_method(self):
        """Setup test runner."""
        self.runner = CliRunner()
    
    @patch('memory_cli.cli.config')
    def test_config_show_command(self, mock_config):
        """Test config-show command."""
        mock_config.config = {'database': {'path': '/test/path'}}
        mock_config.get = lambda key, default=None: '/test/path'
        
        with patch('memory_cli.cli.console.print') as mock_print:
            result = self.runner.invoke(main, ['config-show'])
            assert result.exit_code == 0
    
    @patch('memory_cli.cli.config')
    def test_config_set_command(self, mock_config):
        """Test config-set command."""
        result = self.runner.invoke(main, ['config-set', 'database.path', '/new/path'])
        
        assert result.exit_code == 0
        mock_config.set.assert_called_once_with('database.path', '/new/path')
        mock_config.save.assert_called_once()


class TestImporter:
    def setup_method(self):
        """Setup test runner and temp database."""
        self.runner = CliRunner()
        fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Cleanup temp database and files."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
        
        # Cleanup temp dir
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    @patch('memory_cli.cli.get_database')
    def test_import_single_file(self, mock_get_db):
        """Test importing a single markdown file."""
        from memory_cli.importer import MarkdownImporter
        mock_db = MagicMock()
        mock_db.create_memory.return_value = Memory(id=1, title="Test")
        mock_get_db.return_value = mock_db
        
        # Create test markdown file
        test_file = os.path.join(self.temp_dir, 'test.md')
        with open(test_file, 'w') as f:
            f.write('# Test Memory\n\nThis is test content.')
        
        importer = MarkdownImporter(mock_db)
        memory = importer.import_file(test_file)
        
        assert memory.title == "Test Memory"
        assert "This is test content" in memory.content
        assert memory.source_type == "markdown_import"
    
    @patch('memory_cli.cli.get_database')
    def test_import_command(self, mock_get_db):
        """Test import command via CLI."""
        mock_db = MagicMock()
        mock_db.create_memory.return_value = Memory(id=1, title="Test")
        mock_get_db.return_value = mock_db
        
        # Create test markdown file
        test_file = os.path.join(self.temp_dir, 'test.md')
        with open(test_file, 'w') as f:
            f.write('# Test\nContent')
        
        result = self.runner.invoke(main, ['import', test_file])
        
        assert result.exit_code == 0
        assert 'Imported: Test' in result.output