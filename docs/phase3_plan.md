# Phase 3: Identity Graph Generation Pipeline

## 1. Objective
Systematically extract an "Identity Graph" from the Markdown DataLake (4500+ conversations, 500MB+) to serve as the core memory, personality, and contextual brain for the Digital Twin. 

**Execution Principle:** This process will be executed incrementally by the Agent (Antigravity) natively via prompts and local file reads. No external API scripts are used, ensuring zero extra token costs and allowing manual steering and course correction at any stage.

## 2. Directory Structure (Map-Reduce Architecture)
All Phase 3 operations are organized across `docs/` (plans), `tracking/` (trackers), `extraction/` (scripts), and `output/` (gitignored results).

```text
ChatGPT/
├── docs/
│   ├── phase3_plan.md                <-- This document (Architecture & Process)
│   └── execution_strategy.md         <-- Model selection & agent roles
├── tracking/
│   ├── phase3_tracker.md             <-- Execution state tracking & checklist
│   └── phase3_changelog.md           <-- Chronological design decisions & rationale
├── extraction/
│   ├── batch_extractor.py            <-- Prompt generator for Gemini CLI
│   ├── generate_execution_plan.py    <-- Organic batch generator script
│   └── GEMINI_CLI_CONTEXT.md         <-- Handoff context for Gemini CLI
└── output/                           [GITIGNORED]
    ├── processing_batches/           <-- Generated batch definitions (JSON + summary)
    ├── batch_facts/                  <-- Map Phase: Raw facts extracted per batch
    ├── batch_prompts/                <-- Generated prompt files for Gemini CLI
    └── (future) Level_2, Level_3     <-- Reduce phases
```

## 3. Extraction Dimensions & Anti-Hallucination Rules

When the Agent processes each batch of Markdown files, it extracts structured facts using the **V2 Extraction Prompt Format**, which mandates a Narrative Summary block and Metadata Table before diving into the detailed dimensions.

> **CRITICAL ANTI-HALLUCINATION RULE:** The Agent must NEVER force an extraction. If a batch consists entirely of Job Descriptions, the "Deep Personal Moments" or "Ethics" category will likely be irrelevant. In such cases, the agent must simply output "None". It must extract organically what is present in the text rather than fabricating insights to fill a template.

### Target Dimensions:
1. **Core Beliefs & Ethics**: Hardcoded principles, moral stances, project philosophies, or absolute preferences (e.g., "Prefers local/offline solutions", "Values transparency").
2. **Skill Evolution**: Technologies learned, frameworks adopted or discarded, architectural maturity. Focus strictly on *new capabilities gained by the user*.
3. **Recurring Challenges (Frictions)**: Systemic bottlenecks, repetitive bugs faced, or cognitive load points.
4. **Communication & Habits**: How the user instructs AI, thought processes, layout preferences, and daily operational routines.
5. **Deep Personal Moments**: Rare but critical insights into life philosophy, intense emotional reactions, and major life decisions. *Priority: High, but strictly restricted to genuine personal events, not tool preferences.*
6. **Curiosity Footprint**: A mapping of daily topics based on Track B metadata files. *Must extract at least 1 entry per full calendar week covered in the batch.*

## 4. Execution Workflow (Agent-Driven)

*   **Step 1: Pilot Run (Calibration)**
    *   Agent selects a single month (e.g., `DataLake/2025/11/`).
    *   Agent reads files and generates `Level_1_Monthly_Facts/2025_11_facts.md`.
    *   *Action:* User reviews the pilot extraction. If the granularity/focus is correct, proceed. If not, refine the Dimensions in this Plan.
*   **Step 2: Dual-Track Map Processing (Organic & Macro Batches)**
    *   Files were initially grouped into chronologically sorted "Organic Batches" (capped at ~200KB or 25 high-signal files). For later eras (e.g., post-Batch 046), to avoid granular noise, these are aggregated into **Macro-Batches** (monthly time windows).
    *   **Track A (High-Signal Data):** Files prioritized by keywords and structural density. The Agent reads these in **Smart Compressed Mode**:
        *   Assistant replies are truncated to 200 chars.
        *   User messages with excessive line breaks (>15 lines) have their middle sections truncated, keeping only the first 5 and last 5 lines to preserve intent while dropping pasted code blocks.
        *   User voice inputs (long unbroken text) are kept verbatim.
    *   **Track B (Low-Signal / Curiosity Footprint):** The remaining files. The Agent reads *strictly the metadata/titles* to map the user's daily curiosities, hobbies, and operational footprint.
    *   *Agent Action:* Process batch definitions. Output combined extracted facts and curiosity timelines to `Level_1_Batch_Facts/`.
*   **Step 3: Yearly Trends (Reduce 1)**
    *   Once mapping is complete, Agent reads all Batch fact sheets and generates `Level_2_Yearly_Trends/YYYY_trends.md`.
*   **Step 4: Final Synthesis (Reduce 2)**
    *   Agent reads all Yearly Trends and synthesizes `Level_3_Identity_Graph.md`, the ultimate unified context payload for the Digital Twin.
