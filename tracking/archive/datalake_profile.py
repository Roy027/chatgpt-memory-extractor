"""
DataLake Profiling Script
Gathers: file counts, sizes, titles, message counts, models per month.
Outputs a JSON summary for analysis.
"""
import os
import re
import json
from pathlib import Path
from collections import defaultdict

DATALAKE = Path(r"d:\Life\ChatGPT\DataLake")

def parse_frontmatter(content: str) -> dict:
    meta = {}
    m = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, _, v = line.partition(':')
                meta[k.strip()] = v.strip().strip('"')
    return meta

results = {
    "monthly_stats": {},
    "total_files": 0,
    "total_bytes": 0,
    "titles_sample": {},
    "model_distribution": defaultdict(int),
    "size_buckets": {"<5KB": 0, "5-20KB": 0, "20-100KB": 0, "100KB+": 0},
    "msg_count_buckets": {"1-5": 0, "6-20": 0, "21-50": 0, "50+": 0},
}

for year_dir in sorted(DATALAKE.iterdir()):
    if not year_dir.is_dir() or not year_dir.name.isdigit():
        continue
    for month_dir in sorted(year_dir.iterdir()):
        if not month_dir.is_dir():
            continue
        key = f"{year_dir.name}/{month_dir.name}"
        md_files = list(month_dir.glob("*.md"))
        month_bytes = 0
        titles = []
        for f in md_files:
            sz = f.stat().st_size
            month_bytes += sz
            results["total_bytes"] += sz

            if sz < 5000:
                results["size_buckets"]["<5KB"] += 1
            elif sz < 20000:
                results["size_buckets"]["5-20KB"] += 1
            elif sz < 100000:
                results["size_buckets"]["20-100KB"] += 1
            else:
                results["size_buckets"]["100KB+"] += 1

            try:
                content = f.read_text(encoding='utf-8', errors='replace')
                meta = parse_frontmatter(content)
                title = meta.get('title', f.stem)
                model = meta.get('model', 'unknown')
                msg_count_str = meta.get('message_count', '0')
                msg_count = int(msg_count_str) if msg_count_str.isdigit() else 0
                results["model_distribution"][model] += 1

                if msg_count <= 5:
                    results["msg_count_buckets"]["1-5"] += 1
                elif msg_count <= 20:
                    results["msg_count_buckets"]["6-20"] += 1
                elif msg_count <= 50:
                    results["msg_count_buckets"]["21-50"] += 1
                else:
                    results["msg_count_buckets"]["50+"] += 1

                titles.append(title)
            except Exception:
                titles.append(f.stem)

        count = len(md_files)
        results["monthly_stats"][key] = {
            "file_count": count,
            "total_bytes": month_bytes,
            "avg_bytes": round(month_bytes / count) if count else 0,
        }
        results["titles_sample"][key] = titles[:15]
        results["total_files"] += count

results["model_distribution"] = dict(results["model_distribution"])

out_path = DATALAKE.parent / "reflection" / "datalake_profile_output.json"
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"Profile written to {out_path}")

# Print concise stats summary
print(f"\n=== DataLake Profile Summary ===")
print(f"Total files: {results['total_files']}")
print(f"Total size:  {results['total_bytes'] / 1024 / 1024:.1f} MB")
print(f"\n--- Monthly Distribution ---")
for k, v in results['monthly_stats'].items():
    bar = '#' * (v['file_count'] // 10)
    print(f"  {k}: {v['file_count']:>4} files, {v['total_bytes']/1024:.0f} KB avg={v['avg_bytes']/1024:.1f} KB  {bar}")
print(f"\n--- Size Buckets ---")
for k, v in results['size_buckets'].items():
    print(f"  {k}: {v}")
print(f"\n--- Message Count Buckets ---")
for k, v in results['msg_count_buckets'].items():
    print(f"  {k}: {v}")
print(f"\n--- Model Distribution ---")
for k, v in sorted(results['model_distribution'].items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")
