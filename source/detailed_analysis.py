import json

# Load classified output
with open("classified_output.json", "r", encoding="utf-8") as f:
    classified = json.load(f)

# Look at specific promising candidates
target_ids = [
    "astropy__astropy-6938",  # mentions fitsrec.py and code snippet
    "django__django-11001",   # mentions SQLCompiler.get_order_by() and line
    "django__django-11179",   # mentions Django.db.models.deletion:276-281
]

for target_id in target_ids:
    item = next((x for x in classified if x['instance_id'] == target_id), None)
    if not item:
        continue

    print("=" * 80)
    print(f"Instance ID: {target_id}")
    print("=" * 80)

    print("\nFULL PROBLEM STATEMENT:")
    print(item['problem_statement'])

    print("\n" + "-" * 80)
    print("CLASSIFICATION:")
    print(f"Category: {item['classification']['category']}")
    print(f"Reason: {item['classification']['reason']}")

    print("\n" + "-" * 80)
    print("PATCH (first 600 chars):")
    print(item['patch'][:600])

    print("\n" + "=" * 80)
    print("\n")
