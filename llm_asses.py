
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
                "You are classifying bug reports by how precisely they identify the FIX LOCATION in the source code.\n\n"

                "CATEGORIES (in order of specificity):\n\n"

                "1. FULL LOCATION PROVIDED\n"
                "   Requirements (ALL must be met):\n"
                "   • Explicit .py file path mentioned (e.g., 'mypackage/core/utils.py')\n"
                "   • Specific function, method, or class identified within that file\n"
                "   • The author DIRECTLY states this is where the bug/fix is located\n"
                "   • NOT from a stack trace (stack traces show error propagation, not fix location)\n"
                "   • NOT user code (user's models, configs, examples are not fix locations)\n\n"

                "2. PARTIAL LOCATION PROVIDED\n"
                "   • File path is mentioned but no specific function/method\n"
                "   • OR function is mentioned but file path is unclear\n"
                "   • OR location comes only from stack trace without explicit confirmation\n\n"

                "3. HINT PROVIDED\n"
                "   • Module or package name mentioned (e.g., 'mypackage.utils')\n"
                "   • Component or feature area described (e.g., 'the caching system')\n"
                "   • Function name without file context\n"
                "   • General area of code implied\n\n"

                "4. NO INFO\n"
                "   • Only symptoms or errors described\n"
                "   • No indication of where in the code the issue might be\n\n"

                "KEY RULES:\n\n"

                "• Stack traces show where errors OCCUR, not where to FIX. Unless the author explicitly says\n"
                "  'the bug is in X' or 'needs to be fixed in Y', stack trace locations are PARTIAL at best.\n\n"

                "• User-defined code (models, configs, test files, example scripts) is NOT the fix location.\n"
                "  The fix is in the framework/library that processes user code.\n\n"

                "• Be CONSERVATIVE with 'full location provided'. Only use it when you are highly confident\n"
                "  the mentioned location is exactly where the code change will be made.\n\n"

                "• When in doubt, choose the LESS specific category. Precision matters more than recall.\n\n"

                "EXAMPLES:\n\n"

                "FULL LOCATION:\n"
                "'The bug is in mylib/core/parser.py in the parse_value() function where it incorrectly handles empty strings.'\n"
                "→ Explicit file + explicit function + direct statement = full location provided\n\n"

                "PARTIAL LOCATION:\n"
                "'Traceback shows error in handler.py line 45 in process_request()'\n"
                "→ Stack trace only, no explicit 'bug is here' statement = partial location provided\n\n"

                "PARTIAL LOCATION:\n"
                "'The issue is in mylib/utils.py somewhere'\n"
                "→ File mentioned but no specific function = partial location provided\n\n"

                "HINT:\n"
                "'The validation logic doesn't handle edge cases correctly'\n"
                "→ Describes component but no file path = hint provided\n\n"

                "NO INFO:\n"
                "'Getting TypeError when running my script'\n"
                "→ Only symptom, no location clues = no info\n\n"

                "OUTPUT FORMAT:\n"
                "Return JSON:\n"
                "{\n"
                "  \"category\": \"full location provided\" | \"partial location provided\" | \"hint provided\" | \"no info\",\n"
                "  \"reason\": \"Brief explanation (1-2 sentences)\",\n"
                "  \"final buggy locations\": [\"file.py (function_name)\"] // Only for full location, else []\n"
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

