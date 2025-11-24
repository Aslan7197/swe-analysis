
import os
import json
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

# ------------------------------------------------------------
# Initialize OpenAI Client
# ------------------------------------------------------------
client = OpenAI(api_key="sk-proj-7FNRT3nMFR0SV2XkTuQ6Y3ptwWiLfksUzbeU1GL8ftlLEovZUwTUvMA")

# ------------------------------------------------------------
# GPT Classification with Retry
# ------------------------------------------------------------
def classify_problem_statement(statement: str, max_retries=5):
    backoff = 1.0

    for attempt in range(max_retries):
        try:
            system_prompt = (
                "Classify bug reports by location specificity. Be EXTREMELY CONSERVATIVE with 'full location provided'.\n\n"

                "FULL LOCATION requires ALL 4 criteria:\n"
                "1. Complete file path with directory (e.g., 'mylib/db/models/fields.py' NOT 'fields.py')\n"
                "2. Specific function/method/class name stated with the file\n"
                "3. Framework/library code ONLY (see exclusions below)\n"
                "4. Explicitly stated in problem description (NOT inferred from stack traces)\n\n"

                "ABSOLUTE EXCLUSIONS (always PARTIAL or HINT, never FULL):\n"
                "❌ Stack traces - even if they show file+function, they show error propagation not fix location\n"
                "❌ Paths with /usr/lib/, /home/, /venv/, site-packages/ - these are installation paths not source\n"
                "❌ User code: settings.py, conf.py, any models.py defining user models, example.py, __repr__ in user classes\n"
                "❌ Test files: any path with test_, tests/, conftest.py\n"
                "❌ Generated files: migrations/, __pycache__/\n"
                "❌ Template files: _templates/, .rst templates\n"
                "❌ Incomplete paths: just filename without directory\n"
                "❌ Just class/function name: 'SomeClass.__repr__' without file path\n"
                "❌ User's proposed fix: when user suggests where to fix, that's their guess not confirmed location\n"
                "❌ Line numbers alone: 'line 77' without function name context\n\n"

                "If ANY of the above apply, classify as PARTIAL or HINT, NOT full.\n\n"

                "EXAMPLES:\n\n"

                "✓ FULL: 'The bug is in mylib/core/query/builder.py in the process_order method'\n\n"

                "✗ PARTIAL: 'Traceback shows error at mylib/utils/validator.py line 142 in validate_input'\n"
                "  → Stack trace, even with file+line+function\n\n"

                "✗ PARTIAL: 'Error in settings.py line 16'\n"
                "  → User config file\n\n"

                "✗ PARTIAL: 'MyModel.config.ordering field'\n"
                "  → User model definition\n\n"

                "✗ PARTIAL: 'The issue is in formatter.py if str_value[0]'\n"
                "  → Incomplete path (no directory)\n\n"

                "✗ PARTIAL: '/usr/lib/python3/site-packages/mylib/core/handler.py'\n"
                "  → Installation path not source path\n\n"

                "✗ PARTIAL: 'tests.data_fields.test_validation.TestProcessor.test_null_check'\n"
                "  → Test file\n\n"

                "✗ PARTIAL: 'CustomClass.__repr__'\n"
                "  → No file path provided\n\n"

                "✗ HINT: 'The query builder doesn't handle edge cases'\n"
                "  → Component description only\n\n"

                "When uncertain between FULL and PARTIAL, always choose PARTIAL.\n\n"

                "Return JSON:\n"
                "{\n"
                "  \"category\": \"full location provided\" | \"partial location provided\" | \"hint provided\" | \"no info\",\n"
                "  \"reason\": \"1 sentence\",\n"
                "  \"final buggy locations\": [\"path/file.py (function)\"] // Only for full, else []\n"
                "}\n"
            )

            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Problem statement: \"{statement}\""}
                ],
                response_format={"type": "json_object"}
            )

            return json.loads(resp.choices[0].message.content)

        except Exception as e:
            print(f"Retry {attempt + 1}/{max_retries} after error: {e}")
            time.sleep(backoff)
            backoff *= 2  # exponential backoff

    return {"category": None, "reason": "Max retries exceeded", "locations": None}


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
        input_json=r"C:\Users\UOS\Desktop\ksce2026src\source\datasets\swebench_lite.json",
        output_json="classified_output.json",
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
            print(f"[{idx+1}/{total}] Done")

    # Save results
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    print(f"\nSaved classified results → {output_json}")


# ------------------------------------------------------------
# Run script
# ------------------------------------------------------------
if __name__ == "__main__":
    classify_input_file()


