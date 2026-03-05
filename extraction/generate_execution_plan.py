import os
import glob
import re
import json
from datetime import datetime
from tqdm import tqdm

# Resolve paths relative to the project root (parent of extraction/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

DATALAKE_ROOT = os.path.join(PROJECT_ROOT, "data", "datalake")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output", "processing_batches")

os.makedirs(OUTPUT_DIR, exist_ok=True)

GOLDEN_KEYWORDS = ["ADHD", "Career", "Philosophy", "Decision", "Strategy", "Thoughts", "Reflection", "Mindset", "Offer", "Evaluation", "Psychology", "Life", "Interview"]
GOLDEN_REGEX = re.compile(r'(?i)(' + '|'.join(GOLDEN_KEYWORDS) + r')')
AESTHETIC_KEYWORDS = ["王思宇", "官场", "沉沦", "后宫", "小说", "双修", "性关系", "章节", "色戒", "官道之色戒"]
AESTHETIC_REGEX = re.compile(r'(?i)(' + '|'.join(AESTHETIC_KEYWORDS) + r')')

def parse_metadata(content):
    meta = {}
    m = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, _, v = line.partition(':')
                meta[k.strip()] = v.strip().strip('"')
    return meta

def analyze_file_content(content):
    search_content = content[:10000]
    user_blocks = re.findall(r'## User\n\*.*?\*\n\n(.*?)(?=\n## Assistant|\Z)', search_content, re.DOTALL)
    is_voice = False
    for block in user_blocks:
        lines = block.strip().split('\n')
        for line in lines:
            if len(line) > 300 and "```" not in line and not line.startswith('>'):
                is_voice = True
                break
        if is_voice:
            break
    return is_voice

def score_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as infile:
            content = infile.read()
    except Exception:
        return 0, 0, "Read Error", datetime.max

    sz = os.path.getsize(filepath)
    if sz < 1000:
        return 0, 0, "Too Small (<1KB)", datetime.max

    meta = parse_metadata(content)
    title = meta.get('title', os.path.basename(filepath))
    date_str = meta.get('date', '')
    
    # Try to parse date for chronological sorting
    file_date = datetime.max
    if date_str:
        try:
            # typical format: 2023-11-17T23:53:09.728223
            file_date = datetime.fromisoformat(date_str.split('.')[0])
        except ValueError:
            pass

    header_slice = content[:5000]
    is_voice = analyze_file_content(content)
    
    points = 0
    tier = 0
    reasons = []

    if AESTHETIC_REGEX.search(title) or AESTHETIC_REGEX.search(header_slice):
        points += 1
        tier = 3
        reasons.append("Aesthetic/Hobby Profile")
    
    if GOLDEN_REGEX.search(title) or GOLDEN_REGEX.search(header_slice):
        points += 5
        tier = max(tier, 2)
        reasons.append("Golden Keyword")
        
    if is_voice:
        points += 10
        tier = max(tier, 1)
        reasons.append("Voice Input Detected")
        
    # Safety Net: Ensure massive technical/coding files are not dropped
    if sz > 15000: # >15KB
        points += 3
        tier = max(tier, 2)
        reasons.append("Large File Backup (>15KB)")
        
    if points > 0:
        return tier, points, " | ".join(reasons), file_date
    else:
        return 0, 0, "No Signal", file_date

def build_organic_batches():
    all_files = []
    for root, _, files in os.walk(DATALAKE_ROOT):
        for file in files:
            if file.endswith(".md"):
                all_files.append(os.path.join(root, file))
                
    print(f"Total files found in DataLake: {len(all_files)}")
    
    all_scored_files = []
    
    for filepath in tqdm(all_files, desc="Profiling DataLake"):
        tier, score, reason, file_date = score_file(filepath)
        sz_kb = os.path.getsize(filepath) // 1024
        all_scored_files.append({
            "file": filepath,
            "title": os.path.basename(filepath),
            "score": score,
            "reason": reason,
            "size_kb": sz_kb,
            "tier": tier,
            "date": file_date
        })

    # Sort files chronologically
    all_scored_files.sort(key=lambda x: x['date'])

    # Organic Batching Parameters (Driven by High-Signal Volume)
    MAX_BATCH_SIZE_KB = 200  # Target ~200KB per batch for context window safety
    MAX_HS_FILES_PER_BATCH = 25 # Prevent too many high-signal files
    
    batches = []
    current_hs = []
    current_ls = []
    current_size = 0
    
    for f in all_scored_files:
        if f['tier'] > 0:
            if current_size + f['size_kb'] > MAX_BATCH_SIZE_KB or len(current_hs) >= MAX_HS_FILES_PER_BATCH:
                if current_hs or current_ls:
                    batches.append({"high_signal": current_hs, "low_signal": current_ls})
                current_hs = [f]
                current_ls = []
                current_size = f['size_kb']
            else:
                current_hs.append(f)
                current_size += f['size_kb']
        else:
            # Low signal file, just attach to the local time window (minimal payload)
            # Remove full filepath and keep just what's needed to extract "topics/curiosities"
            current_ls.append({
                "title": f['title'],
                "size_kb": f['size_kb'],
                "date": f['date']
            })
            
    if current_hs or current_ls:
        batches.append({"high_signal": current_hs, "low_signal": current_ls})

    # Save structural overview
    summary_path = os.path.join(OUTPUT_DIR, "organic_batches_summary.md")
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("# Organic DataLake Batches (Chronological Tracks)\n\n")
        f.write(f"Total Files Processed: {len(all_scored_files)}\n")
        f.write(f"Total Batches Generated: {len(batches)}\n\n")
        f.write("> **Dual-Track Approach:** Each batch contains `High Signal` files for deep extraction and `Low Signal` files (titles only) for mapping the user's daily curiosities and operational footprint.\n\n")
        
        for i, batch in enumerate(batches, 1):
            all_dates = [x['date'] for x in batch['high_signal'] + batch['low_signal'] if x['date'] != datetime.max]
            start_date = min(all_dates).strftime('%Y-%m-%d') if all_dates else "Unknown"
            end_date = max(all_dates).strftime('%Y-%m-%d') if all_dates else "Unknown"
            
            hs_size = sum(x['size_kb'] for x in batch['high_signal'])
            ls_size = sum(x['size_kb'] for x in batch['low_signal'])
            
            f.write(f"## Batch {i:03d} [{start_date} to {end_date}]\n")
            f.write(f"- High-Signal Payload: {len(batch['high_signal'])} files ({hs_size} KB)\n")
            f.write(f"- Low-Signal Footprint: {len(batch['low_signal'])} files ({ls_size} KB)\n")
            f.write("- **Deep-Dive Files:**\n")
            for item in batch['high_signal']:
                dt_str = item['date'].strftime('%Y-%m-%d') if item['date'] != datetime.max else '?'
                f.write(f"  - ({item['size_kb']}KB) [{dt_str}] {item['title']} - {item['reason']}\n")
            f.write("\n")

    # Save detailed JSON for the Agent to consume
    batch_dict = {}
    for i, batch in enumerate(batches, 1):
        for b in batch['high_signal'] + batch['low_signal']:
            if 'date' in b:
                b['date_str'] = b['date'].isoformat() if b['date'] != datetime.max else "Unknown"
                del b['date']
        batch_dict[f"Batch_{i:03d}"] = batch

    with open(os.path.join(OUTPUT_DIR, "organic_batches.json"), 'w', encoding='utf-8') as f:
        json.dump(batch_dict, f, indent=2, ensure_ascii=False)

    print(f"\nGenerated {len(batches)} dual-track organic batches. Saved to {OUTPUT_DIR}")

if __name__ == "__main__":
    build_organic_batches()
