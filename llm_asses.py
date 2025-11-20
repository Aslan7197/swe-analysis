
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
                "You are a software engineering expert tasked with classifying bug reports based on how explicitly they specify "
                "the SOURCE CODE LOCATION that needs to be MODIFIED to fix the bug.\n\n"

                "CLASSIFICATION CATEGORIES:\n"
                "1. full location provided — The problem statement explicitly identifies the EXACT file path AND function/method/field "
                "in the SOURCE CODE (library/framework implementation) that must be edited to fix the bug.\n"
                "2. partial location provided — Identifies a module/class/file but NOT the precise function or field to edit.\n"
                "3. hint provided — Provides textual hints or descriptions but no direct code location.\n"
                "4. no info — No location clues whatsoever.\n\n"

                "CRITICAL GUIDELINES FOR 'FULL LOCATION PROVIDED':\n\n"

                "A. DISTINGUISH ERROR LOCATION vs. FIX LOCATION:\n"
                "   - Stack traces show where errors are RAISED or PROPAGATED, not necessarily where code needs FIXING\n"
                "   - Look for explicit statements like 'the bug is in...', 'needs to be fixed in...', 'the issue is in...'\n"
                "   - If only a stack trace is provided without identifying root cause, classify as 'partial' or 'hint'\n"
                "   - Example: Stack trace ending in 'core.py:_get_writer' but description says 'RST.__init__() doesn't accept header_rows' "
                "→ the fix location is RST.__init__(), classify as 'full location provided' ONLY if both file and function are specified\n\n"

                "B. USER/EXAMPLE CODE vs. FRAMEWORK CODE:\n"
                "   - User's model definitions (e.g., 'Parent.Meta.ordering') are NOT the fix location\n"
                "   - User's example classes (e.g., 'SomeClass.__repr__') are NOT the fix location\n"
                "   - Configuration/example files (e.g., 'example.py', 'settings.py') are usually NOT the fix location\n"
                "   - The fix location is in the LIBRARY/FRAMEWORK code that processes these user definitions\n"
                "   - Example: 'Parent.Meta.ordering causes wrong SQL' → the fix is in SQL compiler, NOT in Parent.Meta\n"
                "   - Only classify as 'full location' if the framework/library file AND function are explicitly mentioned\n\n"

                "C. TEST FILES vs. IMPLEMENTATION:\n"
                "   - Test files (paths containing 'test_' or '/tests/') are usually NOT the fix location\n"
                "   - Tests demonstrate the bug but fixes go in implementation code\n"
                "   - Only classify as 'full location' if implementation file and function are specified, not just tests\n"
                "   - Example: 'test_isnull_key fails' → unless implementation location is stated, this is NOT full location\n\n"

                "D. ABSTRACTION LEVELS:\n"
                "   - Distinguish between calling functions and underlying implementation\n"
                "   - If only a high-level API method is mentioned, but not the internal function, classify as 'partial'\n"
                "   - Example: 'set_xlim has wrong behavior' vs. 'the bug is in axis.py's _update_limits function'\n\n"

                "E. SPECIFICITY REQUIREMENTS:\n"
                "   - 'full location' requires BOTH:\n"
                "     1. File path (can be relative, e.g., 'django/urls/resolvers.py' or 'astropy/io/ascii/rst.py')\n"
                "     2. Specific function/method/class name (e.g., 'RST.__init__', '_cstack', 'get_resolver')\n"
                "   - Vague references like 'views.modules function' without file path → classify as 'partial'\n"
                "   - Line numbers alone without function names → classify as 'partial'\n\n"

                "F. MULTIPLE LOCATIONS:\n"
                "   - If multiple specific locations are mentioned, list all framework/implementation locations\n"
                "   - Exclude user code, test files, and stack trace propagation points\n\n"

                "RETURN FORMAT:\n"
                "Return a JSON object with:\n"
                "- category: one of the 4 categories above\n"
                "- reason: brief explanation of your classification (2-3 sentences)\n"
                "- final buggy locations: array of strings in format 'file/path.py (function_name)' "
                "for 'full location' category, empty array otherwise\n\n"

                "EXAMPLES:\n\n"

                "Example 1 (FULL LOCATION):\n"
                "Problem: 'The bug is in astropy/modeling/separable.py in the _cstack function at line 245 where it sets the value to 1 instead of copying the right matrix.'\n"
                "→ Category: full location provided\n"
                "→ Locations: ['astropy/modeling/separable.py (_cstack)']\n\n"

                "Example 2 (NOT FULL - Stack trace only):\n"
                "Problem: 'Traceback... File \"core.py\", line 1719, in _get_writer... TypeError: RST.__init__() got unexpected keyword'\n"
                "→ Category: partial location provided (stack trace shows error propagation, but doesn't explicitly state which file/function to fix)\n\n"

                "Example 3 (NOT FULL - User code):\n"
                "Problem: 'The Parent.Meta.ordering field causes wrong SQL query generation.'\n"
                "→ Category: hint provided (Parent.Meta is user code, not the framework location to fix)\n\n"

                "Example 4 (NOT FULL - Test file):\n"
                "Problem: 'The test test_isnull_key in tests/model_fields/test_jsonfield.py fails when checking null values.'\n"
                "→ Category: partial location provided (test file mentioned but not implementation location)\n\n"

                "Example 5 (FULL LOCATION - Explicit statement):\n"
                "Problem: 'In django/db/backends/base/schema.py, the alter_index_together method at line 500 doesn\\'t properly handle index deletion.'\n"
                "→ Category: full location provided\n"
                "→ Locations: ['django/db/backends/base/schema.py (alter_index_together)']\n"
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

