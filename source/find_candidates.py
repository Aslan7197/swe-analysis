import json
import re

# Load classified output
with open("classified_output.json", "r", encoding="utf-8") as f:
    classified = json.load(f)

# Get partial location items
partial_items = [item for item in classified if item.get("classification", {}).get("category", "") == "partial location provided"]

print("=" * 80)
print("FINDING POTENTIAL FULL LOCATION CANDIDATES")
print("=" * 80)

candidates = []

for item in partial_items:
    ps = item['problem_statement']
    patch = item.get('patch', '')

    # Extract file paths from patch
    patch_files = []
    for line in patch.split('\n'):
        if line.startswith('diff --git'):
            match = re.search(r'b/([\w/._-]+)', line)
            if match:
                patch_files.append(match.group(1))

    # Check if problem statement mentions the file explicitly (not in stack trace)
    # Look for patterns like "in file_name.py" or "the issue is in path/to/file.py"
    has_file_mention = False
    has_function_mention = False

    # Split by common stack trace indicators to exclude those sections
    ps_clean = ps.split("Traceback")[0].split("Stack trace")[0].split("Error:")[0]

    # Check for file mentions in clean part
    for pf in patch_files:
        file_name = pf.split('/')[-1]
        dir_path = '/'.join(pf.split('/')[:-1]) if '/' in pf else ''

        # Check if full path mentioned
        if pf in ps_clean:
            has_file_mention = True
            break
        # Check if file name with some directory context mentioned
        elif file_name in ps_clean and dir_path:
            # Check if directory is mentioned too
            for dir_part in dir_path.split('/'):
                if dir_part in ps_clean:
                    has_file_mention = True
                    break

    # Look for function/method/class mentions
    func_patterns = [
        r'\b(\w+)\s*\(',  # function_name(
        r'def\s+(\w+)',   # def function_name
        r'class\s+(\w+)', # class ClassName
        r'method\s+(\w+)',# method method_name
        r'function\s+(\w+)',# function function_name
        r'`(\w+)\(`',     # `function_name(`
        r'`(\w+)`',       # `function_name`
    ]

    for pattern in func_patterns:
        if re.search(pattern, ps_clean):
            has_function_mention = True
            break

    if has_file_mention or (len(patch_files) > 0 and has_function_mention):
        candidates.append({
            'instance_id': item['instance_id'],
            'has_file': has_file_mention,
            'has_function': has_function_mention,
            'patch_files': patch_files,
            'problem_statement': ps[:500],
            'reason': item['classification']['reason']
        })

print(f"\nFound {len(candidates)} potential candidates")
print("\n" + "=" * 80)

# Show top candidates
for i, cand in enumerate(candidates[:15], 1):
    print(f"\n--- Candidate {i} ---")
    print(f"Instance ID: {cand['instance_id']}")
    print(f"Has file mention: {cand['has_file']}")
    print(f"Has function mention: {cand['has_function']}")
    print(f"Patch files: {cand['patch_files']}")
    print(f"\nProblem statement (first 500 chars):")
    print(cand['problem_statement'])
    print(f"\nClassification reason:")
    print(f"  {cand['reason']}")
    print("-" * 80)
