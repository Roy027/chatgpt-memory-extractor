import os
import json
from collections import Counter
import random

DATALAKE_ROOT = r"d:\Life\ChatGPT\DataLake"
BATCHES_FILE = r"d:\Life\ChatGPT\reflection\processing_batches\organic_batches.json"

def audit_excluded_files():
    # Load included files
    with open(BATCHES_FILE, 'r', encoding='utf-8') as f:
        batches = json.load(f)
    
    included_files = set()
    for batch in batches.values():
        for item in batch:
            included_files.add(item['file'])

    excluded_files = []
    
    for root, _, files in os.walk(DATALAKE_ROOT):
        for file in files:
            if file.endswith(".md"):
                filepath = os.path.join(root, file)
                if filepath not in included_files:
                    excluded_files.append(filepath)

    print(f"Total Excluded Files: {len(excluded_files)}")
    
    if not excluded_files:
        return

    # Analyze excluded files
    size_bins = {"<2KB": 0, "2KB-5KB": 0, "5KB-10KB": 0, ">10KB": 0}
    titles = []
    large_excluded = []
    
    for fp in excluded_files:
        sz = os.path.getsize(fp)
        sz_kb = sz / 1024
        
        if sz_kb < 2:
            size_bins["<2KB"] += 1
        elif sz_kb < 5:
            size_bins["2KB-5KB"] += 1
        elif sz_kb < 10:
            size_bins["5KB-10KB"] += 1
        else:
            size_bins[">10KB"] += 1
            title = os.path.basename(fp)
            large_excluded.append((title, sz_kb))
            
        titles.append(os.path.basename(fp))
        
    print("\nSize Distribution of Excluded Files:")
    for k, v in size_bins.items():
        print(f"  {k}: {v} files ({(v/len(excluded_files))*100:.1f}%)")
        
    print(f"\nThere are {len(large_excluded)} excluded files > 10KB. Here are the top 10 largest:")
    large_excluded.sort(key=lambda x: x[1], reverse=True)
    for title, sz in large_excluded[:10]:
        print(f"  - {title} ({sz:.1f} KB)")
        
    print("\nRandom sample of 20 excluded file titles (to check topics):")
    sample = random.sample(titles, min(20, len(titles)))
    for t in sample:
        print(f"  - {t}")

if __name__ == "__main__":
    audit_excluded_files()
