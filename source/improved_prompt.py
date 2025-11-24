# Improved classification prompt for better full location detection while maintaining 100% accuracy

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
  → Class.method with specific issue identified (if file can be inferred from context)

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

✗ NO INFO: "This doesn't work correctly"
  → No location information

SPECIAL CASES:

- If problem shows exact code snippet from source AND mentions file context → FULL
- If reporter says "I found the bug in..." with specific location → FULL
- If reporter references specific line numbers WITH module/file context → FULL
- If Class.Method is mentioned from code analysis (not stack trace) → check if file is inferrable
  - If file path is mentioned anywhere in context → FULL
  - If only Class.Method with no file context → PARTIAL

When uncertain between FULL and PARTIAL:
- If the reporter clearly analyzed source code and pinpointed location → FULL
- If location is only from error messages/stack traces → PARTIAL
- If doubt remains → PARTIAL (prefer false negative over false positive)

Return JSON:
{
  "category": "full location provided" | "partial location provided" | "hint provided" | "no info",
  "reason": "Brief explanation of why this category was chosen",
  "final buggy locations": ["path/file.py (function)"] // Only for full, else []
}

For "final buggy locations", use this format:
- If full module path given: "django/db/models/deletion.py (delete method)"
- If directory + file: "io/fits/fitsrec.py (code snippet at line X)"
- If Class.Method: "path/to/file.py (Class.Method)" - infer path from context if possible
- Multiple locations allowed if clearly specified
"""


def get_improved_system_prompt():
    """Returns the improved classification prompt"""
    return IMPROVED_SYSTEM_PROMPT


if __name__ == "__main__":
    print(IMPROVED_SYSTEM_PROMPT)
    print("\n" + "=" * 80)
    print("Prompt length:", len(IMPROVED_SYSTEM_PROMPT), "characters")
    print("=" * 80)
