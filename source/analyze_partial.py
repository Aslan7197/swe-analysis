import json
import random

# Load classified output
with open("classified_output.json", "r", encoding="utf-8") as f:
    classified = json.load(f)

# Get partial location items
partial_items = [item for item in classified if item.get("classification", {}).get("category", "") == "partial location provided"]

print("=" * 80)
print(f"PARTIAL LOCATION ITEMS ANALYSIS (Total: {len(partial_items)})")
print("=" * 80)

# Sample some partial items to analyze
sample_size = min(20, len(partial_items))
sampled = random.sample(partial_items, sample_size)

for i, item in enumerate(sampled, 1):
    print(f"\n--- Example {i} ---")
    print(f"Instance ID: {item['instance_id']}")
    print(f"\nProblem Statement (first 400 chars):")
    ps = item['problem_statement']
    print(ps[:400] + ("..." if len(ps) > 400 else ""))

    print(f"\nClassification Reason:")
    print(f"  {item['classification']['reason']}")

    print(f"\nPatch (first 300 chars):")
    patch = item.get('patch', '')
    print(patch[:300] + ("..." if len(patch) > 300 else ""))

    # Check if patch has file path
    if patch:
        lines = patch.split('\n')
        for line in lines[:10]:
            if line.startswith('diff --git') or line.startswith('+++') or line.startswith('---'):
                print(f"  Actual file: {line}")

    print("-" * 80)
