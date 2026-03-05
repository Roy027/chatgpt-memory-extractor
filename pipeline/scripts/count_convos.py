"""Count total conversations and get date range from conversations.json"""
import json
import sys
from datetime import datetime

filepath = sys.argv[1] if len(sys.argv) > 1 else "conversations.json"

print("Counting conversations... (this may take a minute for 500MB+)")
with open(filepath, 'r', encoding='utf-8') as f:
    data = json.load(f)

total = len(data)
print(f"Total conversations: {total}")

# Get date range
timestamps = []
for conv in data:
    ct = conv.get('create_time')
    if ct:
        timestamps.append(ct)

if timestamps:
    earliest = min(timestamps)
    latest = max(timestamps)
    print(f"Earliest: {datetime.fromtimestamp(earliest).isoformat()}")
    print(f"Latest:   {datetime.fromtimestamp(latest).isoformat()}")

# Count by model
models = {}
for conv in data:
    m = conv.get('default_model_slug', 'unknown')
    models[m] = models.get(m, 0) + 1
print("\n=== Model Distribution ===")
for m, c in sorted(models.items(), key=lambda x: -x[1]):
    print(f"  {m}: {c}")

# Count by month
months = {}
for conv in data:
    ct = conv.get('create_time')
    if ct:
        dt = datetime.fromtimestamp(ct)
        key = dt.strftime('%Y-%m')
        months[key] = months.get(key, 0) + 1
print("\n=== Conversations by Month ===")
for m in sorted(months.keys()):
    print(f"  {m}: {months[m]}")

# Estimate avg message count
msg_counts = []
for conv in data:
    mapping = conv.get('mapping', {})
    user_msgs = 0
    for node in mapping.values():
        if node.get('message'):
            role = node['message'].get('author', {}).get('role')
            if role == 'user':
                user_msgs += 1
    msg_counts.append(user_msgs)

avg_msgs = sum(msg_counts) / len(msg_counts) if msg_counts else 0
print(f"\nAvg user messages per conversation: {avg_msgs:.1f}")
print(f"Max user messages in a conversation: {max(msg_counts) if msg_counts else 0}")
