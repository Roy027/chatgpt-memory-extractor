from __future__ import annotations

"""
Query the ChatGPT Memory Vector DB.
Phase 4: Semantic search CLI for the Digital Twin.

Usage:
    python query_memory.py "What did I discuss about Bluetooth?"
    python query_memory.py "resume tailoring strategy" --top_k 5
"""

import sys
import argparse
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions


EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "chatgpt_memory"


def query_memory(
    query: str,
    vector_db_dir: str = "VectorDB",
    data_lake_dir: str = "DataLake",
    top_k: int = 5,
    show_full: bool = False,
):
    """
    Semantic search over the ChatGPT memory.
    Returns top-k most relevant conversation chunks.
    """
    # Initialize ChromaDB
    db_path = str(Path(vector_db_dir).resolve())
    client = chromadb.PersistentClient(path=db_path)
    
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )
    
    collection = client.get_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
    )
    
    print(f"Querying {collection.count()} chunks...")
    print(f"Query: \"{query}\"")
    print(f"Top-K: {top_k}")
    print("=" * 70)
    
    # Perform semantic search
    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    
    docs = results['documents'][0]
    metas = results['metadatas'][0]
    dists = results['distances'][0]
    
    for i, (doc, meta, dist) in enumerate(zip(docs, metas, dists)):
        similarity = 1 - dist  # cosine distance -> similarity
        title = meta.get('title', 'Unknown')
        date = meta.get('date', '')
        source = meta.get('source_file', '')
        chunk_idx = meta.get('chunk_index', 0)
        total_chunks = meta.get('total_chunks', 1)
        
        print(f"\n{'─' * 70}")
        print(f"  Result #{i+1}  |  Similarity: {similarity:.3f}")
        print(f"  Title: {title}")
        print(f"  Date:  {date}")
        print(f"  Source: {source}  (chunk {chunk_idx+1}/{total_chunks})")
        print(f"{'─' * 70}")
        
        if show_full:
            print(doc)
        else:
            # Show first 500 chars
            preview = doc[:500]
            if len(doc) > 500:
                preview += f"\n  ... [{len(doc) - 500} more chars]"
            print(preview)
    
    print(f"\n{'=' * 70}")
    
    # Also show which source files to read for full context
    print("\nFull context available in Data Lake files:")
    seen = set()
    for meta in metas:
        source = meta.get('source_file', '')
        if source and source not in seen:
            seen.add(source)
            full_path = Path(data_lake_dir) / source
            print(f"  → {full_path}")
    
    return results


# --- Main ---
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Query ChatGPT Memory")
    parser.add_argument("query", help="Semantic search query")
    parser.add_argument("--db", default="VectorDB", help="Vector DB directory")
    parser.add_argument("--lake", default="DataLake", help="Data Lake directory")
    parser.add_argument("--top_k", type=int, default=5, help="Number of results")
    parser.add_argument("--full", action="store_true", help="Show full chunk text")
    
    args = parser.parse_args()
    
    query_memory(
        query=args.query,
        vector_db_dir=args.db,
        data_lake_dir=args.lake,
        top_k=args.top_k,
        show_full=args.full,
    )
