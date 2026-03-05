# ChatGPT Data → Digital Twin: Architecture & Strategy

This document outlines the strategic decisions and structural architecture behind parsing 548MB (4,500+ conversations) of ChatGPT history into a format usable by a Digital Twin.

## Core Problem
Dumping 500MB+ of raw JSON or even chronological Markdown files into an Agent's context window is impossible. We needed a system that is:
1. **Searchable:** The Twin must be able to recall specific memories instantly.
2. **Context-Rich:** We cannot afford "lossy compression" of technical details (code, hyperparameter tuning, analytical debugging).
3. **Lightweight:** The Twin shouldn't read 5,000 words just to figure out when you bought your headphones.

---

## Strategy Evaluation

### Strategy C (Chronological Markdown) — *Rejected as Primary*
*   **The Idea:** Convert JSON to Markdown organized by `YYYY/MM/title.md`.
*   **The Flaw:** Relies on Regex/Grep to search. Agentic searching of file trees is slow and lacks semantic understanding (e.g., searching for "audio issues" won't find a file titled "Bluetooth debug").

### Strategy B (LLM Reflection & Summary) — *Deferred to Phase III*
*   **The Idea:** Use an LLM to read every conversation and output a 3-bullet summary: Topic, Decisions, Facts.
*   **The Flaw:** Disastrous loss of technical depth. Detailed code reviews or complex logical deductions are erased.
*   **The Role:** Relegated to a **Future Compression Layer**.

### Strategy A (Semantic Vector Engine) — *Accepted*
*   **The Idea:** Chunk the text, calculate embeddings (Vector representation of meaning), and store in a Vector Database (ChromaDB).
*   **The Strength:** Allows the Digital Twin to do semantic RAG (Retrieval-Augmented Generation).

---

## The Solution: A+C Hybrid Architecture

We combine the absolute truth of Markdown (C) with the retrieval speed of Vectors (A).

```mermaid
graph TD
    JSON[Raw conversations.json] --> P[Phase 1: Parse & Clean]
    P --> DL[(Data Lake)]
    DL -- Markdown Files --> C[Phase 2: Smart Chunking]
    C -- 500-token chunks --> V[(Vector DB)]
    V -- Semantic K-Nearest --> Q[Phase 3: Query Interface]
    Q -- Document IDs --> DL
    DL -- Full Source Text --> T[Digital Twin]
```

### 1. Data Lake (The Source of Truth)
*   Clean, easily readable Markdown files. No system noise or empty tool calls.
*   Contains YAML frontmatter for programmatic filtering (`date`, `model`, `message_count`).

### 2. Smart Chunking Algorithm
Why not just chunk every 500 words? Because dialogue context breaks.
*   Our custom `build_vector_db.py` groups **Turn-Pairs** together (one User prompt + one Assistant response).
*   This ensures the Vector DB always returns the question *and* the answer as a single unit of thought.
*   Only when an Assistant response exceeds ~750 tokens do we fallback to paragraph-boundary splitting.

### 3. Vector Database (ChromaDB)
*   **Model:** `sentence-transformers/all-MiniLM-L6-v2` (Fast, runs entirely locally on CPU/GPU, no API costs).
*   **Storage:** Persistent local SQLite/Parquet backend.

---

## Core Technology Rationale

### ChromaDB (Vector Database)
FAISS is a raw vector similarity *library* (engine only). ChromaDB is a *database* wrapping the engine with storage + metadata.

| Layer | FAISS | ChromaDB |
|---|---|---|
| Vector Search | ✅ | ✅ (uses hnswlib) |
| Text Storage | ❌ (manual) | ✅ (integrated) |
| Metadata Filter | ❌ | ✅ (`where` clauses) |
| Persistence | Manual `write_index` | Auto (`PersistentClient`) |

We chose ChromaDB for developer UX and integrated metadata filtering, not because FAISS is inferior. For billions of vectors, FAISS would be the better choice.

### Embedding Model: `all-MiniLM-L6-v2` (Phase II Baseline)
*   384-dim vectors, ~80MB model, runs on CPU.
*   **Strength:** Fast, zero-cost, fully local (privacy-preserving).
*   **Weakness:** English-optimized. Performance on dense Chinese text is uncertain.

> [!IMPORTANT]
> The embedding model determines search quality, NOT the Vector DB. The DB is just doing nearest-neighbor math. If recall quality is poor on the full dataset, the upgrade path is:
> 1. `paraphrase-multilingual-MiniLM-L12-v2` (multilingual, 384-dim, moderate speed)
> 2. `bge-large-en-v1.5` (1024-dim, ~1GB, slower but significantly better English recall)

---

## The Future: Phase III - Identity Graphic & Temporal Evolution (The True Brain)
*A common industry mistake is assuming a Vector DB search engine is a Digital Twin. It is not. A Vector DB is a memory retriever. A true Digital Twin is an Identity Model.*

Once the A+C architecture is robust, Phase III will introduce### Phase III: The Identity Layer (In Progress)
The ultimate goal. We extract the subjective human parameters from the objective data lake. Who is this user? What are their core ethics, communication styles, and friction points?

**See [Execution Strategy & Model Matrix](execution_strategy.md) for the detailed execution plan mapping which LLMs (Flash, Pro, Sonnet) and agents (Antigravity, Gemini CLI) run this phase.**

**Level 1: Map (Organic Batches)**e clusters to generate an **Identity Graph**.

**CRITICAL DESIGN REQUIREMENT:** The reflection is *not* a generic summary of what the AI said. It must strictly focus on **Extracting Facts About the User**, mapping their evolution over time. The LLM condensation pass must act as a psychological and intellectual profiler:

**Step 1. Fact & Thought Extraction (The Raw Inputs):**
*   **Thoughts & Ideas:** What concepts are they exploring? What are their original ideas?
*   **Personality & Preferences:** What do they like, dislike, agree with, or heavily emphasize?
*   **Questions & Puzzlings:** What are they struggling to understand?
*   **Learning Progression & Corrections:** What choices did they finalize? What did they correct the AI on?

**Step 2. Identity Graph Construction (The Model):**
Using those extracted facts, build a linked **Identity Graph** covering:
*   **Context Engineering:** Beliefs, values, long-term goals, skills, decision patterns, and biases.
*   **Temporal Evolution:** Tracking how these views and skills change chronologically (e.g., "Roy 2023 vs Roy 2026"). 

When the Digital Twin needs context:
1. It queries the Vector DB *only* to gather raw conversational evidence on a topic.
2. It relies primarily on the **Identity Graph** to understand the user's state of mind, history, and evolving preferences.
3. The Database is just storage. The Identity Model is the Brain.
