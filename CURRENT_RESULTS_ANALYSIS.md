# Current Results Analysis - 67.1% Accuracy

## Executive Summary

**Current Performance:**
- **70 items** classified as "full location provided"
- **47 correct** (67.1% accuracy)
- **23 incorrect** (32.9% error rate)

**Comparison with Main Branch:**
| Branch | Items | Correct | Accuracy | Error Quality |
|--------|-------|---------|----------|---------------|
| **Main (previous)** | 37 | 28 | **75.7%** | Better (mostly wrong function) |
| **Current** | 70 | 47 | **67.1%** | Worse (includes stack traces, user code) |

## Key Finding

The ultra-conservative prompt with 10 ABSOLUTE EXCLUSION rules is **NOT working**. Despite explicit exclusions with ❌ symbols, the LLM is still classifying items that violate these rules.

## Error Pattern Breakdown

| Error Pattern | Count | % of Errors | Violates Rule |
|--------------|-------|-------------|---------------|
| **Incomplete paths** | 10 | 43% | Rule #1: "Complete file path with directory" |
| **Wrong file entirely** | 7 | 30% | General accuracy issue |
| **User code** | 3 | 13% | Rule #3: "Framework/library code ONLY" |
| **Test files** | 2 | 9% | Exclusion: "test_, tests/, conftest.py" |
| **Installation paths** | 2 | 9% | Exclusion: "/usr/lib/, /home/, /venv/" |
| **Migration files** | 1 | 4% | Exclusion: "migrations/" |

**Note:** Some cases violate multiple rules (counted separately above)

## Detailed Error Examples

### 1. Incomplete Paths (10 cases - 43%)

**Example: django__django-16046**
- **Predicted:** `numberformat.py`
- **Actual:** `django/utils/numberformat.py`
- **Violation:** Missing directory structure despite Rule #1 requiring "complete file path with directory"

**Example: astropy__astropy-14182**
- **Predicted:** `/usr/lib/python3/dist-packages/astropy/io/ascii/core.py:_get_writer`, `RST.__init__()`
- **Actual:** `astropy/io/ascii/rst.py`
- **Violations:**
  - Installation path (not source path)
  - Missing file path for `RST.__init__()`

### 2. User Code (3 cases - 13%)

**Example: django__django-12470**
- **Predicted:** `Parent.Meta.ordering`
- **Actual:** `django/db/models/sql/compiler.py`
- **Violation:** Identified user model definition instead of framework code

**Example: django__django-15388**
- **Predicted:** `settings.py: line 16`, `settings.py: line 57`
- **Actual:** `django/template/autoreload.py`
- **Violation:** Identified user configuration file despite exclusion rule

### 3. Test Files (2 cases - 9%)

**Example: django__django-13757**
- **Predicted:** `tests.model_fields.test_jsonfield.TestQuerying.test_isnull_key`
- **Actual:** `django/db/models/fields/json.py`
- **Violation:** Identified test file despite exclusion rule "test_, tests/"

### 4. Installation Paths (2 cases - 9%)

**Example: astropy__astropy-14182**
- **Predicted:** `/usr/lib/python3/dist-packages/astropy/io/ascii/core.py:_get_writer`
- **Actual:** `astropy/io/ascii/rst.py`
- **Violation:** Installation path despite exclusion "❌ Paths with /usr/lib/"

### 5. Wrong File Entirely (7 cases - 30%)

**Example: django__django-12708**
- **Predicted:** `django/db/backends/base/schema.py line 378 in _delete_composed_index()`
- **Actual:** `django/db/backends/base/schema.py (alter_index_together)`
- **Issue:** Right file, but wrong function (identified helper function instead of caller)

**Example: django__django-12184**
- **Predicted:** `views.modules function`
- **Actual:** `django/urls/resolvers.py`
- **Issue:** Vague reference, completely wrong file

## Why the Ultra-Conservative Prompt Failed

### Problem: LLM is Ignoring Explicit Rules

Despite having 10 ABSOLUTE EXCLUSION rules with ❌ symbols, the LLM still classified:

1. ❌ **Installation paths:** `/usr/lib/python3/dist-packages/...` (2 cases)
2. ❌ **User code:** `settings.py`, `Parent.Meta.ordering` (3 cases)
3. ❌ **Test files:** `tests.model_fields.test_jsonfield...` (2 cases)
4. ❌ **Incomplete paths:** `numberformat.py` without directory (10 cases)
5. ❌ **Migration files:** (1 case)

### Root Cause

**Prompt-based exclusions are ineffective.** The LLM interprets the problem statement and makes judgments that override the exclusion rules. Simply adding more rules or making them more emphatic (with ❌, bold, etc.) does not work.

## Main Branch Comparison - Better Results

The main branch achieved **75.7% accuracy** with better error quality:

**Main Branch Errors (9 total):**
- 5 cases: Wrong file entirely
- 4 cases: Right file, wrong function

**No instances of:**
- ❌ Stack trace paths
- ❌ User code (settings.py, models)
- ❌ Test files
- ❌ Incomplete paths
- ❌ Migration files

**This is MUCH BETTER error quality** - all errors show partial understanding (right general area or right file).

## Critical Insight

The main branch's previous prompt was:
- **Less restrictive** than our ultra-conservative prompt
- **More effective** at filtering out bad cases
- **Better quality** errors when wrong

Our current approach of adding more exclusion rules has made things worse:
- 70 items vs 37 items (too many false positives)
- 67.1% vs 75.7% accuracy (worse performance)
- Worse error quality (includes all the "bad" types)

## What This Tells Us

### The Problem with Current Strategy

1. **Adding more exclusion rules doesn't work** - LLM ignores them
2. **Being more emphatic doesn't work** - ❌ symbols, bold text, etc. are ineffective
3. **Conservative framing doesn't work** - "Be EXTREMELY CONSERVATIVE" is ignored

### What Actually Matters

The main branch's prompt achieved better results with a **different approach** that:
- Captured the right conceptual understanding
- Filtered out stack traces, user code, test files naturally
- Had fewer but higher-quality classifications

## Recommendations

### Option 1: Find and Replicate Main Branch's Prompt

**Action:** Investigate git history to find the exact prompt that produced the 37-item, 75.7% accuracy result.

**Why:** That prompt demonstrably worked better than our current approach.

### Option 2: Two-Step Hybrid Approach

Since prompt-based rules don't work, use **programmatic filtering**:

```python
def pre_filter(problem_statement):
    """Filter out cases before LLM classification"""
    # Regex patterns for exclusions
    if re.search(r'/(usr|home|venv)/|site-packages/', problem_statement):
        return "EXCLUDE"  # Installation paths
    if re.search(r'settings\.py|conf\.py|migrations/', problem_statement):
        return "EXCLUDE"  # User/generated code
    if re.search(r'test_|/tests/|conftest\.py', problem_statement):
        return "EXCLUDE"  # Test files
    return "ALLOW"

def post_validate(predicted_locations):
    """Validate LLM predictions"""
    for location in predicted_locations:
        if '/' not in location or '.py' not in location:
            return "REJECT"  # Incomplete path
        if '/usr/lib/' in location or 'site-packages/' in location:
            return "REJECT"  # Installation path
    return "ACCEPT"
```

### Option 3: Few-Shot Learning with Actual Examples

Instead of synthetic examples, use **real examples** from the 47 correct cases:

```
Here are examples from our dataset of correct "full location" classifications:
✓ "The bug is in astropy/modeling/separable.py in the _cstack function"
✓ "Issue in django/db/models/sql/compiler.py in the get_order_by method"

And examples that should NOT be classified as full:
✗ "Traceback shows: File /usr/lib/python3/..."
✗ "Error in settings.py"
✗ "Test file: tests/test_foo.py"
```

## Next Steps

1. **Immediate:** Check git history to find main branch's original prompt
2. **Short-term:** Implement Option 2 (hybrid approach) with programmatic filtering
3. **Long-term:** Refine prompt using few-shot learning from actual correct cases

## Target Metrics

Based on main branch's performance, target:
- **30-40 items** classified as "full location provided"
- **90-95% accuracy** (27-38 correct)
- **Zero "bad" error types** (no stack traces, user code, test files, installation paths)
- **Accept "wrong function" errors** if file is correct (shows partial understanding)

This would give us 27-38 correctly identified full locations with high confidence, which is better than the current 47 correct with 23 errors.
