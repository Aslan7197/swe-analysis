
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
                "You are classifying bug reports by how precisely they identify the FIX LOCATION in source code.\n\n"

                "FULL LOCATION PROVIDED requires ALL of:\n"
                "1. Complete .py file path with directory structure (e.g., 'mylib/core/parser.py' NOT just 'parser.py')\n"
                "2. Specific function/method/class name mentioned IN CONTEXT with the file path\n"
                "3. File must be framework/library code (NOT user's code, config, tests, or examples)\n"
                "4. Location must come from problem description (NOT just from stack trace alone)\n\n"

                "STRICT EXCLUSIONS from full location:\n"
                "• Stack traces ALONE do not qualify (they show error propagation, not root cause)\n"
                "• User code: settings.py, conf.py, models.py (user's models), example.py, test files\n"
                "• Incomplete paths: 'parser.py' without directory → PARTIAL not full\n"
                "• Function without file: 'validate() method' → PARTIAL not full\n"
                "• Module paths: 'mypackage.db.models' without .py → PARTIAL not full\n\n"

                "KEY PRINCIPLE: When uncertain, choose PARTIAL. Only use FULL when highly confident.\n\n"

                "EXAMPLES:\n\n"

                "✓ FULL: 'Bug in mylib/core/parser.py in the parse_value() function'\n"
                "  → Complete path + function clearly stated\n\n"

                "✗ PARTIAL: 'Traceback shows: File parser.py, line 45, in process...'\n"
                "  → Stack trace only, no explicit bug statement\n\n"

                "✗ PARTIAL: 'The issue is in parser.py somewhere'\n"
                "  → No specific function\n\n"

                "✗ PARTIAL: 'The bug is in the validate() method'\n"
                "  → Function mentioned but no file path\n\n"

                "✗ PARTIAL: 'Error in settings.py line 16'\n"
                "  → User configuration file, not library code\n\n"

                "✗ HINT: 'The validation logic doesn't handle edge cases'\n"
                "  → Describes area, no specific location\n\n"

                "Return JSON:\n"
                "{\n"
                "  \"category\": \"full location provided\" | \"partial location provided\" | \"hint provided\" | \"no info\",\n"
                "  \"reason\": \"1-2 sentence explanation\",\n"
                "  \"final buggy locations\": [\"file/path.py (function_name)\"] // Only for full, else []\n"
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

