# Development Logs & Caveats

This log tracks the chronological development, errors, and strategic compromises made during the build of the ChatGPT Data Ingestion Pipeline.

## 2026-03-04: Initial Parsing & File Size Hurdles
*   **The Problem:** The `conversations.json` file is 548MB. Attempting to read it directly into a standard Python string or inspect it via PowerShell `Get-Content` caused memory hangs and PSReadLine buffer overflows.
*   **The Solution:** Wrote a temporary `/tmp/peek_json.py` script to use a depth-counter `{}` to parse only the *first* JSON object from the array without loading the whole tree into memory.
*   **Discovery:** The JSON uses a complex tree-based `mapping` structure (nodes with `parent`/`children` pointers), rather than a simple list of messages. This requires a recursive tree-walking function to extract the true chronological dialogue thread.

## 2026-03-04: The Conda Environment Pollution Incident
*   **The Problem:** I incorrectly assumed the `base` conda environment was safe for installing heavy ML libraries (`torch`, `sentence-transformers`, `chromadb`). This installed ~40 transitive dependencies into the global `base` env (Python 3.8.8).
*   **The Crash:** `chromadb` version `0.5+` relies on telemetry packages (`posthog`) that use Python 3.9+ specific type hinting (`dict[str, ...]`). The codebase crashed because `base` is Python 3.8.8.
*   **The Solution:** 
    1. Audited existing environments and identified `qwen_tune` as a suitable host (Python 3.11, already contained `torch` and CUDA builds).
    2. Explicitly uninstalled the 20+ polluting packages from `base`.
    3. Shifted execution to `conda run -n qwen_tune`.
*   **Lesson Learned:** Project environments must be strictly isolated. Added explicit `requirements.txt` and a Governance checklist block.

## 2026-03-04: Prototype Testing
*   **Data Lake Testing:** Extracted 5 conversations, including mixed English/Chinese data and code snippets. The tree-walking parser successfully stripped out `System` noise and empty `Tool` calls, producing clean Markdown files.
*   **Vector DB Testing:** `all-MiniLM-L6-v2` successfully mapped the 5 prototype files into 46 semantic chunks.
*   **Recall Verification:** Queried `"how do I handle overqualification on my resume?"`. The system successfully recalled the exact chunks from `Antigravity_made_master.md` and `Skill.md_Research_for_Resume.md` where this topic was discussed.

## 2026-03-04: ChatGPT Peer Review of Architecture
*   **Context:** The user submitted our architecture choices (ChromaDB + MiniLM-L6-v2) to a ChatGPT session for adversarial review.
*   **Valid Criticisms:**
    1. The FAISS vs ChromaDB comparison was slightly oversimplified. Corrected: FAISS = raw engine, ChromaDB = engine + storage + metadata. Both valid.
    2. The embedding model, not the Vector DB, determines search quality. This is the single most important architectural insight.
    3. `all-MiniLM-L6-v2` is a speed-first compromise. It's English-optimized and may underperform on the user's mixed English/Chinese history.
*   **Already Covered:** ChatGPT flagged chunking strategy as the #1 failure point. Our `build_vector_db.py` already implements turn-pair chunking (User+Assistant grouped), which is the recommended approach.
*   **Actions Taken:** Updated `architecture.md` to remove marketing tone, added embedding model upgrade path, and documented the multilingual caveat.

## 2026-03-05: Project Restructure for GitHub
*   **Context:** The project was originally built in a flat `reflection/` directory. As it grew, the structure became unwieldy with scripts, docs, trackers, and output all mixed together.
*   **Action:** Restructured into a clean separation:
    - `docs/` — Architecture, strategy, and plan documents (public/reusable)
    - `pipeline/` — Phase I & II scripts (public)
    - `extraction/` — Phase III scripts and Gemini CLI context (public)
    - `tracking/` — Progress trackers, changelogs, AI context (personal dev reference)
    - `data/` — Personal data exports, datalake, vectordb (gitignored)
    - `output/` — Batch facts, prompts, processing batches (gitignored)
*   **Lesson Learned:** Separate reusable engineering from personal data early. The `.gitignore` boundary should match the conceptual boundary.

## 2026-03-05: Phase III Mass Batch Processing Checkpoint
*   **Status:** Batches 001–006 extracted successfully by Antigravity (pilot + calibration).
*   **Quality Validation:** Gemini 2 Flash confirmed as suitable for Level 1 extraction — no hallucination, correct format, accurate fact extraction.
*   **Next Step:** Handoff to Gemini 2 Flash via CLI for mass processing of Batches 007–525.
*   **Docs Updated:** `AI_CONTEXT.md`, `GEMINI_CLI_CONTEXT.md`, `phase3_plan.md` all updated with post-restructure paths.

## 2026-03-05: Era 1 Extraction Complete & V2 Prompt Rollout
*   **Status:** Era 1 (Batches 001–016) successfully extracted, representing the "Battery Scientist" identity phase.
*   **QC & V2 Format:** Conducted a comprehensive QC review of the first 16 batches. Identified that structural consistency was good, but cross-batch narrative context and curiosity density degraded in larger batches.
*   **Action Taken:** Deployed the **V2 Extraction Prompt** into `extraction/batch_extractor.py`. This new format mandates a Narrative Summary block (`> **Summary:**`), a Metadata Table, and strict minimums for the Curiosity Footprint (at least 1 entry per calendar week).
*   **Retroactive Formatting:** Applied the V2 format backward across all 16 Era 1 files to ensure high-quality, uniform data for downstream identity graph synthesis.

## 2026-03-05: Era 3 Scaling Pivot (Macro-Batching)
*   **Context:** After completing Batches 001-046, we reviewed the outputs of the recent Era 3 batches (043-046). These batches covered intense, multi-day technical deep dives into PCA and algorithm plotting.
*   **The Problem:** The daily, granular batching approach failed here. The extraction model struggled to find "personal identity" signals in pure code debugging, and processing 479 remaining daily batches at this signal-to-noise ratio would be inefficient and costly.
*   **The Solution:** Pivoted to **Macro-Batching**. We will aggregate the remaining files (Batches 047-525) into monthly groups (e.g., `2025-04`). 
*   **Smart Truncation:** The user also audibly noted that identity signal in technical prompts lives in the first/last few lines; the middle is dead-weight code. We decided to implement an aggressive middle-truncation for long User messages to further optimize context window usage.

## Known Caveats & Limitations
1.  **Image/File Attachments:** The current parser (`chatgpt_parser.py`) ignores actual binary image data and simply replaces them with a `[Image]` or `[File Attachment]` text stub in the Markdown. If OCR or image context is needed later, the parser will need a multimodal upgrade.
2.  **Multilingual Embeddings:** We are using `all-MiniLM-L6-v2` for embeddings. While excellent for English, its performance on dense Chinese text (which makes up a significant portion of the user's history) might be suboptimal. If Chinese recall is poor during full-scale testing, we may need to switch the embedding model to a multilingual variant (e.g., `paraphrase-multilingual-MiniLM-L12-v2`).
