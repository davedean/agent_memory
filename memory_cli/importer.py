"""
Import markdown files into memory database.
"""

import os
from pathlib import Path
from typing import List, Dict, Any

from .database import Database
from .models import Memory
from .cli import console


class MarkdownImporter:
    def __init__(self, db: Database):
        self.db = db
    
    def import_file(self, file_path: str) -> Memory:
        """Import a single markdown file."""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract title from filename or first heading
        title = self._extract_title(path, content)
        
        # Parse frontmatter if present
        metadata = self._parse_frontmatter(content)
        
        # Extract tags from metadata or filename
        tags = self._extract_tags(path, metadata)
        
        # Create memory
        memory = Memory(
            title=title,
            content=content,
            tags=tags,
            source_type="markdown_import",
            importance_score=metadata.get('importance', 5.0),
            memory_type=metadata.get('type', 'long_term'),
            metadata=metadata
        )
        
        return self.db.create_memory(memory)
    
    def import_directory(self, dir_path: str, recursive: bool = True) -> List[Memory]:
        """Import all markdown files from a directory."""
        path = Path(dir_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Directory not found: {dir_path}")
        
        # Find all markdown files
        if recursive:
            md_files = list(path.rglob("*.md"))
        else:
            md_files = list(path.glob("*.md"))
        
        memories = []
        console.print(f"Found {len(md_files)} markdown files to import...")
        
        for i, file_path in enumerate(md_files, 1):
            try:
                memory = self.import_file(str(file_path))
                memories.append(memory)
                console.print(f"[green]✓[/green] [{i}/{len(md_files)}] Imported: {memory.title}")
            except Exception as e:
                console.print(f"[red]✗[/red] [{i}/{len(md_files)}] Failed to import {file_path}: {e}")
        
        console.print(f"[green]Successfully imported {len(memories)} files[/green]")
        return memories
    
    def _extract_title(self, path: Path, content: str) -> str:
        """Extract title from content or filename."""
        # Look for first heading
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('# '):
                return line[2:].strip()
        
        # Use filename as fallback
        return path.stem.replace('_', ' ').replace('-', ' ').title()
    
    def _parse_frontmatter(self, content: str) -> Dict[str, Any]:
        """Parse YAML frontmatter from markdown content."""
        import yaml
        
        lines = content.split('\n')
        
        # Check if frontmatter exists
        if not content.startswith('---'):
            return {}
        
        # Find end of frontmatter
        end_index = None
        for i, line in enumerate(lines[1:], 1):
            if line.strip() == '---':
                end_index = i
                break
        
        if end_index is None:
            return {}
        
        # Parse YAML frontmatter
        frontmatter_text = '\n'.join(lines[1:end_index])
        try:
            return yaml.safe_load(frontmatter_text) or {}
        except yaml.YAMLError:
            return {}
    
    def _extract_tags(self, path: Path, metadata: Dict[str, Any]) -> List[str]:
        """Extract tags from metadata or path."""
        # Use tags from metadata if available
        if 'tags' in metadata:
            if isinstance(metadata['tags'], list):
                return metadata['tags']
            elif isinstance(metadata['tags'], str):
                return [tag.strip() for tag in metadata['tags'].split(',')]
        
        # Generate tags from path
        tags = []
        parts = path.parts
        
        # Add directory names as tags (skip hidden dirs)
        for part in parts:
            if not part.startswith('.') and part != 'memory':
                tags.append(part.lower().replace(' ', '_'))
        
        # Add filename stem as tag
        tags.append(path.stem.lower())
        
        return list(set(tags))  # Remove duplicates