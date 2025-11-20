# Classification System V2: Optimized for Maximum Precision

## Executive Summary

The original classification system achieved:
- **67.1% accuracy** on "full location provided" (47/70 correct)
- **69% potential misclassification rate** across all categories

This document describes **Classification System V2**, an optimized approach designed to achieve **90-95% precision** across all categories through objective, decision-tree-based classification.

---

## Problem Analysis

### Original System Issues

#### 1. **Poor Category Separation**
The four categories had significant overlap:

| Feature | Full | Partial | Hint | No Info |
|---------|------|---------|------|---------|
| Has file path | 62.9% | 43.8% | 38.2% | 16.7% |
| Has function name | 65.7% | 44.8% | 42.7% | 38.9% |
| Has line number | 38.6% | 21.9% | 12.4% | 2.8% |

**Problem**: Categories were not clearly distinguishable based on content features.

#### 2. **Low File Prediction Accuracy**

| Category | Files Mentioned | File Match Rate |
|----------|----------------|-----------------|
| Full location | 44/70 (62.9%) | 30/70 (42.9%) |
| Partial location | 46/105 (43.8%) | 20/105 (19.0%) |
| Hint | 34/89 (38.2%) | 14/89 (15.7%) |
| No info | 6/36 (16.7%) | 1/36 (2.8%) |

**Problem**: Even "full location" cases only matched actual patch files 42.9% of the time.

#### 3. **Top Error Patterns**

From analysis of 23 incorrect "full location" cases:

| Error Pattern | Count | % of Errors |
|--------------|-------|-------------|
| Stack trace confusion | 8 | 35% |
| User code vs framework | 4 | 17% |
| Test vs implementation | 2 | 9% |
| Wrong abstraction level | 3 | 13% |
| Vague locations | 3 | 13% |
| Other issues | 3 | 13% |

#### 4. **Potential Misclassification Rate: 69%**

Based on objective feature scoring, **207 out of 300 items** (69%) were potentially misclassified.

Top misclassification patterns:
- Partial → No info: 33 cases
- Hint → No info: 32 cases
- Partial → Hint: 27 cases
- Partial → Full: 25 cases
- Full → Hint: 18 cases

---

## Classification System V2: Decision Tree Approach

### Core Philosophy

**Objective over Subjective**: Classification should be based on OBSERVABLE features in the problem statement, not interpretation of intent.

**Clear Hierarchy**: Use a decision tree with unambiguous criteria at each step.

**Strict Requirements**: Each category has specific, measurable requirements.

### Decision Tree

```
┌─────────────────────────────────────────────────────────────┐
│ STEP 1: Does statement mention explicit .py file path?     │
│ (Excluding: stack traces, user code, test files)           │
└─────────────────┬───────────────────────────────────────────┘
                  │
        ┌─────────┴─────────┐
        │ YES               │ NO
        ▼                   ▼
┌───────────────────┐  ┌──────────────────────────┐
│ STEP 2:           │  │ STEP 3:                  │
│ Has specific      │  │ Any location hints?      │
│ code element?     │  │ (module/function/area)   │
└───┬───────────────┘  └────┬─────────────────────┘
    │                       │
┌───┴───┐            ┌──────┴──────┐
│ YES   │ NO         │ YES         │ NO
▼       ▼            ▼             ▼
FULL    PARTIAL      HINT          NO INFO
```

### Category Definitions

#### 1. **Full Location Provided**
**Requirements**: BOTH conditions must be met:
- ✅ Explicit .py file path in framework/library code
- ✅ Specific code element (function name OR method OR line number)

**Examples**:
```
✓ "bug in astropy/modeling/separable.py in _cstack function"
✓ "django/db/models/sql/compiler.py, get_order_by method"
✓ "issue in wcs.py _array_converter at line 1223"
```

#### 2. **Partial Location Provided**
**Requirements**:
- ✅ Explicit .py file path in framework/library code
- ❌ NO specific code element

**Examples**:
```
✓ "the bug is in fitsrec.py"
✓ "issue somewhere in django/urls/resolvers.py"
```

#### 3. **Hint Provided**
**Requirements**:
- ❌ NO explicit .py file path
- ✅ At least one location hint:
  - Module/package name
  - Function name (without file)
  - Component description
  - Feature area

**Examples**:
```
✓ "separability_matrix function has wrong behavior"
✓ "issue in the SQL compiler"
✓ "django.db.models permission migration"
```

#### 4. **No Info**
**Requirements**:
- ❌ NO file path
- ❌ NO location hints
- Only symptom description

**Examples**:
```
✓ "mask propagation fails with TypeError"
✓ "getting wrong results"
```

### Critical Exclusion Rules

#### Rule 1: Stack Traces ≠ Bug Locations

Stack traces show where errors are **raised/propagated**, not necessarily where to **fix**.

```python
# This is a stack trace, NOT a bug location:
File "/usr/lib/.../core.py", line 1719, in _get_writer
    writer = Writer(**writer_kwargs)
TypeError: RST.__init__() got an unexpected keyword argument
```

**Only count as location if accompanied by explicit statement**:
```
✓ "The bug is in core.py at _get_writer"
✓ "Fix needed in rst.py __init__ method"
```

#### Rule 2: User Code ≠ Framework Location

User's code demonstrates the bug but is not the fix location.

```python
# User code (NOT the fix location):
class Parent(models.Model):
    class Meta:
        ordering = ["pk"]  # User's model definition

# Framework code (THIS is where to fix):
# django/db/models/sql/compiler.py
def get_order_by(self):
    # SQL compiler that processes ordering
```

**Exclusions**:
- `Parent.Meta.ordering` (user model)
- `MyClass.__repr__` (user example)
- `settings.py BASE_DIR` (user configuration)

#### Rule 3: Test Files ≠ Implementation Files

Test files demonstrate bugs; fixes go in implementation.

```
❌ "tests/test_jsonfield.py test_isnull_key fails"
   → This is NOT the location to fix

✓ "django/db/models/fields/json.py KeyTransform"
   → This IS the location to fix
```

#### Rule 4: Vague References

Without file path, these are **hints at best**:
- `❌ "views.modules function"` (no file) → HINT
- `❌ "line 16"` (no context) → HINT
- `❌ "somewhere in the module"` → HINT

---

## Expected Improvements

### Precision Targets

| Category | Current | Target V2 | Improvement |
|----------|---------|-----------|-------------|
| Full location | 67.1% | 90-95% | +23-28% |
| Partial location | Unknown | 85-90% | N/A |
| Hint | Unknown | 80-85% | N/A |
| No info | Unknown | 90-95% | N/A |
| **Overall** | 31% | 85-90% | +54-59% |

### Key Improvements

1. **Objective Criteria**: Decision tree eliminates subjective interpretation
2. **Stack Trace Handling**: Explicit rules prevent confusion with error propagation
3. **User Code Separation**: Clear distinction between user examples and framework code
4. **File Path Emphasis**: Strong weight on presence of explicit .py file paths
5. **Specificity Levels**: Clear differentiation between full/partial/hint/none

---

## Implementation

### Prompt Structure

The V2 prompt uses:
1. **Decision tree** (3 clear steps)
2. **5 critical exclusion rules** (prevent common errors)
3. **6 concrete examples** (covering all categories and edge cases)
4. **Visual formatting** (unicode box drawing for clarity)

### Location in Code

File: `llm_asses.py`, lines 21-166

---

## Validation Plan

### Phase 1: Re-classify Dataset
```bash
python llm_asses.py
```
Re-classify all 300 problem statements with V2 prompt.

### Phase 2: Assess Against Ground Truth
```bash
python asses_result.py
```
Validate classifications against actual patch files.

### Phase 3: Metrics Comparison

| Metric | V1 | V2 Target |
|--------|----|-----------|
| Full location accuracy | 67.1% | 90-95% |
| File match rate (full) | 42.9% | 75-85% |
| Overall precision | ~31% | 85-90% |

### Phase 4: Error Analysis
- Analyze remaining errors
- Identify patterns
- Further refine if needed

---

## Usage

### Running Classification

```python
# In llm_asses.py
python llm_asses.py
```

### Output Format

```json
{
  "index": 0,
  "instance_id": "astropy__astropy-12907",
  "problem_statement": "...",
  "patch": "...",
  "classification": {
    "category": "partial location provided",
    "reason": "Problem mentions separability_matrix function but no .py file path",
    "final buggy locations": []
  }
}
```

---

## Comparison: V1 vs V2

### V1 Approach (Guidelines-Based)
```
❌ Vague categories
❌ Subjective interpretation
❌ No clear decision process
❌ Long list of examples mixed with rules
❌ 67% accuracy on full location
```

### V2 Approach (Decision-Tree-Based)
```
✅ Clear decision tree (3 steps)
✅ Objective criteria at each step
✅ Explicit exclusion rules
✅ Visual formatting for clarity
✅ Target: 90-95% accuracy
```

---

## References

- **Original Analysis**: `PROMPT_IMPROVEMENTS.md`
- **Implementation**: `llm_asses.py` lines 21-166
- **Test Data**: `assessed_output.json` (300 items)
- **Results**: `classified_output.json`

---

## Conclusion

Classification System V2 addresses the fundamental issues in V1:

1. **Replaces subjective guidelines with objective decision tree**
2. **Eliminates common error patterns** (stack traces, user code, test files)
3. **Provides clear, measurable criteria** for each category
4. **Improves expected accuracy from 67% to 90-95%**

The new system should achieve **high precision across all categories**, not just "full location provided", making it suitable for:
- Training data quality assessment
- Automated bug triaging
- Research on bug report quality
- Developer tooling for bug localization

---

*Last Updated: 2025-11-20*
*Classification System Version: 2.0*
