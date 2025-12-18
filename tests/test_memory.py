import pytest
import tempfile
import os
from datetime import datetime

from memory_cli.models import Memory
from memory_cli.database import Database


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    db = Database(path)
    # Tables are created automatically in Database.__init__
    
    yield db
    
    os.unlink(path)


@pytest.fixture
def sample_memory():
    """Create sample memory for testing."""
    return Memory(
        title="Test Memory",
        content="This is a test memory content",
        tags=["test", "sample"],
        importance_score=5.0,
        memory_type="long_term"
    )


class TestMemoryModel:
    def test_memory_creation(self):
        memory = Memory(
            title="Test",
            content="Content",
            tags=["tag1", "tag2"]
        )
        
        assert memory.title == "Test"
        assert memory.content == "Content"
        assert memory.tags == ["tag1", "tag2"]
        assert memory.memory_type == "long_term"
        assert memory.importance_score == 0.0
        assert memory.created_at is not None
    
    def test_memory_to_dict(self, sample_memory):
        data = sample_memory.to_dict()
        
        assert 'id' in data
        assert data['title'] == "Test Memory"
        assert data['content'] == "This is a test memory content"
        assert data['tags'] == '["test", "sample"]'
    
    def test_memory_from_dict(self, sample_memory):
        data = sample_memory.to_dict()
        restored = Memory.from_dict(data)
        
        assert restored.title == sample_memory.title
        assert restored.content == sample_memory.content
        assert restored.tags == sample_memory.tags


class TestDatabase:
    def test_create_memory(self, temp_db, sample_memory):
        created = temp_db.create_memory(sample_memory)
        
        assert created.id is not None
        assert created.title == "Test Memory"
        assert created.created_at is not None
    
    def test_get_memory(self, temp_db, sample_memory):
        created = temp_db.create_memory(sample_memory)
        retrieved = temp_db.get_memory(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.title == created.title
        assert retrieved.access_count == 1  # Should increment on get
    
    def test_get_nonexistent_memory(self, temp_db):
        result = temp_db.get_memory(999)
        assert result is None
    
    def test_update_memory(self, temp_db, sample_memory):
        created = temp_db.create_memory(sample_memory)
        created.title = "Updated Title"
        created.importance_score = 8.0
        
        updated = temp_db.update_memory(created)
        assert updated.title == "Updated Title"
        assert updated.importance_score == 8.0
    
    def test_list_memories(self, temp_db):
        memories = []
        for i in range(5):
            memory = Memory(
                title=f"Memory {i}",
                content=f"Content {i}",
                memory_type="working_memory" if i < 2 else "long_term"
            )
            created = temp_db.create_memory(memory)
            memories.append(created)
        
        # List all memories
        all_memories = temp_db.list_memories()
        assert len(all_memories) == 5
        
        # List with type filter
        working_memories = temp_db.list_memories(memory_type="working_memory")
        assert len(working_memories) == 2
        
        # List with limit
        limited = temp_db.list_memories(limit=3)
        assert len(limited) == 3
    
    def test_delete_memory(self, temp_db, sample_memory):
        created = temp_db.create_memory(sample_memory)
        
        # Soft delete
        result = temp_db.delete_memory(created.id)
        assert result is True
        
        # Should still exist but be archived
        archived = temp_db.get_memory(created.id)
        assert archived is not None
        assert archived.memory_type == "archival"
    
    def test_search_memories(self, temp_db):
        # Create memories with different content
        memories = [
            Memory(title="Python Learning", content="Learning Python programming"),
            Memory(title="AI Development", content="Building AI systems"),
            Memory(title="Data Science", content="Analyzing data with Python"),
        ]
        
        for memory in memories:
            temp_db.create_memory(memory)
        
        # Search for "Python"
        results = temp_db.search_memories("Python")
        assert len(results) == 2
        
        # Search for "AI"
        results = temp_db.search_memories("AI")
        assert len(results) == 1
        assert "AI" in results[0].content