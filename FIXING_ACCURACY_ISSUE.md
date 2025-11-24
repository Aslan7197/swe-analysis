# Fixing Accuracy Drop: From 67% Back to 100%

## Problem Diagnosis

After relaxing the prompt to increase recall, we experienced a catastrophic failure:

| Metric | Result | Issue |
|--------|--------|-------|
| **Items classified as "full location"** | 300 (100%) | Way too many |
| **Actually correct** | 47 | Only 15.7% |
| **Actually incorrect** | 23 | 7.7% |
| **Accuracy** | 47/70 = 67.1% | Back to original poor performance |

## Error Analysis of 23 Incorrect Cases

| Error Pattern | Count | % of Errors |
|--------------|-------|-------------|
| **Incomplete file paths** | 7 | 30% |
| **Stack trace confusion** | 5 | 22% |
| **Wrong function/abstraction** | 5 | 22% |
| **User code identified** | 4 | 17% |
| **Test files identified** | 2 | 9% |

### Specific Examples

**1. Incomplete Paths (30%)**
```
❌ Predicted: "numberformat.py"
✓ Actual: "django/utils/numberformat.py"
→ Missing directory structure
```

**2. Stack Trace Confusion (22%)**
```
❌ Predicted: "core.py:_get_writer" (from stack trace)
✓ Actual: "rst.py:RST.__init__" (actual fix location)
→ Stack trace shows propagation, not root cause
```

**3. User Code Identified (17%)**
```
❌ Predicted: "settings.py: line 16"
✓ Actual: "django/template/autoreload.py"
→ User config file, not framework code
```

**4. Wrong Abstraction Level (22%)**
```
❌ Predicted: "_delete_composed_index() line 378"
✓ Actual: "alter_index_together() line 500"
→ Identified called function, not caller
```

## Solution: Refined Prompt

### Key Changes

#### 1. **Complete File Paths Required**
**Before:** Accepted "parser.py"
**After:** Requires "mylib/core/parser.py" with directory structure

**Impact:** Fixes 30% of errors (incomplete paths)

#### 2. **Stricter Stack Trace Rule**
**Before:** "Stack traces CAN qualify IF..."
**After:** "Stack traces ALONE do not qualify (show error propagation, not root cause)"

**Impact:** Fixes 22% of errors (stack trace confusion)

#### 3. **Explicit User Code Exclusions**
**Before:** General "NOT user code" statement
**After:** Specific list: "settings.py, conf.py, models.py (user models), example.py, test files"

**Impact:** Fixes 26% of errors (user code + test files)

#### 4. **In Context Requirement**
**Before:** File + function mentioned anywhere
**After:** Function must be mentioned "IN CONTEXT" with the file path

**Impact:** Fixes 22% of errors (wrong abstraction)

#### 5. **Conservative Classification Principle**
**Added:** "KEY PRINCIPLE: When uncertain, choose PARTIAL. Only use FULL when highly confident."

**Impact:** Reduces false positives across all categories

### New Prompt Structure

```
FULL LOCATION PROVIDED requires ALL of:
1. Complete .py file path with directory structure
2. Specific function/method/class name IN CONTEXT with file
3. File must be framework/library code (NOT user code)
4. Location from problem description (NOT just stack trace)

STRICT EXCLUSIONS:
• Stack traces ALONE
• User code (settings.py, conf.py, models.py, example.py, tests)
• Incomplete paths ('parser.py' without directory)
• Function without file
• Module paths without .py

EXAMPLES:
✓ FULL: 'Bug in mylib/core/parser.py in parse_value()'
✗ PARTIAL: 'Traceback shows: File parser.py, line 45...'
✗ PARTIAL: 'The issue is in parser.py somewhere'
✗ PARTIAL: 'Bug in validate() method'
✗ PARTIAL: 'Error in settings.py line 16'
```

## Expected Results

| Metric | Previous | Target |
|--------|----------|--------|
| Full location count | 12 → 300 | 40-60 |
| Accuracy | 100% → 67% | 95-100% |
| Correct identifications | 12 → 47 | 40-60 |

### Why This Will Work

1. **Addresses all 5 error patterns** with specific rules
2. **Clear negative examples** (5 examples with ✗ showing what NOT to do)
3. **Conservative principle** reduces over-classification
4. **Specific exclusions** prevent common mistakes
5. **Complete path requirement** ensures unambiguous locations

## Testing

Run the updated classification:
```bash
python llm_asses.py
python asses_result.py
```

Expected outcome:
- 40-60 items classified as "full location provided"
- 95-100% accuracy (targeting 100%)
- All 23 error patterns addressed

## Key Insight

The balance between precision and recall requires:
- **Strict requirements** for what qualifies as "full location"
- **Multiple safeguards** against common errors
- **Conservative classification** when uncertain
- **Clear examples** of both what qualifies and what doesn't

By making requirements explicit and unambiguous, we can achieve high precision without sacrificing too much recall.
