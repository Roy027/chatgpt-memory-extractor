# Gemini CLI: Phase 3 Identity Extraction — Handoff Context

> **READ THIS FIRST.** This document provides all the context needed for Gemini CLI to continue the Phase 3 Identity Graph extraction from where Antigravity left off.

## What You Are Doing

You are extracting an **Identity Graph** from a ChatGPT DataLake (4,585 conversations). The goal is to build a psychological and intellectual profile of the user — not to summarize what the AI said, but to capture **facts about the human**.

## How the Pipeline Works

1. A pre-filter script has already scored and sorted all 4,585 files into **525 Organic Batches**.
2. Each batch contains:
   - **Track A (High-Signal):** Full conversation content in Compressed Mode (User messages verbatim, Assistant replies truncated to 200 chars).
   - **Track B (Low-Signal):** File titles only — for mapping daily curiosities.
3. Your job: process **one batch at a time**, extract identity facts, and write the output.

## How to Run a Batch

```bash
# Generate the prompt file for a specific batch
python extraction/batch_extractor.py --batch 7 --prompt-only

# This creates: output/batch_facts/prompts/Batch_007_prompt.md
# Feed this file to Gemini CLI:
cat output/batch_facts/prompts/Batch_007_prompt.md | gemini

# Save the output:
# Copy Gemini's response into output/batch_facts/Batch_007_facts.md
```

## Where Antigravity Stopped

Check `tracking/phase3_tracker.md` — it will show which batches have been completed. **Start from the first uncompleted batch.**

As of 2026-03-05: Batches 001–006 are complete. Start from Batch 007.

## Extraction Quality Rules

1. **ANTI-HALLUCINATION:** If a batch has no evidence for a category, output "None". Do NOT fabricate.
2. **USER-FOCUSED:** Extract facts about the human, not summaries of AI responses.
3. **CONCRETE:** "User prefers offline solutions" > "User has strong technical opinions".
4. **CHRONOLOGICAL:** Note dates when possible — the Identity Graph must capture temporal evolution.

## Output Format

Save each batch's extraction to `output/batch_facts/Batch_XXX_facts.md` using this structure:

```markdown
# Batch XXX Facts [{date_range}]

## 1. Core Beliefs & Ethics
- (fact or "None")

## 2. Skill Evolution
- (fact)

## 3. Recurring Challenges (Frictions)
- (fact or "None")

## 4. Communication & Habits
- (fact or "None")

## 5. Deep Personal Reflections (Likes/Dislikes)
- (fact or "None")

## 6. Curiosity Footprint
- [date] Topic from title
- [date] Topic from title
```

## Key Project Files

| File | Purpose |
|------|---------|
| `docs/phase3_plan.md` | Full architecture document |
| `tracking/phase3_tracker.md` | Progress tracker (check this first) |
| `tracking/phase3_changelog.md` | Design decision history |
| `output/processing_batches/organic_batches.json` | All 525 batch definitions |
| `extraction/batch_extractor.py` | Script to generate prompt files |
| `docs/execution_strategy.md` | Model selection rationale |
