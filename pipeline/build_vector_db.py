from __future__ import annotations

"""
Build Vector DB from the Markdown Data Lake.
Phase 3: Chunk conversations, embed them, store in ChromaDB.

Smart chunking strategy:
  - Each conversation turn-pair (User + Assistant) becomes one chunk
  - Very long assistant responses get split at ~1000 token boundaries
  - Metadata (title, date, conversation_id) attached to each chunk
"""

import os
import re
import sys
from pathlib import Path
from datetime import datetime

import chromadb
from chromadb.utils import embedding_functions


# Use sentence-transformers all-MiniLM-L6-v2 (fast, runs on CPU, 384-dim)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "chatgpt_memory"
MAX_CHUNK_CHARS = 3000  # ~750 tokens, good for retrieval
OVERLAP_CHARS = 200     # overlap between splits


def build_vector_db(
    data_lake_dir: str = "DataLake",
    vector_db_dir: str = "VectorDB",
):
    """
    Read all Markdown files from the Data Lake, chunk them,
    and store embeddings in ChromaDB.
    """
    data_lake = Path(data_lake_dir)
    md_files = sorted(data_lake.rglob("*.md"))
    
    if not md_files:
        print(f"No .md files found in {data_lake_dir}")
        return
    
    print(f"Found {len(md_files)} markdown files in {data_lake_dir}")
    
    # Initialize ChromaDB with persistent storage
    db_path = str(Path(vector_db_dir).resolve())
    client = chromadb.PersistentClient(path=db_path)
    
    # Use sentence-transformers embedding function
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )
    
    # Create or get collection
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )
    
    total_chunks = 0
    
    for i, md_file in enumerate(md_files):
        try:
            content = md_file.read_text(encoding='utf-8')
            metadata = _parse_frontmatter(content)
            body = _strip_frontmatter(content)
            
            chunks = _smart_chunk(body, metadata)
            
            if not chunks:
                continue
            
            # Prepare batch
            ids = []
            documents = []
            metadatas = []
            
            for j, chunk in enumerate(chunks):
                chunk_id = f"{metadata.get('conversation_id', md_file.stem)}__chunk_{j}"
                ids.append(chunk_id)
                documents.append(chunk['text'])
                metadatas.append({
                    'title': metadata.get('title', md_file.stem),
                    'date': metadata.get('date', ''),
                    'model': metadata.get('model', ''),
                    'conversation_id': metadata.get('conversation_id', ''),
                    'chunk_index': j,
                    'total_chunks': len(chunks),
                    'source_file': str(md_file.relative_to(data_lake)),
                    'chunk_type': chunk.get('type', 'turn_pair'),
                })
            
            # Upsert (add or update)
            collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
            total_chunks += len(chunks)
            
        except Exception as e:
            print(f"  Error processing {md_file}: {e}")
            continue
        
        if (i + 1) % 100 == 0:
            print(f"  Processed {i + 1}/{len(md_files)} files ({total_chunks} chunks)...")
    
    print(f"\nDone! Stored {total_chunks} chunks from {len(md_files)} files.")
    print(f"Vector DB saved to: {db_path}")
    print(f"Collection: {COLLECTION_NAME}")
    
    return collection


def _parse_frontmatter(content: str) -> dict:
    """Extract YAML frontmatter from markdown content."""
    metadata = {}
    match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if match:
        for line in match.group(1).split('\n'):
            if ':' in line:
                key, _, value = line.partition(':')
                key = key.strip()
                value = value.strip().strip('"')
                metadata[key] = value
    return metadata


def _strip_frontmatter(content: str) -> str:
    """Remove YAML frontmatter from markdown content."""
    return re.sub(r'^---\s*\n.*?\n---\s*\n', '', content, count=1, flags=re.DOTALL)


def _smart_chunk(body: str, metadata: dict) -> list[dict]:
    """
    Split a conversation body into chunks optimized for embedding retrieval.
    
    Strategy:
    - Split by conversation turns (## User / ## Assistant)
    - Group user question + assistant answer as one chunk
    - Split very long chunks at paragraph boundaries
    """
    chunks = []
    
    # Split by headers (## User / ## Assistant)
    sections = re.split(r'\n(?=## (?:User|Assistant)\b)', body)
    
    # Group into turn-pairs: (User question + Assistant answer)
    current_pair = []
    
    for section in sections:
        section = section.strip()
        if not section:
            continue
        
        if section.startswith('## User'):
            # If we have a pending pair, save it
            if current_pair:
                pair_text = '\n\n'.join(current_pair)
                chunks.extend(_split_if_too_long(pair_text, metadata))
                current_pair = []
            current_pair.append(section)
        elif section.startswith('## Assistant'):
            current_pair.append(section)
            # Save the complete turn-pair
            pair_text = '\n\n'.join(current_pair)
            chunks.extend(_split_if_too_long(pair_text, metadata))
            current_pair = []
        else:
            # Title or other content, prepend to context
            if section.startswith('# '):
                # This is the title, skip it (it's in metadata)
                continue
            current_pair.append(section)
    
    # Any remaining
    if current_pair:
        pair_text = '\n\n'.join(current_pair)
        chunks.extend(_split_if_too_long(pair_text, metadata))
    
    return chunks


def _split_if_too_long(text: str, metadata: dict) -> list[dict]:
    """Split text if it exceeds MAX_CHUNK_CHARS, preserving paragraph boundaries."""
    if len(text) <= MAX_CHUNK_CHARS:
        return [{'text': text, 'type': 'turn_pair'}]
    
    # Split at paragraph boundaries
    paragraphs = text.split('\n\n')
    chunks = []
    current = []
    current_len = 0
    
    # Prepend title context to each chunk
    title = metadata.get('title', '')
    prefix = f"[Conversation: {title}]\n\n" if title else ""
    
    for para in paragraphs:
        if current_len + len(para) > MAX_CHUNK_CHARS and current:
            chunk_text = prefix + '\n\n'.join(current)
            chunks.append({'text': chunk_text, 'type': 'long_split'})
            # Keep last paragraph as overlap
            current = [current[-1]] if current else []
            current_len = len(current[0]) if current else 0
        
        current.append(para)
        current_len += len(para) + 2  # +2 for \n\n
    
    if current:
        chunk_text = prefix + '\n\n'.join(current)
        chunks.append({'text': chunk_text, 'type': 'long_split'})
    
    return chunks


# --- Main ---
if __name__ == '__main__':
    data_lake_dir = sys.argv[1] if len(sys.argv) > 1 else 'DataLake'
    vector_db_dir = sys.argv[2] if len(sys.argv) > 2 else 'VectorDB'
    
    print(f"Data Lake: {data_lake_dir}")
    print(f"Vector DB: {vector_db_dir}")
    print(f"Embedding: {EMBEDDING_MODEL}")
    print()
    
    build_vector_db(data_lake_dir, vector_db_dir)
