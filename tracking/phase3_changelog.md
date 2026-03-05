# Phase 3 Changelog: Design Decisions & Pivots

This document records the chronological history of design decisions made during the Phase 3 Identity Graph extraction. It is the authoritative source for understanding *why* the system works the way it does.

---

## 2026-03-05: Session 1 — From Plan to Organic Batching

### Decision 1: Map-Reduce Architecture
- **Context:** Need to extract an Identity Graph from 4,500+ files (~500MB). Impossible to fit in a single context window.
- **Decision:** Adopted a 3-level Map-Reduce: Level 1 (batch-level facts) → Level 2 (yearly trends) → Level 3 (final identity graph).
- **Rationale:** Parallels distributed computing. Each level compresses information, allowing the final synthesis to work from manageable summaries.

### Decision 2: Pilot Run Target (2025/11)
- **Context:** Needed a representative month for calibration.
- **Initial Attempt:** 2023/11 (too sparse, only 60 files of mostly battery science).
- **Final Target:** 2025/11 (358 files, 9.6MB, dense career crisis period).
- **Lesson:** Pilot must target a period with known high-signal content.

### Decision 3: Pre-Filter Script with Voice-Input Heuristic
- **Context:** 2025/11 had 358 files — too many for a raw dump. Needed smart filtering.
- **Key Insight:** Long, unbroken paragraphs under `## User` headers (>300 chars without line breaks) are almost always voice-to-text dictations. These contain the richest personal reflections.
- **Implementation:** `prepare_pilot_2025.py` (later superseded by `generate_execution_plan.py`).

### Decision 4: Monthly → Weekly → Organic Batching
- **Problem:** Fixed monthly/weekly time boundaries are rigid. A quiet month wastes a batch; a busy day overflows one.
- **Pivot 1:** Monthly batching → too coarse.
- **Pivot 2:** Weekly sub-batching for dense months → still artificial boundaries.
- **Final Design:** **Organic Volume-Based Batching** — files sorted chronologically, grouped until hitting ~200KB or 25 files. This naturally adapts: quiet periods span months in one batch; busy days get their own batch.

### Decision 5: Dual-Track Processing
- **Problem:** The pre-filter dropped ~2,600 "low signal" files. User correctly identified that these small files represent the ambient daily curiosity footprint (what the user Googles, translates, debugs) — critical for modeling personality.
- **Solution:** Each batch now has two tracks:
  - **Track A (High-Signal):** Full content read for deep identity extraction.
  - **Track B (Low-Signal):** Titles only — lightweight mapping of daily curiosities and operational habits.
- **Result:** Zero files dropped. All 4,585 conversations are assigned to a batch.

### Decision 6: 15KB Safety Net
- **Problem:** Audit showed 1,057 files >10KB were being dropped because they lacked career/psychology keywords. These were deep technical debugging sessions (478KB model fitting, 463KB optimizer tuning).
- **Fix:** Any file >15KB is automatically included as Tier 2 (High-Signal), regardless of keyword matches.
- **Rationale:** File size is a strong proxy for depth of engagement. Nobody writes 100KB of text on a trivial query.

### Decision 7: Project Reorganization Before Execution
- **Problem:** After 5+ design pivots in a single session, the project had orphaned scripts, stale trackers, and no changelog.
- **Decision:** Pause extraction. Clean up files, rewrite docs, and create this changelog before proceeding.

---

### Decision 8: Title Keyword Profiling — Deferred
- **Context:** Full profiling of all 4,584 titles revealed that 74% (3,385 files) are uncategorized by the current Golden Keywords. The keyword list misses Chinese-language titles and generic technical titles entirely.
- **Decision:** Defer keyword improvement. Instead, treat the full title timeline as a **standalone research artifact** for later analysis of the user's topic evolution over time.
- **Future Objective:** Build an NLP-based topic classifier (possibly using the Vector DB embeddings) to replace the brittle regex keywords. For now, structural heuristics (voice-input + file size) are the primary signal.
- **Artifact:** `reflection/full_title_profiling_report.md`

### Decision 9: Extraction Algorithm Review Checkpoint
- **Context:** Before starting batch extraction, user requested a full transparency review of the extraction pipeline to ensure no valuable information is lost at any stage.
- **Decision:** Document the complete pipeline (scoring → batching → reading → prompt → extraction → output) with explicit "loss points" identified at each stage. User must approve before we begin Batch 001.

### Decision 10: Track B Handling (Titles Only)
- **Context:** Deciding whether to keep first 200 chars of User messages in low-signal files to catch hidden gems.
- **Decision:** Keep Track B as **Titles Only**.
- **Rationale:** The risk of dropping a hidden gem is outweighed by the risk of flooding the context window with 2,600 trivial "fix this code" snippets. We only extract what is organically present.

### Decision 11: Assistant Text Handling (Compressed Mode)
- **Context:** The Assistant generates 80%+ of the text in the DataLake. Full reads would drown the User's voice.
- **Decision:** **Compressed Mode.** The extraction agent will read User messages verbatim, but all Assistant responses will be truncated to the first 200 chars.
- **Rationale:** Preserves the interaction context while maximizing the token focus on the User's identity signals.

### Decision 12: Anti-Hallucination Extraction Prompt
- **Context:** User identified a major risk: If a batch is 100% Job Descriptions, an agent instructed to look for "Deep Personal Reflections" might hallucinate or force-fit rubbish to satisfy the prompt.
- **Decision:** The extraction prompt includes a **Strict Anti-Hallucination Rule**. The agent must output "None" for empty categories. It extracts organically present traits (ethics, habits, likes/dislikes) rather than fabricating insights to fill a template.

---

## 2026-03-05: Session 2 — Scaling Era 3

### Decision 13: Macro-Batching (Monthly Windows)
- **Context:** Era 3 (Batches 035-046) contained intense iterative coding loops (PCA algorithms). Processing these day-by-day (granular batches) yielded extremely low "identity signal" while burning massive token limits.
- **Decision:** Shift from Granular Batching (Days) to **Macro-Batching (Months)** for the remaining 479 batches.
- **Rationale:** Identity shifts happen over weeks/months, not hours. Aggregating by month gives the extraction model enough context to detect actual behavioral trends rather than isolating daily debugging noise. Condenses 479 runs into ~12 runs.

### Decision 14: User Message Truncation (Smart Compression)
- **Context:** The User noticed that even within User messages, the identity signal is clustered at the very beginning (stating the goal) or the very end (posing the question). The middle is usually a giant block of pasted code or tracebacks.
- **Decision:** Updated the `compress_conversation` parser.
  - If a User message has *few* line breaks (e.g., voice dictation), keep 100%.
  - If a User message has *many* line breaks (>15 lines), keep the first 5 lines and last 5 lines, completely truncating the middle block.
- **Rationale:** Drastically cuts down on token noise while perfectly preserving the user's personal context and intent.

---

## Open Questions for Future Sessions
- [ ] Should the 15KB threshold be tuned after examining a few batches?
- [ ] Should Track B (titles) be expanded to include first User message (first 200 chars)?
- [ ] What is the optimal extraction prompt template for the Agent?
- [ ] Build NLP-based title classifier to replace regex Golden Keywords?
