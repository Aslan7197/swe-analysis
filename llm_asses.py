

import os
import json
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

# ------------------------------------------------------------
# Initialize OpenAI Client
# ------------------------------------------------------------
client = OpenAI(api_key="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")


# ------------------------------------------------------------
# GPT Classification with Retry
# ------------------------------------------------------------
def classify_problem_statement(statement: str, max_retries=5):
    backoff = 1.0

    for attempt in range(max_retries):
        try:
            system_prompt = (
                "You are a software engineering expert. Your task is to classify bug reports based on the SPECIFICITY and ACCURACY "
                "of location information provided for where the bug fix should be applied.\n\n"

                "Use this DECISION TREE for classification:\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "STEP 1: Does the problem statement mention an explicit .py file path?\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "Look for patterns like:\n"
                "  - 'mypackage/models/fields.py'\n"
                "  - 'mylib/io/parser.py'\n"
                "  - 'framework/core/handlers.py'\n\n"

                "⚠️  EXCLUSIONS - Do NOT count these as file paths:\n"
                "  ✗ Stack trace file references (unless accompanied by explicit bug location statement)\n"
                "  ✗ User's code files (e.g., 'myapp/models.py', 'settings.py', 'example.py')\n"
                "  ✗ Test files (unless implementation file is also specified)\n"
                "  ✗ Module paths without .py extension (e.g., 'mypackage.db.models')\n\n"

                "If NO explicit framework/library .py file → Go to STEP 3\n"
                "If YES → Go to STEP 2\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "STEP 2: Is there a SPECIFIC code element mentioned for that file?\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "A specific code element is:\n"
                "  ✓ Function name: '__init__', 'get_max', etc.\n"
                "  ✓ Method with class: 'Class.method()'\n"
                "  ✓ Line number: 'line 245', 'line 378'\n"
                "  ✓ Class name (if it's clear which method): 'EClass class'\n\n"

                "NOT specific enough:\n"
                "  ✗ 'the module'\n"
                "  ✗ 'this file'\n"
                "  ✗ 'somewhere in X'\n\n"

                "If file + specific element → Category: FULL LOCATION PROVIDED\n"
                "If file only, no specific element → Category: PARTIAL LOCATION PROVIDED\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "STEP 3: Are there any location hints at all?\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "Location hints include:\n"
                "  ✓ Module/package names: 'mypackage.db.models', 'framework.io.parser'\n"
                "  ✓ Function names without file: 'process_data()', 'validate_config()'\n"
                "  ✓ Component descriptions: 'the query builder', 'the data transformation pipeline'\n"
                "  ✓ Feature areas: 'authentication handling', 'cache invalidation'\n\n"

                "If any hints present → Category: HINT PROVIDED\n"
                "If no hints at all → Category: NO INFO\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "CRITICAL RULES TO PREVENT MISCLASSIFICATION:\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "1. STACK TRACES ARE NOT LOCATIONS (unless confirmed):\n"
                "   ❌ 'File \"/path/to/handler.py\", line 203, in process_request'\n"
                "   → This is where error is RAISED, not where to FIX\n"
                "   → Only count as location if there's ALSO explicit statement like:\n"
                "      ✓ 'The bug is in handler.py at process_request'\n"
                "      ✓ 'Fix needed in parser.py __init__ method'\n\n"
                "      etc.\n\n"

                "2. USER CODE IS NOT THE FRAMEWORK LOCATION:\n"
                "   ❌ 'UserModel.config.field' (user's model definition)\n"
                "   ❌ 'MyClass.__repr__' (user's example class)\n"
                "   ❌ 'settings.py CONFIG_VAR' (configuration)\n"
                "   → The framework processes these; the bug is in framework code\n"
                "   → Only classify as location if framework file is explicitly mentioned\n\n"

                "3. TEST FILES ≠ FIX LOCATION:\n"
                "   ❌ 'tests/test_datafield.py test_validation fails'\n"
                "   → Tests show the bug; fixes go in implementation\n"
                "   → Exception: if BOTH test AND implementation file mentioned, use implementation\n\n"

                "4. DISTINGUISH ABSTRACTION LEVELS:\n"
                "   ❌ 'transform_data has wrong behavior' (API method only)\n"
                "   ✓ 'transformer.py in _process_values function' (specific implementation)\n\n"

                "5. VAGUE REFERENCES:\n"
                "   ❌ 'handlers.process function' (no file path)\n"
                "   ❌ 'line 42' (no function context)\n"
                "   → These are PARTIAL at best, often just HINT\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "OUTPUT FORMAT:\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "Return JSON with:\n"
                "{\n"
                "  \"category\": \"full location provided\" | \"partial location provided\" | \"hint provided\" | \"no info\",\n"
                "  \"reason\": \"Brief explanation (2-3 sentences) of why you chose this category based on the decision tree\",\n"
                "  \"final buggy locations\": [\"file/path.py (function_name)\", ...] // Only for 'full location provided', else []\n"
                "}\n"
            )

            resp = client.chat.completions.create(
                model="gpt-4o-2024-05-13",
                temperature=0,
                top_p=1,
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

