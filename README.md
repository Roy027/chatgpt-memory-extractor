# ChatGPT Memory Extractor

A Python pipeline that transforms massive ChatGPT data exports into a structured Markdown Data Lake and semantic Vector Database. It extracts a persistent memory and identity graph from your conversation history.

## What This Project Does

1. **Phase I: Data Lake** — Converts raw ChatGPT JSON exports into a structured Markdown Data Lake (one `.md` file per conversation, with metadata headers).
2. **Phase II: Vector Database** — Builds a ChromaDB semantic search engine over the Data Lake, enabling natural-language memory retrieval.
3. **Phase III: Identity Graph** — Extracts an Identity Graph (beliefs, skills, habits, communication style) from the Data Lake using a Map-Reduce extraction pipeline.

## Project Structure

```
ChatGPT-Digital-Twin/
├── docs/                  # Architecture, design decisions, execution strategy
├── pipeline/              # Phase I & II scripts (parser, builder, query engine)
├── extraction/            # Phase III scripts (batch extractor, profiler, planner)
├── tracking/              # Progress trackers, changelogs, AI context files
├── examples/              # Anonymized sample outputs for reference
├── data/                  # [GITIGNORED] Personal data
│   ├── exports/YYYYMMDD/  #   Raw ChatGPT exports (versioned by export date)
│   ├── datalake/          #   Processed Markdown Data Lake
│   └── vectordb/          #   ChromaDB vector store
└── output/                # [GITIGNORED] Extraction results (batch facts, prompts)
```

## Quick Start

### Prerequisites
- Python 3.10+ with a dedicated conda environment
- ChromaDB, sentence-transformers, tqdm

### Phase I: Build the Data Lake
```bash
python pipeline/build_data_lake.py --source data/exports/20260221/conversations.json --output data/datalake/
```

### Phase II: Build the Vector Database
```bash
python pipeline/build_vector_db.py
```

### Phase III: Extract Identity Facts
```bash
# Generate a prompt file for a specific batch
python extraction/batch_extractor.py --batch 1 --prompt-only

# Process all batches (for Gemini CLI)
python extraction/batch_extractor.py --batch 1-525 --prompt-only
```

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full technical design, including the A+C Hybrid Strategy (Data Lake + Vector Engine) and the Identity Layer extraction pipeline.

## Model Selection

This project uses a multi-model strategy optimized for cost and quality:

| Task | Model | Rationale |
|------|-------|-----------|
| Level 1 Extraction (Map) | Gemini 2 Flash | Fast, cheap, well-bounded reading task |
| Level 2 Synthesis (Reduce) | Gemini 3.1 Pro | Large context window, strong narrative synthesis |
| Level 3 Identity Graph | Claude Opus 4.6 | Highest reasoning for psychological framing |

See [docs/execution_strategy.md](docs/execution_strategy.md) for details.

## Privacy

All personal data is stored in `data/` and `output/`, which are fully `.gitignored`. No personal information is committed to the repository. The pipeline is designed for 100% local execution.

## License

MIT
