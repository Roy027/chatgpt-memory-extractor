import os
import glob

files = glob.glob(r'd:\Life\ChatGPT\DataLake\2023\11\*.md')
output_path = r'd:\Life\ChatGPT\tmp_2023_11_dump.txt'

with open(output_path, 'w', encoding='utf-8') as outfile:
    for f in files:
        with open(f, 'r', encoding='utf-8', errors='replace') as infile:
            outfile.write(f"\n\n{'='*80}\n")
            outfile.write(f"FILE: {os.path.basename(f)}\n")
            outfile.write(f"{'='*80}\n\n")
            outfile.write(infile.read())

print(f"Dumped {len(files)} files to {output_path}")
