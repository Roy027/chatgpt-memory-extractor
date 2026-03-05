"""Peek at the schema of the first conversation in conversations.json"""
import json
import sys

filepath = sys.argv[1] if len(sys.argv) > 1 else "conversations.json"

with open(filepath, 'r', encoding='utf-8') as f:
    raw = f.read(200000)

# Find end of first JSON object in the array
depth = 0
start = 1  # skip '['
end_idx = -1
for i in range(start, len(raw)):
    c = raw[i]
    if c == '{':
        depth += 1
    elif c == '}':
        depth -= 1
    if depth == 0 and i > start:
        end_idx = i
        break

if end_idx == -1:
    print("First conversation is larger than 200KB, trying bigger chunk...")
    print(raw[:500])
    sys.exit(1)

first_obj = raw[start:end_idx+1]
obj = json.loads(first_obj)

print("=== TOP KEYS ===")
for k in obj:
    v = obj[k]
    if k == 'mapping':
        node_count = len(v)
        print(f"  mapping: dict with {node_count} nodes")
        for j, (nk, nv) in enumerate(v.items()):
            if j >= 3:
                break
            nk_short = nk[:30]
            print(f"    node[{j}] id={nk_short}")
            print(f"      keys: {list(nv.keys())}")
            if nv.get('message'):
                m = nv['message']
                print(f"      msg keys: {list(m.keys())}")
                author = m.get('author', {})
                print(f"      author: {author}")
                ct = m.get('content', {})
                if isinstance(ct, dict):
                    print(f"      content keys: {list(ct.keys())}")
                    parts = ct.get('parts', [])
                    if parts:
                        part_str = str(parts[0])[:150]
                        print(f"      parts[0][:150]: {part_str}")
                ctime = m.get('create_time')
                print(f"      create_time: {ctime}")
    else:
        val_repr = repr(v)[:150]
        print(f"  {k}: {val_repr}")
