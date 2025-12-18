import pytest
import tempfile
import os
from pathlib import Path

from memory_cli.importer import MarkdownImporter
from memory_cli.models import Memory


class TestMarkdownImporter:
    def setup_method(self):
        """Setup test importer and temp database."""
        fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        from memory_cli.database import Database
        self.db = Database(self.db_path)
        self.importer = MarkdownImporter(self.db)
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Cleanup temp database and files."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
        
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_import_simple_markdown(self):
        """Test importing simple markdown file."""
        # Create test markdown file
        test_file = Path(self.temp_dir) / 'test.md'
        test_file.write_text('# Test Memory\n\nThis is test content.')
        
        memory = self.importer.import_file(str(test_file))
        
        assert memory.title == 'Test Memory'
        assert 'This is test content' in memory.content
        assert memory.source_type == 'markdown_import'
        assert memory.importance_score == 5.0  # default
        assert memory.memory_type == 'long_term'  # default
    
    def test_import_with_frontmatter(self):
        """Test importing markdown with YAML frontmatter."""
        content = """---
title: Custom Title
tags: [test, importer]
importance: 8.5
type: working_memory
---
# Frontmatter Content

This content has frontmatter."""
        
        test_file = Path(self.temp_dir) / 'frontmatter.md'
        test_file.write_text(content)
        
        memory = self.importer.import_file(str(test_file))
        
        assert memory.title == 'Custom Title'
        assert memory.tags == ['test', 'importer']
        assert memory.importance_score == 8.5
        assert memory.memory_type == 'working_memory'
    
    def test_import_title_extraction(self):
        """Test title extraction from various markdown formats."""
        # Test with heading
        content1 = '# Heading Title\n\nContent here.'
        file1 = Path(self.temp_dir) / 'heading.md'
        file1.write_text(content1)
        memory1 = self.importer.import_file(str(file1))
        assert memory1.title == 'Heading Title'
        
        # Test without heading (filename as title)
        content2 = 'Content without heading.'
        file2 = Path(self.temp_dir) / 'filename-title.md'
        file2.write_text(content2)
        memory2 = self.importer.import_file(str(file2))
        assert memory2.title == 'Filename Title'
    
    def test_import_directory_recursive(self):
        """Test importing directory recursively."""
        # Create directory structure
        subdir = Path(self.temp_dir) / 'subdir'
        subdir.mkdir()
        
        # Create multiple files
        (Path(self.temp_dir) / 'file1.md').write_text('# File 1\nContent 1')
        (Path(self.temp_dir) / 'file2.md').write_text('# File 2\nContent 2')
        (subdir / 'file3.md').write_text('# File 3\nContent 3')
        
        memories = self.importer.import_directory(self.temp_dir, recursive=True)
        
        assert len(memories) == 3
        titles = [m.title for m in memories]
        assert 'File 1' in titles
        assert 'File 2' in titles
        assert 'File 3' in titles
    
    def test_import_directory_non_recursive(self):
        """Test importing directory non-recursively."""
        # Create directory structure
        subdir = Path(self.temp_dir) / 'subdir'
        subdir.mkdir()
        
        # Create files
        (Path(self.temp_dir) / 'file1.md').write_text('# File 1\nContent 1')
        (subdir / 'file2.md').write_text('# File 2\nContent 2')
        
        memories = self.importer.import_directory(self.temp_dir, recursive=False)
        
        assert len(memories) == 1
        assert memories[0].title == 'File 1'
    
    def test_tag_extraction_from_path(self):
        """Test tag extraction from file path."""
        # Create nested directory structure
        subdir1 = Path(self.temp_dir) / 'knowledge'
        subdir2 = Path(self.temp_dir) / 'knowledge' / 'python'
        subdir1.mkdir()
        subdir2.mkdir()
        
        test_file = subdir2 / 'learning.md'
        test_file.write_text('# Learning Python\nContent about Python.')
        
        memory = self.importer.import_file(str(test_file))
        
        # Should include directory names as tags
        assert 'knowledge' in memory.tags
        assert 'python' in memory.tags
        assert 'learning' in memory.tags
    
    def test_import_nonexistent_file(self):
        """Test importing non-existent file raises error."""
        with pytest.raises(FileNotFoundError):
            self.importer.import_file('/nonexistent/file.md')
    
    def test_import_nonexistent_directory(self):
        """Test importing from non-existent directory raises error."""
        with pytest.raises(FileNotFoundError):
            self.importer.import_directory('/nonexistent/dir')
    
    def test_import_invalid_frontmatter(self):
        """Test importing with invalid YAML frontmatter."""
        content = """---
title: Test
tags: unclosed_bracket [test
---
# Content
        
Invalid YAML here."""
        
        test_file = Path(self.temp_dir) / 'invalid.md'
        test_file.write_text(content)
        
        # Should not crash, should use defaults
        memory = self.importer.import_file(str(test_file))
        assert memory.title == 'Invalid'  # from filename
        assert memory.importance_score == 5.0  # default