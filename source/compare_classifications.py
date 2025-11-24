import json
from collections import Counter

def load_json(filepath):
    """Load JSON file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def compare_classifications():
    """Compare old and new classifications"""

    # Load files
    old_data = load_json("classified_output.json")
    new_data = load_json("classified_output_improved.json")

    if not old_data:
        print("❌ Could not load classified_output.json")
        return

    if not new_data:
        print("⚠️  classified_output_improved.json not found.")
        print("   Run: python llm_asses_improved.py")
        return

    print("=" * 80)
    print("CLASSIFICATION COMPARISON: OLD vs NEW")
    print("=" * 80)

    # Overall statistics
    total = len(old_data)
    old_cats = Counter(item['classification']['category'] for item in old_data)
    new_cats = Counter(item['classification']['category'] for item in new_data)

    print("\nOVERALL DISTRIBUTION:")
    print(f"{'Category':<30} {'Old Count':<12} {'New Count':<12} {'Change':<12}")
    print("-" * 80)

    all_categories = set(old_cats.keys()) | set(new_cats.keys())
    for cat in sorted(all_categories):
        old_count = old_cats.get(cat, 0)
        new_count = new_cats.get(cat, 0)
        change = new_count - old_count
        change_str = f"+{change}" if change > 0 else str(change) if change < 0 else "0"

        old_pct = f"{old_count} ({old_count/total*100:.1f}%)"
        new_pct = f"{new_count} ({new_count/total*100:.1f}%)"

        print(f"{cat:<30} {old_pct:<12} {new_pct:<12} {change_str:<12}")

    # Focus on "full location provided"
    print("\n" + "=" * 80)
    print("FULL LOCATION PROVIDED - DETAILED ANALYSIS")
    print("=" * 80)

    old_full = [item for item in old_data if item['classification']['category'] == 'full location provided']
    new_full = [item for item in new_data if item['classification']['category'] == 'full location provided']

    old_full_ids = set(item['instance_id'] for item in old_full)
    new_full_ids = set(item['instance_id'] for item in new_full)

    print(f"\nOld full location count: {len(old_full)}")
    print(f"New full location count: {len(new_full)}")

    # Newly classified as full
    newly_full_ids = new_full_ids - old_full_ids
    print(f"\nNewly classified as FULL: {len(newly_full_ids)}")

    if newly_full_ids:
        print("\nNEWLY CLASSIFIED AS FULL LOCATION:")
        print("-" * 80)

        for i, item_id in enumerate(sorted(newly_full_ids), 1):
            # Find in new data
            item = next(x for x in new_data if x['instance_id'] == item_id)
            old_item = next(x for x in old_data if x['instance_id'] == item_id)

            print(f"\n{i}. {item_id}")
            print(f"   Old category: {old_item['classification']['category']}")
            print(f"   Old reason: {old_item['classification']['reason']}")
            print(f"   New reason: {item['classification']['reason']}")
            print(f"   New locations: {item['classification'].get('final buggy locations', [])}")

            # Show first 200 chars of problem statement
            ps = item['problem_statement'][:200]
            print(f"   Problem: {ps}...")

    # Downgraded from full
    downgraded_ids = old_full_ids - new_full_ids
    if downgraded_ids:
        print("\n⚠️  DOWNGRADED FROM FULL (should investigate):")
        print("-" * 80)
        for item_id in sorted(downgraded_ids):
            item = next(x for x in new_data if x['instance_id'] == item_id)
            print(f"   - {item_id}: now {item['classification']['category']}")

    # Items that remained full
    remained_full_ids = old_full_ids & new_full_ids
    print(f"\n✅ Remained as FULL: {len(remained_full_ids)}")
    for item_id in sorted(remained_full_ids):
        print(f"   - {item_id}")

    # Category transitions
    print("\n" + "=" * 80)
    print("CATEGORY TRANSITIONS")
    print("=" * 80)

    transitions = Counter()
    for old_item, new_item in zip(old_data, new_data):
        old_cat = old_item['classification']['category']
        new_cat = new_item['classification']['category']
        if old_cat != new_cat:
            transitions[(old_cat, new_cat)] += 1

    if transitions:
        print(f"\nTotal items with category changes: {sum(transitions.values())}")
        print(f"{'From':<30} {'To':<30} {'Count':<10}")
        print("-" * 80)
        for (old_cat, new_cat), count in transitions.most_common():
            print(f"{old_cat:<30} {new_cat:<30} {count:<10}")
    else:
        print("\nNo category transitions found.")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    compare_classifications()
