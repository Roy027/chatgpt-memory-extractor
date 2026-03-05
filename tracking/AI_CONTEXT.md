# AI Context & Project Status (Digital Twin Pipeline)

**Current Agentic Directive:** You are Antigravity, assisting the user in building the "ChatGPT Data → Digital Twin" ingestion pipeline. 

This document serves as the permanent memory anchor for this specific project. If you are reading this in a *new* conversation session, align yourself immediately to the architecture and status described here.

## Project Goal
Process a massive `conversations.json` export (4,595 conversations, Feb 2023 - Feb 2026, 548MB) into a **Lightweight, Searchable, Context-Rich Memory** for the user's Digital Twin.

## Core Architecture (A+C Hybrid Strategy)
1. **Data Lake (Source of Truth):** Cleaned Markdown files with YAML frontmatter (`pipeline/build_data_lake.py`).
2. **Retrieval Engine (Vector DB):** Semantic chunking by "Turn-Pairs" (User + Assistant), embedded using `sentence-transformers/all-MiniLM-L6-v2` into ChromaDB (`pipeline/build_vector_db.py`).
3. **Identity Layer (Phase III - IN PROGRESS):** Dual-Track Map-Reduce extraction from the Data Lake into an Identity Graph. See `docs/phase3_plan.md` for full architecture.

## Current Environment & Execution
*   **Environment:** We strictly use the `qwen_tune` conda environment (`conda activate qwen_tune`).
*   **Base Cleanup:** DO NOT install ML packages (`chromadb`, `torch`, `sentence-transformers`) into the global `base` env; it is Python 3.8 and will break on telemetry dependencies.
*   **Execution Location:** Always run scripts from the project root (`d:\Life\ChatGPT`) using `conda run -n qwen_tune python pipeline/...`.

## Current Status (as of 2026-03-05)
*   **Phase I (Data Lake):** ✅ COMPLETED. 4,585 Markdown files generated in `data/datalake/`.
*   **Phase II (Vector DB):** ✅ COMPLETED. 14,489 semantic chunks embedded in `data/vectordb/`.
*   **Phase III (Identity Graph):** 🔄 IN PROGRESS. 
    *   Pilot extraction complete for 2025/11.
    *   Dual-Track Organic Batching system built (525 batches).
    *   Era 1 (Batches 001–016) fully extracted and QC-verified using V2 format.
    *   Mass batch processing (017–525) via Gemini 2 Flash is the next step.
    *   See `tracking/phase3_tracker.md` for progress.
    *   See `tracking/phase3_changelog.md` for design decision history.

## Key Documents (Read Order for New Sessions)
1. `README.md` (project root) — Bird's-eye overview
2. `docs/architecture.md` — System design rationale
3. `docs/phase3_plan.md` — Current extraction strategy
4. `tracking/phase3_tracker.md` — Where we left off
5. `tracking/phase3_changelog.md` — Why we made specific decisions
6. `extraction/GEMINI_CLI_CONTEXT.md` — Gemini CLI handoff context
