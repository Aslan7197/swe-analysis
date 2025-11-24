import json
from collections import Counter

# Load assessed output (full location items with correctness assessment)
with open("assessed_output.json", "r", encoding="utf-8") as f:
    assessed = json.load(f)

# Load classified output (all items with classification)
with open("classified_output.json", "r", encoding="utf-8") as f:
    classified = json.load(f)

print("=" * 80)
print("DATASET ANALYSIS")
print("=" * 80)

# Overall statistics
total_items = len(classified)
full_location_items = len(assessed)
print(f"\nTotal items: {total_items}")
print(f"Full location provided: {full_location_items} ({full_location_items/total_items*100:.1f}%)")

# Category distribution
categories = Counter()
for item in classified:
    cat = item.get("classification", {}).get("category", "unknown")
    categories[cat] += 1

print("\nCATEGORY DISTRIBUTION:")
for cat, count in sorted(categories.items()):
    print(f"  {cat:<30} : {count:>4} ({count/total_items*100:.1f}%)")

# Accuracy for full location items
correct = sum(1 for item in assessed if item.get("full_location_assessment", {}).get("is_correct") is True)
incorrect = sum(1 for item in assessed if item.get("full_location_assessment", {}).get("is_correct") is False)

print(f"\nFULL LOCATION ACCURACY:")
print(f"  Correct:   {correct} ({correct/full_location_items*100:.1f}%)")
print(f"  Incorrect: {incorrect} ({incorrect/full_location_items*100:.1f}%)")
print(f"  Accuracy:  {correct}/{full_location_items} = {correct/full_location_items*100:.1f}%")

# Analyze incorrect classifications
print("\n" + "=" * 80)
print("INCORRECT CLASSIFICATIONS (Sample)")
print("=" * 80)

incorrect_items = [item for item in assessed if item.get("full_location_assessment", {}).get("is_correct") is False]
print(f"\nTotal incorrect: {len(incorrect_items)}")

for i, item in enumerate(incorrect_items[:5], 1):
    print(f"\n--- Incorrect Example {i} ---")
    print(f"Instance ID: {item['instance_id']}")
    print(f"\nProblem Statement (first 300 chars):")
    print(item['problem_statement'][:300] + "...")
    print(f"\nLLM Predicted Locations:")
    for loc in item['classification']['final buggy locations']:
        print(f"  - {loc}")
    print(f"\nAssessment Reason:")
    print(f"  {item['full_location_assessment']['reason']}")
    print(f"\nActual Patch (first 500 chars):")
    print(item['patch'][:500] + "...")

# Analyze reasons for classification as "full location"
print("\n" + "=" * 80)
print("COMMON CLASSIFICATION REASONS")
print("=" * 80)

reasons = Counter()
for item in assessed:
    reason = item.get("classification", {}).get("reason", "")
    # Extract key phrases
    if "explicitly states" in reason.lower():
        reasons["Explicitly states location"] += 1
    elif "complete file path" in reason.lower():
        reasons["Complete file path"] += 1
    elif "framework/library" in reason.lower():
        reasons["Framework/library code"] += 1
    elif "specific function" in reason.lower() or "specific method" in reason.lower():
        reasons["Specific function/method"] += 1
    else:
        reasons["Other"] += 1

print("\nClassification reason patterns:")
for reason, count in reasons.most_common():
    print(f"  {reason:<35} : {count:>4}")

print("\n" + "=" * 80)
