import os
import glob
import re

TARGET_DIR = r"d:\Life\ChatGPT\DataLake\2025\11"
OUTPUT_FILE = r"d:\Life\ChatGPT\reflection\2025_11_pilot_dump.txt"

# Keywords that bypass size checks
GOLDEN_KEYWORDS = ["ADHD", "Career", "Philosophy", "Decision", "Strategy", "Thoughts", "Reflection", "Mindset", "Offer", "Evaluation", "Psychology"]
GOLDEN_REGEX = re.compile(r'(?i)(' + '|'.join(GOLDEN_KEYWORDS) + r')')

files = glob.glob(os.path.join(TARGET_DIR, "*.md"))

deep_dive_files = []

def parse_metadata(content):
    meta = {}
    m = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, _, v = line.partition(':')
                meta[k.strip()] = v.strip().strip('"')
    return meta

for f in files:
    try:
        with open(f, 'r', encoding='utf-8', errors='replace') as infile:
            content = infile.read()
    except Exception:
        continue

    sz = os.path.getsize(f)
    meta = parse_metadata(content)
    title = meta.get('title', os.path.basename(f))
    msg_count = int(meta.get('message_count', '0'))

    is_high_signal = False
    reason = ""

    # Exclude obvious noise/fiction
    NOISE_KEYWORDS = ["王思宇", "官场", "沉沦", "后宫", "小说", "双修", "性关系", "章节", "色戒", "官道之色戒"]
    NOISE_REGEX = re.compile(r'(?i)(' + '|'.join(NOISE_KEYWORDS) + r')')

    if NOISE_REGEX.search(title) or (msg_count > 50 and NOISE_REGEX.search(content[:2000])):
        continue # Skip entirely

    if GOLDEN_REGEX.search(title) or GOLDEN_REGEX.search(content[:1500]):
        is_high_signal = True
        reason = "Golden Keyword Match"
    elif sz > 20000 and msg_count > 15: # Above 20KB and meaningful dialogue length
        # Check if it looks like a deep career/psychology chat
        if "layoff" in content.lower() or "career" in content.lower() or "offer" in content.lower() or "adhd" in content.lower() or "my life" in content.lower():
            is_high_signal = True
            reason = f"Deep Dive Career/Life (Size: {sz//1024}KB, {msg_count} msgs)"

    if is_high_signal:
        deep_dive_files.append((f, title, reason, content))

# Sort by message count rather than raw size (since size favors giant copy-pastes)
deep_dive_files.sort(key=lambda x: int(parse_metadata(x[3]).get('message_count', '0')), reverse=True)

# Dump the top 10 most promising files for the agent to read
with open(OUTPUT_FILE, 'w', encoding='utf-8') as out:
    out.write(f"=== 2025/11 PILOT DUMP (Top {min(15, len(deep_dive_files))} high-signal files) ===\n\n")
    for f, title, reason, content in deep_dive_files[:15]:
        out.write(f"\n\n{'='*80}\n")
        out.write(f"FILE: {os.path.basename(f)}\n")
        out.write(f"TITLE: {title}\n")
        out.write(f"REASON: {reason}\n")
        out.write(f"{'='*80}\n\n")
        out.write(content)

print(f"Found {len(deep_dive_files)} high-signal files out of {len(files)}.")
print(f"Dumped top 15 to {OUTPUT_FILE}")
