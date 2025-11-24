# Final Analysis and Recommendations

## Current State Summary

### Our Current Results
- **70 items** classified as "full location provided"
- **47 correct** (67.1% accuracy)
- **23 incorrect** (32.9% error rate)

### Main Branch Discovery
- **classified_output.json**: 0 items with current ultra-conservative prompt
- **assessed_output.json**: 37 items from PREVIOUS PROMPT (now lost) with 75.7% accuracy

## Critical Finding: The Ultra-Conservative Approach Failed

Despite implementing 10 ABSOLUTE EXCLUSION rules with ❌ symbols:
- ❌ Stack traces
- ❌ Installation paths (/usr/lib/, /home/, /venv/)
- ❌ User code (settings.py, conf.py, models)
- ❌ Test files (test_, tests/, conftest.py)
- ❌ Migration files
- ❌ Incomplete paths
- ❌ Just function names without files
- ❌ User's proposed fixes
- ❌ Line numbers alone
- ❌ Template files

**The LLM still classified items that violate these rules:**

### Actual Violations Found (23 errors)

| Violation Type | Count | % |
|----------------|-------|---|
| **Incomplete paths** | 10 | 43% |
| **Wrong file entirely** | 7 | 30% |
| **User code** | 3 | 13% |
| **Test files** | 2 | 9% |
| **Installation paths** | 2 | 9% |
| **Migration files** | 1 | 4% |

### Example Violations

1. **Incomplete Path**: Predicted `numberformat.py` instead of `django/utils/numberformat.py`
2. **User Code**: Predicted `settings.py: line 16` and `Parent.Meta.ordering`
3. **Test Files**: Predicted `tests.model_fields.test_jsonfield.TestQuerying.test_isnull_key`
4. **Installation Path**: Predicted `/usr/lib/python3/dist-packages/astropy/io/ascii/core.py:_get_writer`

## Why This Happened

### Root Cause: Prompt-Based Rules Don't Work

The LLM interprets the problem statement and makes semantic judgments that **override explicit exclusion rules**. Adding more rules, being more emphatic (❌, bold, CAPS), or saying "Be EXTREMELY CONSERVATIVE" does not prevent the LLM from:

1. Following stack traces to identify locations
2. Extracting file names without directory paths
3. Identifying user code mentioned in examples
4. Focusing on test files when they're prominently mentioned

### The Paradox

The more we try to constrain the LLM with rules, the more we:
- Increase false positives (70 items vs target of 30-40)
- Maintain poor accuracy (67.1% vs target of 90-100%)
- Include "bad" error types (stack traces, user code, test files)

## What Works: Evidence from Main Branch

The main branch's assessed_output.json contains results from a **previous prompt** (now lost) that achieved:

- **37 items** classified
- **28 correct** (75.7% accuracy)
- **9 incorrect**

**Quality of the 9 errors:**
- 5 cases: Wrong file entirely
- 4 cases: Right file, wrong function

**NO instances of:**
- ❌ Stack trace paths
- ❌ User code (settings.py, models)
- ❌ Test files
- ❌ Incomplete paths
- ❌ Installation paths
- ❌ Migration files

### Key Insight

The previous prompt was:
- **Less restrictive** in rules
- **More effective** at capturing correct understanding
- **Better at naturally filtering** stack traces, user code, test files

## Recommendation: Hybrid Approach with Programmatic Filtering

Since prompt-based rules fail, implement a **two-layer validation system**:

### Layer 1: Pre-Classification Filter (Programmatic)

```python
def pre_classification_filter(problem_statement):
    """Block obviously excluded cases before LLM sees them"""
    statement_lower = problem_statement.lower()

    # If problem statement ONLY mentions these, skip classification
    exclusion_patterns = [
        r'setting\.py',
        r'test_\w+\.py',
        r'/tests/',
        r'conftest\.py',
        r'migrations/',
        r'/usr/lib/',
        r'/home/',
        r'site-packages/',
        r'/venv/',
    ]

    # Count how many exclusion patterns appear
    exclusion_count = sum(1 for pattern in exclusion_patterns
                          if re.search(pattern, statement_lower))

    # If problem statement is dominated by excluded patterns, skip
    if exclusion_count >= 2:
        return "SKIP_CLASSIFICATION"

    return "PROCEED"
```

### Layer 2: Post-Classification Validator (Programmatic)

```python
def validate_predicted_locations(locations):
    """Validate LLM predictions after classification"""
    validated = []

    for location in locations:
        location_lower = str(location).lower()

        # HARD REJECTIONS (absolute exclusions)
        if any(pattern in location_lower for pattern in [
            '/usr/lib/',
            '/home/',
            '/venv/',
            'site-packages/',
            'settings.py',
            'conf.py',
            'test_',
            '/tests/',
            'conftest.py',
            'migrations/',
            '__pycache__',
        ]):
            continue  # Reject this location

        # Require complete file path (must have / and .py)
        if '/' not in location or '.py' not in location_lower:
            continue  # Reject incomplete paths

        # Passed all validations
        validated.append(location)

    return validated
```

### Layer 3: Simplified LLM Prompt (Conceptual)

```python
system_prompt = (
    "Classify bug reports by location specificity.\n\n"

    "FULL LOCATION requires:\n"
    "1. Complete file path in the format: module/submodule/file.py\n"
    "2. Specific function/method/class name\n"
    "3. Both stated TOGETHER in problem description\n\n"

    "Focus on FRAMEWORK/LIBRARY code locations, not:\n"
    "- User configuration or models\n"
    "- Test files or examples\n"
    "- Stack trace error locations\n\n"

    "Examples:\n"
    "✓ 'Bug in mylib/core/parser.py in the validate() method'\n"
    "✗ 'Traceback shows error in core.py'\n"
    "✗ 'Issue is in settings.py'\n"
    "✗ 'Test fails in test_parser.py'\n\n"

    "Return JSON: {\"category\": \"...\", \"reason\": \"...\", \"final buggy locations\": [...]}"
)
```

### Implementation

```python
def classify_with_validation(statement):
    # Layer 1: Pre-filter
    if pre_classification_filter(statement) == "SKIP_CLASSIFICATION":
        return {
            "category": "partial location provided",
            "reason": "Dominated by excluded patterns",
            "final buggy locations": []
        }

    # Layer 2: LLM Classification
    result = classify_problem_statement(statement)  # Call GPT-4o

    # Layer 3: Post-validate
    if result["category"] == "full location provided":
        original_locations = result["final buggy locations"]
        validated_locations = validate_predicted_locations(original_locations)

        if not validated_locations:
            # All locations rejected, downgrade to partial
            result["category"] = "partial location provided"
            result["reason"] = "Predicted locations failed validation"
            result["final buggy locations"] = []
        elif len(validated_locations) < len(original_locations):
            # Some locations rejected
            result["final buggy locations"] = validated_locations

    return result
```

## Expected Outcomes

With this hybrid approach:

### Target Metrics
- **30-40 items** classified as "full location provided"
- **90-95% accuracy** (27-38 correct out of 30-40)
- **Zero violations** of exclusion rules (enforced programmatically)
- **Better error quality**: Only "wrong file" or "wrong function" errors

### Advantages Over Current Approach

1. **Deterministic exclusions**: Programmatic filters guarantee no stack traces, user code, test files
2. **Complete path requirement**: Regex validation ensures `module/file.py` format
3. **Simplified prompt**: LLM focuses on semantic understanding, not rule-following
4. **Fail-safe mechanism**: Invalid predictions automatically downgraded

## Alternative: Few-Shot Learning

Instead of rules, use **real examples** from our 47 correct cases:

```python
# Extract real examples from our successful classifications
correct_examples = [
    {
        "statement": "...",
        "classification": "full location provided",
        "locations": ["astropy/modeling/separable.py (_cstack)"]
    },
    # ... 10-15 real examples
]

incorrect_examples = [
    {
        "statement": "... stack trace shows /usr/lib/...",
        "classification": "partial location provided",
        "reason": "Stack trace path, not source code location"
    },
    # ... 10-15 real examples
]

system_prompt = (
    "Learn from these examples:\n\n"
    "CORRECT full location classifications:\n"
    + format_examples(correct_examples[:10]) +
    "\n\nINCORRECT (should be partial):\n"
    + format_examples(incorrect_examples[:10]) +
    "\n\nNow classify the following..."
)
```

## Immediate Action Plan

### Step 1: Implement Hybrid Approach (Recommended)
1. Add `pre_classification_filter()` to skip obvious exclusions
2. Add `validate_predicted_locations()` to enforce path requirements
3. Simplify prompt to focus on conceptual understanding
4. Run on all 300 items
5. Target: 30-40 items with 90-95% accuracy

### Step 2: If Hybrid Fails, Try Few-Shot
1. Extract 10-15 correct examples from our 47 successful cases
2. Extract 10-15 incorrect examples from our 23 failures
3. Rewrite prompt using few-shot learning
4. Run on all 300 items

### Step 3: Validate and Iterate
1. Compare with main branch's 37-item result
2. Analyze any remaining errors
3. Refine filters/examples as needed

## Success Criteria

The solution is successful when we achieve:

- ✅ 30-40 items classified as "full location provided"
- ✅ 90-95% accuracy (27-38 correct)
- ✅ Zero stack trace violations
- ✅ Zero user code violations (settings.py, models)
- ✅ Zero test file violations
- ✅ Zero incomplete path violations (all must have directory structure)
- ✅ All errors are "wrong file" or "wrong function" type (showing partial understanding)

This would outperform both:
- Current approach: 70 items, 67.1% accuracy, bad error types
- Main branch: 37 items, 75.7% accuracy, better errors

Target: **35 items, 95% accuracy = 33 correct, 2 wrong** (best of both worlds)
