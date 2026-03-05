"""
Batch Extractor for Phase 3: Identity Graph Generation
Reads organic_batches.json and prepares extraction prompts for Gemini CLI.

Usage:
    python extraction/batch_extractor.py --batch 1
    python extraction/batch_extractor.py --batch 1-10
    python extraction/batch_extractor.py --batch all

This script:
1. Loads the specified batch(es) from organic_batches.json
2. Reads each Track A file in Compressed Mode (User verbatim, Assistant truncated)
3. Formats a self-contained extraction prompt
4. Writes the prompt + content to a file that can be piped directly to Gemini CLI
"""
import os, re, json, argparse, sys

# Resolve paths relative to the project root (parent of extraction/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

BATCHES_FILE = os.path.join(PROJECT_ROOT, "output", "processing_batches", "organic_batches.json")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output", "batch_facts")
DATALAKE_ROOT = os.path.join(PROJECT_ROOT, "data", "datalake")
ASSISTANT_TRUNCATE = 200  # chars to keep from each Assistant response

os.makedirs(OUTPUT_DIR, exist_ok=True)

EXTRACTION_PROMPT = """You are an Identity Extraction Agent for a Digital Twin project.

INPUT: A batch of ChatGPT conversations from {date_range}.
The User's messages are shown VERBATIM. The Assistant's replies are TRUNCATED to 200 chars (marked [TRUNCATED]).

YOUR TASK: Read ONLY the User's messages and extract facts about the PERSON, not about the topics.

EXTRACTION RULES:
1. WHAT they asked reveals their INTERESTS and KNOWLEDGE GAPS
2. HOW they asked reveals their THINKING STYLE and EMOTIONAL STATE
3. WHAT they pushed back on reveals their BELIEFS and VALUES
4. WHAT they repeated across conversations reveals their OBSESSIONS
5. Voice-input messages (long unbroken text) often contain raw, unfiltered personal reflections

ANTI-HALLUCINATION RULE: NEVER force an extraction. If a category has no evidence in this batch, output "None" for that category. Extract ONLY what is organically present.

OUTPUT FORMAT — Produce the following sections IN ORDER:

### STEP 1: Batch Narrative (Required, ≤ 2 sentences)
Begin with a blockquote summary capturing the dominant theme of the entire batch:
> **Summary:** [Concise narrative of what this batch represents about the person]

### STEP 2: Metadata Table (Required)
| Era | Date Range | Signal Type |
|---|---|---|
| [Era Name] | {date_range} | [1-3 word characterization] |

### STEP 3: Structured Fact Sections

## 1. Core Beliefs & Ethics
## 2. Skill Evolution
   RULE: Each bullet must answer "What can this person do NOW that they couldn't do before?"
   Do NOT describe AI behavior. Focus on user capability gained.

## 3. Recurring Challenges (Frictions)
## 4. Communication & Habits

## 5. Deep Personal Moments
   ONLY include: major life events, intense emotional reactions, explicit likes/dislikes.
   DO NOT include: tool preferences (→ Section 4), code quality standards (→ Section 1).
   If no personal events occurred, strictly write: "None recorded in this batch." Do not invent or stretch technical habits into personal moments.

## 6. Curiosity Footprint
   RULE: Extract at minimum 1 entry per full calendar week covered in this batch.
   Format: [YYYY-MM-DD] [Specific Topic] - [Why it was asked]
   Include multilingual titles verbatim when they appear.
   DO NOT list error messages as footprint items unless they reveal a curiosity pattern.

DO NOT summarize what the AI said. DO NOT generate generic observations.
ONLY extract concrete, specific, verifiable facts about the USER.
"""

def compress_conversation(content):
    """Apply Compressed Mode: Keep User messages verbatim, truncate Assistant."""
    lines = content.split('\n')
    output = []
    in_assistant = False
    assistant_chars = 0

    for line in lines:
        if line.startswith('## User'):
            in_assistant = False
            output.append(line)
        elif line.startswith('## Assistant'):
            in_assistant = True
            assistant_chars = 0
            output.append(line)
        elif in_assistant:
            assistant_chars += len(line)
            if assistant_chars <= ASSISTANT_TRUNCATE:
                output.append(line)
            elif assistant_chars - len(line) < ASSISTANT_TRUNCATE:
                # This line crosses the threshold — include partial
                remaining = ASSISTANT_TRUNCATE - (assistant_chars - len(line))
                output.append(line[:remaining] + " [TRUNCATED]")
        else:
            output.append(line)

    return '\n'.join(output)

def process_batch(batch_key, batch_data):
    """Process a single batch: read files, compress, format prompt."""
    hs_files = batch_data.get('high_signal', [])
    ls_files = batch_data.get('low_signal', [])

    # Determine date range
    dates = [f.get('date_str', 'Unknown') for f in hs_files + ls_files if f.get('date_str') != 'Unknown']
    if dates:
        date_range = f"{min(dates)[:10]} to {max(dates)[:10]}"
    else:
        date_range = "Unknown"

    # Build the extraction content
    sections = []
    sections.append(EXTRACTION_PROMPT.format(date_range=date_range))
    sections.append("---\n# TRACK A: HIGH-SIGNAL CONVERSATIONS (Full Content)\n---\n")

    for item in hs_files:
        filepath = item.get('file', '')
        title = item.get('title', 'Unknown')
        reason = item.get('reason', '')
        
        if filepath:
            # Robust path re-rooting: handles stale JSON paths (e.g., missing 'data/')
            if not os.path.exists(filepath):
                match = re.search(r'(\d{4})[\\/](\d{2})[\\/](.+\.md)$', filepath)
                if match:
                    rel_path = os.path.join(match.group(1), match.group(2), match.group(3))
                    filepath = os.path.join(DATALAKE_ROOT, rel_path)

        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                    raw = f.read()
                compressed = compress_conversation(raw)
                sections.append(f"### [{title}] (Signal: {reason})\n")
                sections.append(compressed)
                sections.append("\n---\n")
            except Exception as e:
                sections.append(f"### [{title}] — READ ERROR: {e}\n---\n")
        else:
            sections.append(f"### [{title}] — FILE NOT FOUND: {filepath}\n---\n")

    # Track B: titles only
    if ls_files:
        sections.append("\n---\n# TRACK B: LOW-SIGNAL FILES (Titles Only — Curiosity Footprint)\n---\n")
        for item in ls_files:
            title = item.get('title', 'Unknown')
            sz = item.get('size_kb', '?')
            dt = item.get('date_str', '?')[:10]
            sections.append(f"- [{dt}] ({sz}KB) {title}")

    return '\n'.join(sections)

def main():
    parser = argparse.ArgumentParser(description="Batch Extractor for Phase 3")
    parser.add_argument('--batch', required=True, help="Batch number (e.g., 1), range (e.g., 1-10), or 'all'")
    parser.add_argument('--prompt-only', action='store_true', help="Output the prompt file without extracting (for Gemini CLI)")
    args = parser.parse_args()

    with open(BATCHES_FILE, 'r', encoding='utf-8') as f:
        all_batches = json.load(f)

    # Parse batch argument
    if args.batch == 'all':
        batch_nums = range(1, len(all_batches) + 1)
    elif '-' in args.batch:
        start, end = args.batch.split('-')
        batch_nums = range(int(start), int(end) + 1)
    else:
        batch_nums = [int(args.batch)]

    for num in batch_nums:
        batch_key = f"Batch_{num:03d}"
        if batch_key not in all_batches:
            print(f"WARNING: {batch_key} not found in batches file, skipping.")
            continue

        batch_data = all_batches[batch_key]
        print(f"Processing {batch_key}...")

        content = process_batch(batch_key, batch_data)

        if args.prompt_only:
            # Write prompt file for Gemini CLI consumption
            prompt_dir = os.path.join(OUTPUT_DIR, "prompts")
            os.makedirs(prompt_dir, exist_ok=True)
            prompt_path = os.path.join(prompt_dir, f"{batch_key}_prompt.md")
            with open(prompt_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"  Prompt written to {prompt_path}")
        else:
            # Print to stdout (for piping to Gemini CLI)
            print(content)

    if args.prompt_only:
        print(f"\nDone. Prompt files saved to {os.path.join(OUTPUT_DIR, 'prompts')}")

if __name__ == "__main__":
    main()
