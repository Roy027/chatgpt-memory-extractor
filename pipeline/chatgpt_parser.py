from __future__ import annotations

"""
ChatGPT Conversations JSON Parser
Phase 1: Parse & Clean dialogue from OpenAI's conversations.json export.

The JSON structure uses a tree-based 'mapping' where each node has:
  - id, message (nullable), parent, children
  - message.author.role: 'system' | 'user' | 'assistant' | 'tool'
  - message.content.parts: list of text strings (or dicts for images/files)
  - message.create_time: unix timestamp

We walk the tree from root to leaves following the 'children' chain,
collecting user and assistant messages in order.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional


def parse_conversations(filepath: str, limit: Optional[int] = None) -> list[dict]:
    """
    Load and parse conversations.json into clean conversation dicts.
    
    Args:
        filepath: Path to conversations.json
        limit: If set, only parse the first N conversations (for testing)
    
    Returns:
        List of dicts with keys:
            - id: str (conversation_id)
            - title: str
            - create_time: datetime
            - update_time: datetime
            - model: str
            - messages: list of {role: str, content: str, timestamp: datetime|None}
    """
    print(f"Loading {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)
    
    total = len(raw_data)
    if limit:
        raw_data = raw_data[:limit]
    
    print(f"Loaded {total} conversations, parsing {len(raw_data)}...")
    
    parsed = []
    skipped = 0
    
    for i, conv in enumerate(raw_data):
        result = _parse_single_conversation(conv)
        if result is None:
            skipped += 1
            continue
        parsed.append(result)
        
        if (i + 1) % 500 == 0:
            print(f"  Parsed {i + 1}/{len(raw_data)}...")
    
    print(f"Done. Parsed {len(parsed)} conversations, skipped {skipped}.")
    return parsed


def _parse_single_conversation(conv: dict) -> Optional[dict]:
    """Parse a single conversation from the raw JSON object."""
    mapping = conv.get('mapping', {})
    if not mapping:
        return None
    
    # Find the root node (the one with no parent or parent is null)
    root_id = None
    for node_id, node in mapping.items():
        if node.get('parent') is None:
            root_id = node_id
            break
    
    if root_id is None:
        return None
    
    # Walk the tree depth-first, following the primary (first) child path
    # This gives us the main conversation thread
    messages = []
    _walk_tree(mapping, root_id, messages)
    
    # Filter: skip conversations with no user messages
    user_msgs = [m for m in messages if m['role'] == 'user']
    if not user_msgs:
        return None
    
    # Parse timestamps
    create_time = conv.get('create_time')
    update_time = conv.get('update_time')
    
    return {
        'id': conv.get('conversation_id') or conv.get('id', ''),
        'title': conv.get('title', 'Untitled'),
        'create_time': datetime.fromtimestamp(create_time) if create_time else None,
        'update_time': datetime.fromtimestamp(update_time) if update_time else None,
        'model': conv.get('default_model_slug', 'unknown'),
        'message_count': len(messages),
        'user_message_count': len(user_msgs),
        'messages': messages,
    }


def _walk_tree(mapping: dict, root_node_id: str, messages: list):
    """Iteratively walk the conversation tree to extract ordered messages."""
    stack = [root_node_id]
    
    while stack:
        node_id = stack.pop()
        node = mapping.get(node_id)
        if not node:
            continue
        
        msg = node.get('message')
        if msg:
            role = msg.get('author', {}).get('role', 'unknown')
            content = _extract_content(msg.get('content', {}))
            create_time = msg.get('create_time')
            
            # Only keep user and assistant messages with actual content
            if role in ('user', 'assistant') and content.strip():
                timestamp = None
                if create_time:
                    try:
                        timestamp = datetime.fromtimestamp(create_time)
                    except (OSError, ValueError):
                        pass
                
                messages.append({
                    'role': role,
                    'content': content.strip(),
                    'timestamp': timestamp,
                })
        
        # Follow children depth-first (push in reverse order to process first child first)
        children = node.get('children', [])
        for child_id in reversed(children):
            stack.append(child_id)


def _extract_content(content_obj: dict) -> str:
    """Extract text content from the message content object."""
    if not isinstance(content_obj, dict):
        return str(content_obj) if content_obj else ''
    
    content_type = content_obj.get('content_type', '')
    parts = content_obj.get('parts', [])
    
    text_parts = []
    for part in parts:
        if isinstance(part, str):
            text_parts.append(part)
        elif isinstance(part, dict):
            # Handle image/file references - just note them
            if part.get('content_type') == 'image_asset_pointer':
                text_parts.append('[Image]')
            elif part.get('asset_pointer'):
                text_parts.append('[File Attachment]')
            elif part.get('text'):
                text_parts.append(part['text'])
        # Skip None and other types
    
    return '\n'.join(text_parts)


def sanitize_filename(title: str, max_length: int = 80) -> str:
    """Sanitize a conversation title for use as a filename."""
    if not title:
        title = 'Untitled'
    # Remove/replace invalid filename characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', title)
    # Replace multiple spaces/underscores with single
    sanitized = re.sub(r'[\s_]+', '_', sanitized)
    # Trim
    sanitized = sanitized.strip('_. ')
    # Truncate
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rstrip('_')
    return sanitized or 'Untitled'


# --- Self-test ---
if __name__ == '__main__':
    import sys
    filepath = sys.argv[1] if len(sys.argv) > 1 else 'conversations.json'
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    
    convos = parse_conversations(filepath, limit=limit)
    
    for c in convos:
        print(f"\n{'='*60}")
        print(f"Title: {c['title']}")
        print(f"Date:  {c['create_time']}")
        print(f"Model: {c['model']}")
        print(f"Messages: {c['message_count']} ({c['user_message_count']} user)")
        print(f"-"*60)
        for msg in c['messages'][:4]:  # Show first 4 messages
            role_tag = "🧑 User" if msg['role'] == 'user' else "🤖 Asst"
            content_preview = msg['content'][:200]
            print(f"  {role_tag}: {content_preview}")
        if len(c['messages']) > 4:
            print(f"  ... ({len(c['messages']) - 4} more messages)")
