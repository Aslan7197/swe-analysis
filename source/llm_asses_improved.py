
import os
import json
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

# ------------------------------------------------------------
# Initialize OpenAI Client
# ------------------------------------------------------------
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ------------------------------------------------------------
# Improved System Prompt
# ------------------------------------------------------------
IMPROVED_SYSTEM_PROMPT = """Classify bug reports by location specificity. Be precise with 'full location provided'.

FULL LOCATION requires ALL of these criteria:
1. Framework/library source code location (NOT user code, tests, or installation paths)
2. Specific location identified through ANY of these formats:
   a) Module path + specific element: "django.db.models.deletion" with line numbers or method name
   b) Directory context + filename + code element: "io.fits related to fitsrec.py" with code reference
   c) Class.method notation: "SQLCompiler.get_order_by()" from code analysis
   d) File path + function/class: "sympy/utilities/iterables.py in the partitions() function"
3. Location explicitly stated in problem description (NOT just from stack traces)
4. The reporter analyzed the code and identified the specific location (NOT just error symptoms)

LOCATION FORMATS THAT QUALIFY AS FULL:

✓ "django.db.models.deletion:276-281" - module path with lines
✓ "The bug is in SQLCompiler.get_order_by()" - class.method from analysis
✓ "I came across code in fitsrec.py" + shows exact code snippet - file + code
✓ "sympy.utilities.iterables.partitions() function" - full module path
✓ "Issue in mylib/core/handler.py in the process() method" - path + method
✓ "The issue is in django/forms/widgets.py" with method mentioned - path + element

ABSOLUTE EXCLUSIONS (always PARTIAL or HINT, never FULL):

❌ Stack traces - even if showing file+function, they show error propagation not fix location
❌ Installation paths: /usr/lib/, /home/, /venv/, site-packages/, .pyenv/
❌ User code: settings.py, conf.py, models.py with user models, example.py, user's __repr__
❌ Test files: test_*.py, */tests/*, conftest.py, *_test.py
❌ Generated/config: migrations/ (user migrations), __pycache__/, setup.py, manage.py
❌ Template files: *.rst, *_template/, *.html templates
❌ Just filename without ANY context: "bug in fields.py" (no directory/module info)
❌ Just class/function alone: "SomeClass has a bug" (no file/module context)
❌ User's proposed fix location: when user SUGGESTS where to fix (their guess)
❌ Generic component: "the query builder" without specific file/function
❌ Line numbers without file context: "line 77" alone

DECISION RULES:

1. If location is from a stack trace → PARTIAL (even if precise)
2. If location is user code or test code → PARTIAL
3. If location mentions module path OR file with directory → check for specific element
4. If specific element (function/class/method/line) is mentioned → FULL
5. If only file or only function (not both) → PARTIAL
6. If location is vague or generic → HINT or NO INFO

EXAMPLES:

✓ FULL: "Bug in django.db.models.deletion lines 276-281"
  → Module path + specific lines

✓ FULL: "SQLCompiler.get_order_by() has a bug in the ordering_parts regex"
  → Class.method with specific issue identified

✓ FULL: "Code in io.fits fitsrec.py uses output_field.replace() incorrectly"
  → Directory + file + specific code element

✓ FULL: "The partitions() function in sympy.utilities.iterables reuses dictionaries"
  → Function + module path

✗ PARTIAL: "Traceback shows error in django/db/models/query.py line 142 in execute()"
  → From stack trace

✗ PARTIAL: "My settings.py has wrong config"
  → User code

✗ PARTIAL: "The issue is in formatter.py"
  → File only, no directory context, no specific function

✗ PARTIAL: "/usr/lib/python3.8/site-packages/mylib/core/handler.py"
  → Installation path

✗ PARTIAL: "tests/test_validation.py line 50"
  → Test file

✗ HINT: "The query builder doesn't handle edge cases"
  → Component name only, no file or function

SPECIAL CASES:

- If problem shows exact code snippet from source AND mentions file context → FULL
- If reporter says "I found the bug in..." with specific location → FULL
- If reporter references specific line numbers WITH module/file context → FULL
- If Class.Method is mentioned from code analysis (not stack trace) AND context suggests framework code → likely FULL
  - Check if the problem description provides enough context to identify the file
  - If file path is mentioned or strongly inferrable → FULL
  - If only Class.Method with no file context → PARTIAL

When uncertain between FULL and PARTIAL:
- If the reporter clearly analyzed source code and pinpointed location → lean toward FULL
- If location is only from error messages/stack traces → PARTIAL
- If still in doubt → PARTIAL (prefer high precision)

Return JSON:
{
  "category": "full location provided" | "partial location provided" | "hint provided" | "no info",
  "reason": "Brief explanation of why this category was chosen",
  "final buggy locations": ["path/file.py (function)"] // Only for full, else []
}

For "final buggy locations", construct the full path when possible:
- If module path given: convert to file path (e.g., django.db.models.deletion → django/db/models/deletion.py)
- If directory + file: combine them (e.g., io/fits + fitsrec.py → io/fits/fitsrec.py)
- Include the specific element: (function_name) or (ClassName.method_name) or (line X-Y)
- Multiple locations allowed if clearly specified
"""

# ------------------------------------------------------------
# GPT Classification with Retry
# ------------------------------------------------------------
def classify_problem_statement(statement: str, max_retries=5):
    backoff = 1.0

    for attempt in range(max_retries):
        try:
            resp = client.chat.completions.create(
                model="gpt-4o-2024-05-13",
                temperature=0,
                top_p=1,
                messages=[
                    {"role": "system", "content": IMPROVED_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Problem statement: \"{statement}\""}
                ],
                response_format={"type": "json_object"}
            )

            return json.loads(resp.choices[0].message.content)

        except Exception as e:
            print(f"Retry {attempt + 1}/{max_retries} after error: {e}")
            time.sleep(backoff)
            backoff *= 2  # exponential backoff

    return {"category": None, "reason": "Max retries exceeded", "final buggy locations": []}


# ------------------------------------------------------------
# Process 1 item (for parallel execution)
# ------------------------------------------------------------
def process_item(i, item):
    ps = item.get("problem_statement", "").strip()
    classification = classify_problem_statement(ps)

    return {
        "index": i,
        "instance_id": item.get("instance_id"),
        "problem_statement": ps,
        "patch": item.get("patch"),
        "classification": classification,
    }


# ------------------------------------------------------------
# Parallel Batch Processing
# ------------------------------------------------------------
def classify_input_file(
        input_json="datasets/swebench_lite.json",
        output_json="classified_output_improved.json",
        num_workers=8,   # <-- adjust parallelism here
):
    # Load data
    with open(input_json, "r", encoding="utf-8") as f:
        items = json.load(f)

    total = len(items)
    print(f"Loaded {total} items.")

    results = [None] * total  # keep output in original order

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [
            executor.submit(process_item, i, items[i])
            for i in range(total)
        ]

        for future in as_completed(futures):
            result = future.result()
            idx = result["index"]
            results[idx] = result
            print(f"[{idx+1}/{total}] Done - Category: {result['classification'].get('category', 'unknown')}")

    # Save results
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    print(f"\nSaved classified results → {output_json}")


# ------------------------------------------------------------
# Run script
# ------------------------------------------------------------
if __name__ == "__main__":
    classify_input_file()
