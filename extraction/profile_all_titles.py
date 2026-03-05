"""
Full DataLake Title Profiler
Extracts every title, analyzes word frequency, topic clusters, and size correlations.
Output: A comprehensive profiling report the agent can use to refine the scoring keywords.
"""
import os, re, json
from collections import Counter, defaultdict
from tqdm import tqdm

DATALAKE_ROOT = r"d:\Life\ChatGPT\DataLake"
OUTPUT_DIR = r"d:\Life\ChatGPT\reflection"

def parse_meta(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            head = f.read(2000)
    except:
        return None
    m = re.match(r'^---\s*\n(.*?)\n---', head, re.DOTALL)
    if not m:
        return None
    meta = {}
    for line in m.group(1).split('\n'):
        if ':' in line:
            k, _, v = line.partition(':')
            meta[k.strip()] = v.strip().strip('"')
    meta['size_kb'] = os.path.getsize(filepath) // 1024
    meta['filepath'] = filepath
    return meta

# Stopwords to ignore in frequency analysis
STOPWORDS = {'the','a','an','in','of','to','for','and','or','vs','with','from','by',
             'is','it','on','at','as','my','i','me','how','what','why','new','chat',
             'this','that','be','do','not','can','are','was','were','has','have','had',
             'will','would','could','should','been','being','no','yes','branch','·'}

def tokenize_title(title):
    # Split on underscores, spaces, hyphens, dots
    tokens = re.split(r'[_\s\-\.·]+', title.replace('.md',''))
    return [t.lower() for t in tokens if len(t) > 1 and t.lower() not in STOPWORDS]

def main():
    all_files = []
    for root, _, files in os.walk(DATALAKE_ROOT):
        for f in files:
            if f.endswith('.md'):
                all_files.append(os.path.join(root, f))

    print(f"Total files: {len(all_files)}")

    records = []
    for fp in tqdm(all_files, desc="Extracting metadata"):
        meta = parse_meta(fp)
        if meta:
            meta['title_clean'] = meta.get('title', os.path.basename(fp))
            records.append(meta)

    # === 1. Word Frequency Analysis ===
    word_freq = Counter()
    for r in records:
        tokens = tokenize_title(r['title_clean'])
        word_freq.update(tokens)

    # === 2. Bigram Frequency ===
    bigram_freq = Counter()
    for r in records:
        tokens = tokenize_title(r['title_clean'])
        for i in range(len(tokens)-1):
            bigram_freq[(tokens[i], tokens[i+1])] += 1

    # === 3. Size-Weighted Word Importance ===
    # Words that appear in large files are more important
    word_size_score = defaultdict(float)
    for r in records:
        tokens = set(tokenize_title(r['title_clean']))
        for t in tokens:
            word_size_score[t] += r['size_kb']

    # === 4. Topic Clusters (manual keyword grouping) ===
    TOPIC_PATTERNS = {
        'Career/Job': r'(?i)(career|job|resume|interview|offer|role|fit|hiring|salary|linkedin|cv|application|position|recruiter|layoff|retrench)',
        'Battery/Electrochem': r'(?i)(battery|cell|electrolyte|lithium|lfp|soh|soc|electrode|impedance|eis|pybamm|dfn|anode|cathode|cycle)',
        'AI/ML/DL': r'(?i)(model|lstm|cnn|transformer|prediction|training|tensorflow|keras|xgboost|neural|deep.?learn|machine.?learn|hyperparameter|optuna|gpu)',
        'Data Engineering': r'(?i)(data|sql|pandas|dataframe|csv|excel|etl|pipeline|database|parquet|json)',
        'Python/Coding': r'(?i)(python|error|fix|debug|code|script|import|install|pip|conda|vscode|cursor|copilot|github)',
        'Personal/Life': r'(?i)(life|family|daughter|parenting|travel|singapore|bali|health|thyroid|adhd|psychology|mindset|philosophy|decision|strategy)',
        'Fiction/Novel': r'(?i)(小说|官场|沉沦|后宫|章节|色戒|双修|重生)',
        'Art/Creative': r'(?i)(吉卜力|ghibli|插画|动漫|风格|image|photo|collage|illustration)',
        'News/Analysis': r'(?i)(epstein|summers|政策|经济|political|economic|policy)',
        'Hardware/Setup': r'(?i)(bluetooth|wifi|adapter|monitor|laptop|keyboard|mouse|dell|hp|printer|router)'
    }

    topic_counts = Counter()
    topic_size = defaultdict(int)
    uncategorized = []

    for r in records:
        title = r['title_clean']
        matched = False
        for topic, pattern in TOPIC_PATTERNS.items():
            if re.search(pattern, title):
                topic_counts[topic] += 1
                topic_size[topic] += r['size_kb']
                matched = True
                break  # First match wins
        if not matched:
            uncategorized.append((title, r['size_kb']))

    # === Output Report ===
    report_path = os.path.join(OUTPUT_DIR, "full_title_profiling_report.md")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# DataLake Full Title Profiling Report\n\n")
        f.write(f"**Total Files Analyzed:** {len(records)}\n\n")

        f.write("## 1. Topic Distribution\n\n")
        f.write("| Topic | File Count | Total Size (KB) | Avg Size (KB) |\n")
        f.write("|-------|-----------|-----------------|---------------|\n")
        for topic, count in topic_counts.most_common():
            avg = topic_size[topic] // count if count else 0
            f.write(f"| {topic} | {count} | {topic_size[topic]} | {avg} |\n")
        f.write(f"| **Uncategorized** | **{len(uncategorized)}** | **{sum(s for _,s in uncategorized)}** | **{sum(s for _,s in uncategorized)//max(len(uncategorized),1)}** |\n")
        f.write("\n")

        f.write("## 2. Top 50 Words by Frequency\n\n")
        f.write("| Word | Count |\n|------|-------|\n")
        for word, count in word_freq.most_common(50):
            f.write(f"| {word} | {count} |\n")
        f.write("\n")

        f.write("## 3. Top 30 Words by Size-Weighted Importance\n\n")
        f.write("Words that appear in the *largest* files (proxy for depth of engagement).\n\n")
        f.write("| Word | Total KB across files |\n|------|---------------------|\n")
        for word, score in sorted(word_size_score.items(), key=lambda x: -x[1])[:30]:
            f.write(f"| {word} | {score:.0f} |\n")
        f.write("\n")

        f.write("## 4. Top 20 Bigrams\n\n")
        f.write("| Bigram | Count |\n|--------|-------|\n")
        for (a,b), count in bigram_freq.most_common(20):
            f.write(f"| {a} {b} | {count} |\n")
        f.write("\n")

        f.write("## 5. Uncategorized Files (Sample)\n\n")
        f.write(f"Total uncategorized: {len(uncategorized)}\n\n")
        # Show top 30 largest uncategorized
        uncategorized.sort(key=lambda x: -x[1])
        f.write("### Largest Uncategorized Files\n\n")
        for title, sz in uncategorized[:30]:
            f.write(f"- ({sz}KB) {title}\n")

    print(f"\nReport saved to {report_path}")

    # Also dump raw JSON for agent consumption
    json_path = os.path.join(OUTPUT_DIR, "full_title_profiling_data.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            "topic_counts": dict(topic_counts),
            "topic_size_kb": dict(topic_size),
            "uncategorized_count": len(uncategorized),
            "top_words": word_freq.most_common(100),
            "top_bigrams": [((a,b), c) for (a,b),c in bigram_freq.most_common(50)],
            "top_size_weighted_words": sorted(word_size_score.items(), key=lambda x: -x[1])[:50]
        }, f, indent=2, ensure_ascii=False)
    print(f"Raw data saved to {json_path}")

if __name__ == "__main__":
    main()
