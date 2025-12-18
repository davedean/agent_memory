"""
Simple database layer for memory CLI using direct SQLite.
"""

import os
import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any

from .models import Memory, MemoryRelationship


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._create_tables()
    
    def _create_tables(self):
        """Create all database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create memories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                summary TEXT,
                importance_score REAL DEFAULT 0.0,
                access_count INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT,
                last_accessed TEXT,
                memory_type TEXT DEFAULT 'long_term',
                parent_id INTEGER,
                tags TEXT,  -- JSON array
                categories TEXT,  -- JSON array
                entities TEXT,  -- JSON array
                sentiment TEXT,
                confidence_level REAL DEFAULT 0.0,
                source_type TEXT DEFAULT 'manual',
                embedding TEXT,  -- JSON array
                metadata TEXT,  -- JSON object
                FOREIGN KEY (parent_id) REFERENCES memories (id)
            )
        """)
        
        # Create memory_relationships table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memory_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_memory_id INTEGER NOT NULL,
                child_memory_id INTEGER NOT NULL,
                relationship_type TEXT DEFAULT 'related',
                strength REAL DEFAULT 1.0,
                created_at TEXT,
                FOREIGN KEY (parent_memory_id) REFERENCES memories (id),
                FOREIGN KEY (child_memory_id) REFERENCES memories (id)
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_created_at ON memories (created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_memory_type ON memories (memory_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_title ON memories (title)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_memories_updated_at ON memories (updated_at)")
        
        # Create FTS5 virtual table
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                title,
                content,
                tags,
                content='memories',
                content_rowid='id'
            )
        """)
        
        # Create triggers to keep FTS table in sync
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                INSERT INTO memories_fts(rowid, title, content, tags) 
                VALUES (new.id, new.title, new.content, new.tags);
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, title, content, tags) 
                VALUES('delete', old.id, old.title, old.content, old.tags);
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, title, content, tags) 
                VALUES('delete', old.id, old.title, old.content, old.tags);
                INSERT INTO memories_fts(rowid, title, content, tags) 
                VALUES (new.id, new.title, new.content, new.tags);
            END
        """)
        
        conn.commit()
        conn.close()
    
    def _memory_from_row(self, row) -> Memory:
        """Convert database row to Memory object."""
        memory = Memory()
        memory.id = row[0]
        memory.title = row[1] or ''
        memory.content = row[2] or ''
        memory.summary = row[3] or ''
        memory.importance_score = row[4] or 0.0
        memory.access_count = row[5] or 0
        memory.created_at = datetime.fromisoformat(row[6]) if row[6] else datetime.utcnow()
        memory.updated_at = datetime.fromisoformat(row[7]) if row[7] else datetime.utcnow()
        memory.last_accessed = datetime.fromisoformat(row[8]) if row[8] else None
        memory.memory_type = row[9] or 'long_term'
        memory.parent_id = row[10]
        memory.tags = json.loads(row[11]) if row[11] else []
        memory.categories = json.loads(row[12]) if row[12] else []
        memory.entities = json.loads(row[13]) if row[13] else []
        memory.sentiment = row[14]
        memory.confidence_level = row[15] or 0.0
        memory.source_type = row[16] or 'manual'
        memory.embedding = json.loads(row[17]) if row[17] else None
        memory.metadata = json.loads(row[18]) if row[18] else {}
        
        return memory
    
    def create_memory(self, memory: Memory) -> Memory:
        """Create a new memory."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO memories (
                title, content, summary, importance_score, access_count,
                created_at, updated_at, last_accessed, memory_type, parent_id,
                tags, categories, entities, sentiment, confidence_level,
                source_type, embedding, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            memory.title, memory.content, memory.summary, memory.importance_score,
            memory.access_count, memory.created_at.isoformat() if memory.created_at else None,
            memory.updated_at.isoformat() if memory.updated_at else None,
            memory.last_accessed.isoformat() if memory.last_accessed else None,
            memory.memory_type, memory.parent_id, json.dumps(memory.tags),
            json.dumps(memory.categories), json.dumps(memory.entities), memory.sentiment,
            memory.confidence_level, memory.source_type, json.dumps(memory.embedding) if memory.embedding else None,
            json.dumps(memory.metadata)
        ))
        
        memory.id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return memory
    
    def get_memory(self, memory_id: int) -> Optional[Memory]:
        """Get a memory by ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM memories WHERE id = ?
        """, (memory_id,))
        
        row = cursor.fetchone()
        
        if row:
            # Update access count and last accessed
            cursor.execute("""
                UPDATE memories 
                SET access_count = access_count + 1, last_accessed = ?
                WHERE id = ?
            """, (datetime.utcnow().isoformat(), memory_id))
            
            # Get the updated row
            cursor.execute("SELECT * FROM memories WHERE id = ?", (memory_id,))
            updated_row = cursor.fetchone()
            
            conn.commit()
            memory = self._memory_from_row(updated_row)
            conn.close()
            return memory
        
        conn.close()
        return None
    
    def list_memories(self, limit: int = 20, offset: int = 0, 
                     memory_type: str = None, tags: List[str] | None = None) -> List[Memory]:
        """List memories with filtering."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = "SELECT * FROM memories WHERE 1=1"
        params = []
        
        if memory_type:
            query += " AND memory_type = ?"
            params.append(memory_type)
        
        if tags:
            for tag in tags:
                if tag:  # Skip empty tags
                    query += " AND tags LIKE ?"
                    params.append(f'%{tag}%')
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [self._memory_from_row(row) for row in rows]
    
    def update_memory(self, memory: Memory) -> Memory:
        """Update an existing memory."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE memories SET
                title = ?, content = ?, summary = ?, importance_score = ?,
                memory_type = ?, parent_id = ?, tags = ?, categories = ?,
                entities = ?, sentiment = ?, confidence_level = ?,
                source_type = ?, embedding = ?, metadata = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            memory.title, memory.content, memory.summary, memory.importance_score,
            memory.memory_type, memory.parent_id, json.dumps(memory.tags),
            json.dumps(memory.categories), json.dumps(memory.entities), memory.sentiment,
            memory.confidence_level, memory.source_type, json.dumps(memory.embedding) if memory.embedding else None,
            json.dumps(memory.metadata), datetime.utcnow().isoformat(), memory.id
        ))
        
        if cursor.rowcount == 0:
            conn.close()
            raise ValueError(f"Memory with id {memory.id} not found")
        
        conn.commit()
        conn.close()
        
        return memory
    
    def delete_memory(self, memory_id: int) -> bool:
        """Soft delete a memory (archive it)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE memories SET memory_type = 'archival' WHERE id = ?
        """, (memory_id,))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return success
    
    def search_memories(self, query: str, limit: int = 20) -> List[Memory]:
        """Search memories using FTS5."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT memories.* FROM memories_fts 
            JOIN memories ON memories.id = memories_fts.rowid 
            WHERE memories_fts MATCH ? 
            ORDER BY rank
            LIMIT ?
        """, (query, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [self._memory_from_row(row) for row in rows]