"""
Extract title samples from profiling output for topic analysis.
"""
import json

with open(r'd:\Life\ChatGPT\reflection\datalake_profile_output.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

out_lines = []
for month, titles in data['titles_sample'].items():
    out_lines.append(f"\n## {month} ({len(titles)} shown)")
    for t in titles:
        out_lines.append(f"  - {t}")

with open(r'd:\Life\ChatGPT\reflection\title_samples.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out_lines))

print("Done. Written to reflection/title_samples.txt")
