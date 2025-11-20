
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
                "  - 'django/db/models/fields.py'\n"
                "  - 'astropy/io/ascii/rst.py'\n"
                "  - 'matplotlib/lib/matplotlib/axes/_base.py'\n\n"

                "⚠️  EXCLUSIONS - Do NOT count these as file paths:\n"
                "  ✗ Stack trace file references (unless accompanied by explicit bug location statement)\n"
                "  ✗ User's code files (e.g., 'myapp/models.py', 'settings.py', 'example.py')\n"
                "  ✗ Test files (unless implementation file is also specified)\n"
                "  ✗ Module paths without .py extension (e.g., 'django.db.models')\n\n"

                "If NO explicit framework/library .py file → Go to STEP 3\n"
                "If YES → Go to STEP 2\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "STEP 2: Is there a SPECIFIC code element mentioned for that file?\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "A specific code element is:\n"
                "  ✓ Function name: '__init__', 'get_order_by', '_cstack'\n"
                "  ✓ Method with class: 'SQLCompiler.get_order_by()'\n"
                "  ✓ Line number: 'line 245', 'line 378'\n"
                "  ✓ Class name (if it's clear which method): 'RST class'\n\n"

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
                "  ✓ Module/package names: 'django.db.models', 'astropy.io.ascii'\n"
                "  ✓ Function names without file: 'get_order_by()', 'separability_matrix()'\n"
                "  ✓ Component descriptions: 'the SQL compiler', 'the WCS transformation code'\n"
                "  ✓ Feature areas: 'file upload handling', 'permission migration'\n\n"

                "If any hints present → Category: HINT PROVIDED\n"
                "If no hints at all → Category: NO INFO\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "CRITICAL RULES TO PREVENT MISCLASSIFICATION:\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "1. STACK TRACES ARE NOT LOCATIONS (unless confirmed):\n"
                "   ❌ 'File \"/path/to/core.py\", line 1719, in _get_writer'\n"
                "   → This is where error is RAISED, not where to FIX\n"
                "   → Only count as location if there's ALSO explicit statement like:\n"
                "      ✓ 'The bug is in core.py at _get_writer'\n"
                "      ✓ 'Fix needed in rst.py __init__ method'\n\n"

                "2. USER CODE IS NOT THE FRAMEWORK LOCATION:\n"
                "   ❌ 'Parent.Meta.ordering' (user's model definition)\n"
                "   ❌ 'MyClass.__repr__' (user's example class)\n"
                "   ❌ 'settings.py BASE_DIR' (configuration)\n"
                "   → The framework processes these; the bug is in framework code\n"
                "   → Only classify as location if framework file is explicitly mentioned\n\n"

                "3. TEST FILES ≠ FIX LOCATION:\n"
                "   ❌ 'tests/test_jsonfield.py test_isnull_key fails'\n"
                "   → Tests show the bug; fixes go in implementation\n"
                "   → Exception: if BOTH test AND implementation file mentioned, use implementation\n\n"

                "4. DISTINGUISH ABSTRACTION LEVELS:\n"
                "   ❌ 'wcs_pix2world has wrong behavior' (API method only)\n"
                "   ✓ 'wcs.py in _array_converter function' (specific implementation)\n\n"

                "5. VAGUE REFERENCES:\n"
                "   ❌ 'views.modules function' (no file path)\n"
                "   ❌ 'line 16' (no function context)\n"
                "   → These are PARTIAL at best, often just HINT\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "CLASSIFICATION EXAMPLES:\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

                "Example 1: FULL LOCATION\n"
                "─────────────────────────\n"
                "Problem: 'The bug is in astropy/modeling/separable.py in the _cstack function at line 245 where it incorrectly sets the value to 1.'\n"
                "✓ Has file: astropy/modeling/separable.py\n"
                "✓ Has specific element: _cstack function + line 245\n"
                "→ Category: full location provided\n"
                "→ Locations: ['astropy/modeling/separable.py (_cstack)']\n\n"

                "Example 2: PARTIAL LOCATION (file only)\n"
                "────────────────────────────────────────\n"
                "Problem: 'The code in fitsrec.py incorrectly uses replace method without assignment.'\n"
                "✓ Has file: fitsrec.py (implied: astropy/io/fits/fitsrec.py)\n"
                "✗ No specific function mentioned\n"
                "→ Category: partial location provided\n\n"

                "Example 3: HINT (no file, just function)\n"
                "─────────────────────────────────────────\n"
                "Problem: 'The separability_matrix function doesn\\'t compute correctly for nested CompoundModels.'\n"
                "✗ No .py file path\n"
                "✓ Has function name as hint\n"
                "→ Category: hint provided\n\n"

                "Example 4: NO INFO\n"
                "──────────────────\n"
                "Problem: 'Mask propagation fails when one operand has no mask. TypeError with bitwise_or.'\n"
                "✗ No file path\n"
                "✗ No specific location hints\n"
                "✓ Only describes symptom\n"
                "→ Category: no info\n\n"

                "Example 5: STACK TRACE → PARTIAL (not full!)\n"
                "─────────────────────────────────────────────\n"
                "Problem: 'Traceback... File \"core.py\", line 1719, in _get_writer... TypeError: RST.__init__() got unexpected keyword argument'\n"
                "✗ File paths are from stack trace, not explicit bug location\n"
                "✓ Mentions RST.__init__() but doesn't specify its file\n"
                "→ Category: partial location provided (knows RST.__init__ is involved, not the file)\n\n"

                "Example 6: USER CODE → HINT (not location!)\n"
                "───────────────────────────────────────────\n"
                "Problem: 'When I set Parent.Meta.ordering = \\[\\\"pk\\\"\\], the SQL query ordering is wrong.'\n"
                "✗ Parent.Meta.ordering is user code, not framework\n"
                "✓ Hints at SQL generation issue\n"
                "→ Category: hint provided\n\n"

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

