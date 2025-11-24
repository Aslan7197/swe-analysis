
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

CRITICAL UNDERSTANDING - FIX LOCATION VS SYMPTOM LOCATION:
=============================================================
The goal is to identify where CODE CHANGES will be made, NOT where symptoms appear.

⚠️  KEY PRINCIPLE: Just because a file and function are mentioned does NOT mean full location is provided!
    The mentioned function might be where the symptom appears, not where the fix goes.
    For FULL location, the problem statement must identify the SPECIFIC function/method that needs to be CHANGED.

COMMON MISTAKES TO AVOID:
❌ Identifying the public API function where symptoms appear (e.g., compute_result)
   when the fix is in a helper function (e.g., _internal_helper) → This should be PARTIAL, not FULL
❌ Identifying user code locations (e.g., user's migrations, user's models.py)
   when the fix is in framework code (e.g., framework/core/processor.py) → This should be PARTIAL, not FULL
❌ Taking line numbers from problem descriptions as exact fix locations
   when they're just examples or references → Be cautious, may be PARTIAL
❌ Identifying the file mentioned most prominently in the description
   when the actual fix is in a different related file → This should be PARTIAL, not FULL
❌ Classifying as FULL when only the symptom function is mentioned, not the fix function → This should be PARTIAL

FULL LOCATION requires ALL of these criteria:
1. Framework/library source code location (NOT user code, tests, or installation paths)
2. **MANDATORY**: BOTH file/class identification AND function/method/line must be present:
   - File/Class: module path, file path, or class name with context
   - Function/Method/Line: specific function name, method name, or line number(s)
   - If EITHER is missing → classify as PARTIAL, NOT FULL
3. Specific location identified through ANY of these formats:
   a) Module path + specific element: "mylib.core.deletion" with line numbers or method name
   b) Directory context + filename + code element: "io/format related to parser.py" with code reference
   c) Class.method notation: "DataCompiler.process_query()" from code analysis
   d) File path + function/class: "mylib/utils/helpers.py in the validate() function"
4. Location explicitly stated in problem description (NOT just from stack traces)
5. The reporter analyzed the code and identified the specific location (NOT just error symptoms)
6. **CRITICAL**: When determining the location, consider:
   - If a helper/utility function is mentioned alongside a main function → the helper is likely the fix location
   - If both user code and framework code are mentioned → the framework code is the fix location
   - If a specific line is mentioned, verify it's the actual bug location, not just an example

LOCATION FORMATS THAT QUALIFY AS FULL:

✓ "mylib.module.submodule:150-155" - module path with lines
✓ "The bug is in DataProcessor.transform_data()" - class.method from analysis
✓ "I came across code in processor.py" + shows exact code snippet - file + code
✓ "mylib.utils.helpers.validate() function" - full module path
✓ "Issue in mylib/core/handler.py in the process() method" - path + method
✓ "The issue is in mylib/forms/fields.py" with method mentioned - path + element
✓ "The _helper_compute function in mylib.processing.py has the bug" - helper function identified

ABSOLUTE EXCLUSIONS (always PARTIAL or HINT, never FULL):

❌ Stack traces - even if showing file+function, they show error propagation not fix location
❌ Installation paths: /usr/lib/, /home/, /venv/, site-packages/, .pyenv/
❌ User code: settings.py, conf.py, user's models.py, example.py, user's migrations/0001_*.py
❌ Test files: test_*.py, */tests/*, conftest.py, *_test.py
❌ Generated/config: migrations/ (user migrations), __pycache__/, setup.py, manage.py
❌ Template files: *.rst, *_template/, *.html templates
❌ Just filename without ANY context: "bug in fields.py" (no directory/module info)
❌ Just class/function alone: "SomeClass has a bug" (no file/module context)
❌ User's proposed fix location: when user SUGGESTS where to fix (their guess)
❌ Generic component: "the query builder" without specific file/function
❌ Line numbers without file context: "line 77" alone
❌ Generic class references: "Gcf" or "Media" without file context

DECISION RULES:

1. If location is from a stack trace → PARTIAL (even if precise)
2. If location is user code or test code → PARTIAL
3. **CRITICAL**: If EITHER file/class OR function/method/line is missing → PARTIAL
   - Need BOTH: file identification (e.g., "mylib/core.py") AND function identification (e.g., "process()")
   - Only file: "bug in mylib/core.py" → PARTIAL
   - Only function: "bug in process() function" → PARTIAL
   - Both: "bug in mylib/core.py in process()" → check other criteria
4. **MODIFIED**: If specific element (function/class/method/line) is mentioned:
   - Check if it's describing WHERE THE BUG MANIFESTS (symptom) or WHERE TO FIX IT
   - If problem says "function X returns wrong result" → likely describing symptom → PARTIAL
   - If problem says "the bug is in function X at line Y" or "function X has incorrect logic" → check if file is also mentioned
   - When uncertain whether it's symptom or fix location → PARTIAL (be conservative)
5. If location is vague or generic → HINT or NO INFO
6. **NEW**: If helper/utility function is explicitly mentioned as the bug location (with file) → FULL
7. **NEW**: If only public API is mentioned but helper function is NOT mentioned → likely PARTIAL
8. **NEW**: If both user code and framework code are discussed, framework code is the fix location
9. **NEW**: Case sensitivity matters: IsolationForest.py ≠ iforest.py
10. **NEW**: If problem just shows user's code with framework calls → likely PARTIAL (user code is symptom)

EXAMPLES:

✓ FULL: "Bug in mylib.core.deletion lines 276-281"
  → Module path + specific lines

✓ FULL: "DataCompiler.process_query() has a bug in the validation regex"
  → Class.method with specific issue identified

✓ FULL: "Code in io/format/parser.py uses field.replace() incorrectly"
  → Directory + file + specific code element

✓ FULL: "The split_items() function in mylib.utils.helpers reuses containers"
  → Function + module path

✓ FULL: "The _cstack helper in astropy/modeling/separable.py has wrong assignment"
  → Helper function + file path

✗ PARTIAL: "Traceback shows error in mylib/core/query.py line 142 in execute()"
  → From stack trace

✗ PARTIAL: "My settings.py has wrong config"
  → User code

✗ PARTIAL: "The issue is in formatter.py"
  → File only, no specific function mentioned

✗ PARTIAL: "The bug is in mylib/core/handler.py"
  → File with path, but no specific function/method/line mentioned

✗ PARTIAL: "The process() function has a bug"
  → Function mentioned, but no file/module context

✗ PARTIAL: "/usr/lib/python3.8/site-packages/mylib/core/handler.py"
  → Installation path

✗ PARTIAL: "tests/test_validation.py line 50"
  → Test file

✗ PARTIAL: "My migration file migrations/0001_initial.py has CreateModel operation"
  → User migration file

✗ HINT: "The query builder doesn't handle edge cases"
  → Component name only, no file or function

✗ HINT: "The Formatter class merge logic is wrong"
  → Class mentioned but no file path

✗ PARTIAL: "The compute_matrix function returns incorrect results for nested inputs"
  → Function mentioned, but describing symptom (wrong results), not fix location
  → The actual bug might be in a helper function like _internal_compute

✗ PARTIAL: "My migration 0001_initial.py uses CreateModel and crashes"
  → User's migration file mentioned, but fix is likely in framework's migration processor
  → User code is symptom, framework code is fix location

✗ PARTIAL: "get_instance() clears data from Cache"
  → Describes what happens (symptom), but doesn't identify WHERE the bug is
  → Mentions Cache but actual fix might be in context manager

✗ PARTIAL: "MyClass doesn't expose config parameter in __init__"
  → Describes missing feature, but not specific enough about exact file location
  → Not specific enough about exact location

CRITICAL SPECIAL CASES - READ CAREFULLY:

1. **Helper Function Pattern** [VERY COMMON - CAUSES MANY ERRORS]:
   - Problem: "compute_result() returns wrong results"
   - This describes the SYMPTOM (public API function returning wrong results)
   - The actual FIX might be in a helper function like "_internal_compute"
   - **RULE**: If problem only mentions public API function without explicitly stating it's the bug location → PARTIAL
   - **RULE**: If problem explicitly mentions helper function as bug location → FULL
   - Examples of symptom language: "returns wrong result", "doesn't work", "produces incorrect output"
   - Examples of fix language: "has a bug in line X", "incorrect implementation", "the code in function X"

2. **User Code vs Framework Code** [VERY COMMON - CAUSES MANY ERRORS]:
   - Problem: "My migrations/0001_initial.py with CreateModel operation crashes"
   - The user's migration file is NOT the fix location (user code)
   - The fix is in framework code like "framework/db/migrations/processor.py"
   - **RULE**: If problem shows user's code (models.py, migrations/0001*.py, settings.py) → PARTIAL
   - **RULE**: User code is always symptom location, framework code is fix location
   - **RULE**: Just because user mentions a framework operation doesn't mean they identified the fix location

3. **Public API vs Implementation** [COMMON - CAUSES ERRORS]:
   - Problem mentions "get_instance() clears data from Cache"
   - Don't assume fix is in Cache class just because it's mentioned
   - The fix might be in context_manager or another related function
   - **RULE**: Look for WHERE THE CODE CHANGE NEEDS TO HAPPEN, not where symptom appears
   - **RULE**: If problem describes behavior of class X, but doesn't say "bug is in class X" → likely PARTIAL

4. **Exact File Paths**:
   - Be careful with file path case sensitivity
   - "MyClass.py" is different from "myclass.py"
   - "processor_main.py" is different from "processor_alt.py"
   - Use exact file path if provided in description

5. **Line Numbers as References**:
   - Line numbers in descriptions are often approximate or for reference
   - Don't treat them as exact fix locations unless explicitly stated
   - They show where the reporter saw the issue, not necessarily where to fix

6. **Multiple Files Mentioned**:
   - If problem mentions both user code file and framework file
   - Framework file is almost always the actual fix location
   - User code is the symptom location

When uncertain between FULL and PARTIAL:
- If the reporter clearly analyzed source code and pinpointed location → lean toward FULL
- If location is only from error messages/stack traces → PARTIAL
- If only symptom location (where error appears) is given → PARTIAL
- If actual framework code file + function/method is specified → FULL
- If still in doubt → PARTIAL (prefer high precision)

FINAL CLASSIFICATION CHECKLIST (use this before making final decision):
========================================================================
Before classifying as FULL, verify ALL of these are TRUE:
□ Framework/library code is mentioned (NOT user code, test code, migrations)
□ **MANDATORY**: Specific file or module path is provided (file/class component)
□ **MANDATORY**: Specific function/method/line is identified (function/method/line component)
□ **CRITICAL**: BOTH file AND function/method/line must be present (if either is missing → PARTIAL)
□ The description identifies WHERE TO FIX, not just where symptoms appear
□ If helper functions exist, they are mentioned (not just public API)
□ No stack traces are the primary source of location info
□ Not describing user's code or user's usage example

If ANY checkbox is unchecked → classify as PARTIAL or HINT, NOT FULL

Common RED FLAGS that indicate PARTIAL (not FULL):
🚩 **Only file mentioned, no function/method/line** (e.g., "bug in mylib/core.py")
🚩 **Only function mentioned, no file/module** (e.g., "process() has a bug")
🚩 "Function X returns wrong results" (describes symptom, not fix location)
🚩 "My code does Y and crashes" (user code, not framework code)
🚩 Shows user's migration/model file (user code)
🚩 Only mentions public API, no internal implementation details
🚩 Stack trace is the only source of file/line information
🚩 "Class X doesn't work correctly" (symptom, not fix location)
🚩 Line numbers without clear indication they're the bug location

Return JSON:
{
  "category": "full location provided" | "partial location provided" | "hint provided" | "no info",
  "reason": "Brief explanation of why this category was chosen",
  "final buggy locations": ["path/file.py (function)"] // Only for full, else []
}

For "final buggy locations", construct the full path when possible:
- If module path given: convert to file path (e.g., mylib.core.deletion → mylib/core/deletion.py)
- If directory + file: combine them (e.g., io/format + parser.py → io/format/parser.py)
- Include the specific element: (function_name) or (ClassName.method_name) or (line X-Y)
- Multiple locations allowed if clearly specified
- **IMPORTANT**: Use exact file names with correct case sensitivity
- **IMPORTANT**: Prioritize helper functions and framework code over public API and user code
- **IMPORTANT**: If uncertain about exact line numbers, include function/method name instead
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