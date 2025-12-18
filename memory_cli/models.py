"""
Database models for memory CLI system.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import json


@dataclass
class Memory:
    id: Optional[int] = None
    title: str = ""
    content: str = ""
    summary: str = ""
    importance_score: float = 0.0
    access_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_accessed: Optional[datetime] = None
    memory_type: str = "long_term"  # short_term, working_memory, long_term, archival
    parent_id: Optional[int] = None
    tags: List[str] | None = None
    categories: List[str] | None = None
    entities: List[str] | None = None
    sentiment: Optional[str] = None
    confidence_level: float = 0.0
    source_type: str = "manual"
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] | None = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.categories is None:
            self.categories = []
        if self.entities is None:
            self.entities = []
        if self.metadata is None:
            self.metadata = {}
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'summary': self.summary,
            'importance_score': self.importance_score,
            'access_count': self.access_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_accessed': self.last_accessed.isoformat() if self.last_accessed else None,
            'memory_type': self.memory_type,
            'parent_id': self.parent_id,
            'tags': json.dumps(self.tags),
            'categories': json.dumps(self.categories),
            'entities': json.dumps(self.entities),
            'sentiment': self.sentiment,
            'confidence_level': self.confidence_level,
            'source_type': self.source_type,
            'embedding': json.dumps(self.embedding) if self.embedding else None,
            'metadata': json.dumps(self.metadata),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Memory':
        """Create from database dictionary."""
        memory = cls()
        memory.id = data.get('id')
        memory.title = data.get('title', '')
        memory.content = data.get('content', '')
        memory.summary = data.get('summary', '')
        memory.importance_score = data.get('importance_score', 0.0)
        memory.access_count = data.get('access_count', 0)
        
        # Parse datetime fields
        if data.get('created_at'):
            memory.created_at = datetime.fromisoformat(data['created_at'])
        if data.get('updated_at'):
            memory.updated_at = datetime.fromisoformat(data['updated_at'])
        if data.get('last_accessed'):
            memory.last_accessed = datetime.fromisoformat(data['last_accessed'])
        
        memory.memory_type = data.get('memory_type', 'long_term')
        memory.parent_id = data.get('parent_id')
        
        # Parse JSON fields
        memory.tags = json.loads(data.get('tags', '[]'))
        memory.categories = json.loads(data.get('categories', '[]'))
        memory.entities = json.loads(data.get('entities', '[]'))
        memory.sentiment = data.get('sentiment')
        memory.confidence_level = data.get('confidence_level', 0.0)
        memory.source_type = data.get('source_type', 'manual')
        
        embedding_str = data.get('embedding')
        memory.embedding = json.loads(embedding_str) if embedding_str else None
        
        metadata_str = data.get('metadata')
        memory.metadata = json.loads(metadata_str) if metadata_str else {}
        
        return memory


@dataclass
class MemoryRelationship:
    id: Optional[int] = None
    parent_memory_id: int = 0
    child_memory_id: int = 0
    relationship_type: str = "related"  # related, duplicate, contradiction, evolution
    strength: float = 1.0
    created_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()