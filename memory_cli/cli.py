"""
Main CLI interface for memory system.
"""

import click
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import track
from rich.prompt import Prompt, Confirm
from pathlib import Path

from .config import config
from .database import Database
from .models import Memory

console = Console()


def get_database() -> Database:
    """Get database instance."""
    db_path = config.database_path
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    db = Database(db_path)
    # Tables are created automatically in Database.__init__
    return db


@click.group()
@click.version_option(version="0.1.0")
def main():
    """Memory CLI - A hierarchical memory system for AI agents."""
    pass


@main.command()
@click.option('--title', '-t', help='Memory title')
@click.option('--content', '-c', help='Memory content')
@click.option('--tags', help='Comma-separated tags')
@click.option('--memory-type', default='long_term', 
              type=click.Choice(['short_term', 'working_memory', 'long_term', 'archival']))
@click.option('--importance', default=0.0, type=float, help='Importance score (0-10)')
@click.option('--file', '-f', type=click.File('r'), help='Read content from file')
def create(title, content, tags, memory_type, importance, file):
    """Create a new memory entry."""
    db = get_database()
    
    # Get title if not provided
    if not title:
        if file:
            title = Path(file.name).stem
        else:
            title = Prompt.ask("Enter memory title")
    
    # Get content if not provided
    if not content and not file:
        content = Prompt.ask("Enter memory content", multiline=True)
    elif file:
        content = file.read()
    
    # Parse tags
    tag_list = []
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',')]
    
    # Create memory
    memory = Memory(
        title=title,
        content=content,
        tags=tag_list,
        memory_type=memory_type,
        importance_score=importance
    )
    
    created = db.create_memory(memory)
    
    console.print(f"[green]✓[/green] Created memory {created.id}: {created.title}")
    console.print(f"[dim]Tags: {', '.join(created.tags) if created.tags else 'None'}[/dim]")


@main.command()
@click.argument('memory_id', type=int)
def get(memory_id):
    """Get a specific memory by ID."""
    db = get_database()
    
    memory = db.get_memory(memory_id)
    if memory:
        console.print(Panel(
            f"[bold]{memory.title}[/bold]\n\n"
            f"{memory.content}\n\n"
            f"[dim]ID: {memory.id}[/dim]\n"
            f"[dim]Type: {memory.memory_type}[/dim]\n"
            f"[dim]Tags: {', '.join(memory.tags) if memory.tags else 'None'}[/dim]\n"
            f"[dim]Created: {memory.created_at.strftime('%Y-%m-%d %H:%M')}[/dim]\n"
            f"[dim]Accessed: {memory.access_count} times[/dim]",
            title=f"Memory {memory_id}"
        ))
    else:
        console.print(f"[red]✗[/red] Memory {memory_id} not found")


@main.command()
@click.option('--limit', '-l', default=20, help='Number of memories to show')
@click.option('--memory-type', help='Filter by memory type')
@click.option('--tags', help='Filter by tags (comma-separated)')
@click.option('--format', 'output_format', default='table', 
              type=click.Choice(['table', 'json', 'simple']))
def list(limit, memory_type, tags, output_format):
    """List memories."""
    db = get_database()
    
    # Parse tags
    tag_list = []
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',')]
    
    memories = db.list_memories(
        limit=limit,
        memory_type=memory_type,
        tags=tag_list
    )
    
    if not memories:
        console.print("[yellow]No memories found[/yellow]")
        return
    
    if output_format == 'json':
        memory_data = [m.to_dict() for m in memories]
        console.print(json.dumps(memory_data, indent=2, default=str))
    elif output_format == 'simple':
        for memory in memories:
            console.print(f"{memory.id}: {memory.title}")
    else:  # table format
        table = Table(title=f"Memories (showing {len(memories)})")
        table.add_column("ID", style="dim", width=6)
        table.add_column("Title", style="bold")
        table.add_column("Type", width=12)
        table.add_column("Tags", width=20)
        table.add_column("Created", width=16)
        table.add_column("Access", width=6)
        
        for memory in memories:
            tags_str = ', '.join(memory.tags[:2]) if memory.tags else ''
            if len(memory.tags) > 2:
                tags_str += '...'
            
            table.add_row(
                str(memory.id),
                memory.title[:50] + '...' if len(memory.title) > 50 else memory.title,
                memory.memory_type,
                tags_str,
                memory.created_at.strftime('%Y-%m-%d %H:%M') if memory.created_at else '',
                str(memory.access_count)
            )
        
        console.print(table)


@main.command()
@click.argument('query')
@click.option('--limit', '-l', default=20, help='Number of results to show')
def search(query, limit):
    """Search memories."""
    db = get_database()
    
    memories = db.search_memories(query, limit)
    
    if not memories:
        console.print(f"[yellow]No memories found matching '{query}'[/yellow]")
        return
    
    console.print(f"[green]Found {len(memories)} memories matching '{query}':[/green]")
    
    for memory in memories:
        tags_str = ', '.join(memory.tags[:3]) if memory.tags else ''
        console.print(f"[dim]{memory.id}:[/dim] [bold]{memory.title}[/bold]")
        if tags_str:
            console.print(f"  [dim]Tags: {tags_str}[/dim]")
        
        # Show brief content snippet
        content_preview = memory.content[:100] + '...' if len(memory.content) > 100 else memory.content
        console.print(f"  {content_preview}")
        console.print()


@main.command()
@click.argument('memory_id', type=int)
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
def delete(memory_id, confirm):
    """Delete (archive) a memory."""
    db = get_database()
    
    # Get memory for confirmation
    memory = db.get_memory(memory_id)
    if not memory:
        console.print(f"[red]✗[/red] Memory {memory_id} not found")
        return
    
    if not confirm:
        if not Confirm.ask(f"Delete memory '{memory.title}' (ID: {memory_id})?"):
            console.print("Cancelled")
            return
    
    if db.delete_memory(memory_id):
        console.print(f"[green]✓[/green] Archived memory {memory_id}: {memory.title}")
    else:
        console.print(f"[red]✗[/red] Failed to delete memory {memory_id}")


@main.command()
@click.argument('memory_id', type=int)
@click.option('--title', help='New title')
@click.option('--content', help='New content')
@click.option('--tags', help='New tags (comma-separated)')
@click.option('--memory-type', type=click.Choice(['short_term', 'working_memory', 'long_term', 'archival']))
@click.option('--importance', type=float, help='New importance score (0-10)')
def update(memory_id, title, content, tags, memory_type, importance):
    """Update an existing memory."""
    db = get_database()
    
    # Get existing memory
    memory = db.get_memory(memory_id)
    if not memory:
        console.print(f"[red]✗[/red] Memory {memory_id} not found")
        return
    
    # Update fields if provided
    if title:
        memory.title = title
    if content:
        memory.content = content
    if tags:
        memory.tags = [tag.strip() for tag in tags.split(',')]
    if memory_type:
        memory.memory_type = memory_type
    if importance is not None:
        memory.importance_score = importance
    
    try:
        updated = db.update_memory(memory)
        console.print(f"[green]✓[/green] Updated memory {updated.id}: {updated.title}")
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to update memory: {e}")


@main.command()
def init():
    """Initialize the memory database."""
    db = get_database()
    console.print("[green]✓[/green] Memory database initialized")
    console.print(f"[dim]Database location: {config.database_path}[/dim]")


@main.command()
@click.option('--format', 'output_format', default='yaml', 
              type=click.Choice(['yaml', 'json']))
def config_show(output_format):
    """Show current configuration."""
    if output_format == 'json':
        console.print(json.dumps(config.config, indent=2))
    else:
        import yaml
        console.print(yaml.dump(config.config, default_flow_style=False))


@main.command()
@click.argument('key')
@click.argument('value')
def config_set(key, value):
    """Set configuration value."""
    # Try to parse value as appropriate type
    if value.lower() in ('true', 'false'):
        value = value.lower() == 'true'
    elif value.isdigit():
        value = int(value)
    elif '.' in value and value.replace('.', '').isdigit():
        value = float(value)
    
    config.set(key, value)
    config.save()
    console.print(f"[green]✓[/green] Set {key} = {value}")


@main.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--recursive', '-r', is_flag=True, help='Import recursively')
def import_cmd(path, recursive):
    """Import markdown files from path."""
    from .importer import MarkdownImporter
    
    db = get_database()
    importer = MarkdownImporter(db)
    
    path_obj = Path(path)
    
    if path_obj.is_file():
        if path_obj.suffix != '.md':
            console.print("[red]Error: Only markdown files can be imported[/red]")
            return
        
        try:
            memory = importer.import_file(path)
            console.print(f"[green]✓[/green] Imported: {memory.title}")
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to import: {e}")
    
    elif path_obj.is_dir():
        memories = importer.import_directory(path, recursive=recursive)
        console.print(f"[green]Successfully imported {len(memories)} memories[/green]")
    
    else:
        console.print(f"[red]Error: {path} is not a valid file or directory[/red]")


# Rename import to import_cmd to avoid conflict with Python keyword
if __name__ == '__main__':
    main()