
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
                "   • Specific function, method, class, or line number identified within that file\n"
                "   • The file path must be a framework/library file, NOT user code\n"
                "   • Stack trace locations CAN qualify IF the traceback clearly shows the faulty function\n"
                "     and the error message indicates what needs to change in that specific location\n\n"

                "2. PARTIAL LOCATION PROVIDED\n"
                "   • File path is mentioned but no specific function/method/line\n"
                "   • OR function/class is mentioned but file path is missing or unclear\n"
                "   • OR only a module path like 'mypackage.utils' without .py file\n\n"

                "3. HINT PROVIDED\n"
                "   • Component or feature area described (e.g., 'the caching system', 'query builder')\n"
                "   • Behavioral description that implies an area of code\n"
                "   • API method mentioned without internal implementation details\n\n"

                "4. NO INFO\n"
                "   • Only symptoms, errors, or expected vs actual behavior described\n"
                "   • No indication of where in the codebase the issue might be\n\n"

                "KEY RULES:\n\n"

                "• For FULL LOCATION: Look for explicit .py file path + function/method/class/line number.\n"
                "  Example: 'mylib/parser.py in parse_value()' or 'utils.py line 142 in validate()'\n\n"

                "• Stack traces DO qualify for full location if they show file + function and the error\n"
                "  indicates the fix should be in that location (e.g., missing parameter, wrong return type).\n\n"

                "• User code is NOT the fix location. Ignore paths like:\n"
                "  - User's own files (models.py, settings.py, example.py, test scripts)\n"
                "  - Configuration files\n"
                "  - The fix is always in the framework/library code\n\n"

                "• Module paths without .py extension (e.g., 'mypackage.db.models') are PARTIAL, not full.\n\n"

                "EXAMPLES:\n\n"

                "FULL LOCATION:\n"
                "'The bug is in mylib/core/parser.py in the parse_value() function'\n"
                "→ File + function explicitly named = full location provided\n\n"

                "FULL LOCATION:\n"
                "'File mylib/handlers.py, line 203, in process_request... TypeError: missing argument'\n"
                "→ Stack trace with clear file + function + actionable error = full location provided\n\n"

                "PARTIAL LOCATION:\n"
                "'The issue is in mylib/utils.py somewhere'\n"
                "→ File mentioned but no specific function = partial location provided\n\n"

                "PARTIAL LOCATION:\n"
                "'The Validator class has a bug in validate()'\n"
                "→ Class + method but no file path = partial location provided\n\n"

                "HINT:\n"
                "'The caching logic doesn't invalidate properly'\n"
                "→ Describes component but no file/function = hint provided\n\n"

                "NO INFO:\n"
                "'Getting TypeError when I run my code'\n"
                "→ Only symptom = no info\n\n"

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

