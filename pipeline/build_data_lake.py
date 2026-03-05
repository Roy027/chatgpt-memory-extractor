from __future__ import annotations

"""
Build Markdown Data Lake from parsed ChatGPT conversations.
Phase 2: Write clean Markdown files organized by YYYY/MM/title.md

Each file contains:
  - YAML frontmatter with metadata
  - Clean dialogue formatted as User/Assistant turns
"""

import os
import sys
from pathlib import Path
from chatgpt_parser import parse_conversations, sanitize_filename


def build_data_lake(
    conversations: list[dict],
    output_dir: str = "DataLake",
):
    """
    Write parsed conversations as Markdown files to a structured directory.
    
    Structure: output_dir/YYYY/MM/sanitized_title.md
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    written = 0
    duplicates = 0
    
    for conv in conversations:
        if not conv['create_time']:
            continue
        
        year = conv['create_time'].strftime('%Y')
        month = conv['create_time'].strftime('%m')
        
        # Create directory
        dir_path = output_path / year / month
        dir_path.mkdir(parents=True, exist_ok=True)
        
        # Build filename (handle duplicates)
        base_name = sanitize_filename(conv['title'])
        file_path = dir_path / f"{base_name}.md"
        
        # If file exists, append conversation_id to disambiguate
        if file_path.exists():
            short_id = conv['id'][:8]
            file_path = dir_path / f"{base_name}_{short_id}.md"
            duplicates += 1
        
        # Build Markdown content
        md_content = _build_markdown(conv)
        
        # Write
        file_path.write_text(md_content, encoding='utf-8')
        written += 1
        
        if written % 500 == 0:
            print(f"  Written {written} files...")
    
    print(f"Data Lake built: {written} files written to {output_path}")
    if duplicates:
        print(f"  ({duplicates} duplicate titles disambiguated)")
    
    return written


def _build_markdown(conv: dict) -> str:
    """Build a Markdown document for a single conversation."""
    lines = []
    
    # YAML frontmatter
    lines.append('---')
    lines.append(f'title: "{_escape_yaml(conv["title"])}"')
    lines.append(f'date: {conv["create_time"].isoformat() if conv["create_time"] else "unknown"}')
    if conv['update_time']:
        lines.append(f'updated: {conv["update_time"].isoformat()}')
    lines.append(f'model: {conv["model"]}')
    lines.append(f'conversation_id: {conv["id"]}')
    lines.append(f'message_count: {conv["message_count"]}')
    lines.append(f'user_message_count: {conv["user_message_count"]}')
    lines.append('---')
    lines.append('')
    
    # Title
    lines.append(f'# {conv["title"]}')
    lines.append('')
    
    # Messages
    for msg in conv['messages']:
        if msg['role'] == 'user':
            lines.append('## User')
        else:
            lines.append('## Assistant')
        
        # Add timestamp if available
        if msg.get('timestamp'):
            lines.append(f'*{msg["timestamp"].strftime("%Y-%m-%d %H:%M")}*')
        
        lines.append('')
        lines.append(msg['content'])
        lines.append('')
    
    return '\n'.join(lines)


def _escape_yaml(text: str) -> str:
    """Escape special characters for YAML string values."""
    return text.replace('"', '\\"').replace('\n', ' ')


# --- Main ---
if __name__ == '__main__':
    json_path = sys.argv[1] if len(sys.argv) > 1 else 'Data_20260221/conversations.json'
    output_dir = sys.argv[2] if len(sys.argv) > 2 else 'DataLake'
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else None
    
    print(f"Source: {json_path}")
    print(f"Output: {output_dir}")
    if limit:
        print(f"Limit:  {limit} conversations")
    print()
    
    convos = parse_conversations(json_path, limit=limit)
    build_data_lake(convos, output_dir)
