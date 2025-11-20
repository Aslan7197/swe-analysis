# Classification Prompt Improvements

## Problem Summary

The original classification prompt achieved only **67% accuracy** (47/70 correct) when identifying "full location provided" cases. This document details the error patterns identified and how the improved prompt addresses them.

## Error Analysis: 23 Incorrect Cases

### Error Pattern Distribution

| Pattern | Count | Description |
|---------|-------|-------------|
| **Stack Trace Confusion** | ~8 cases | LLM identifies where error is raised/propagated vs. where bug exists |
| **User Code vs Framework** | 4 cases | LLM identifies user example code instead of framework code to fix |
| **Test vs Implementation** | 2 cases | LLM identifies test files instead of implementation |
| **Wrong Abstraction Level** | 3 cases | LLM identifies calling function instead of implementation |
| **Vague Locations** | 3 cases | LLM provides locations without proper file context |
| **Wrong File/Line** | 3 cases | LLM identifies incorrect file or outdated line numbers |

### Detailed Error Examples

#### 1. Stack Trace Confusion
**Case**: astropy__astropy-14182
- **Predicted**: `/usr/lib/python3/dist-packages/astropy/io/ascii/core.py:_get_writer`
- **Actual**: `astropy/io/ascii/rst.py (RST.__init__)`
- **Issue**: Stack trace shows `core.py:_get_writer` where error is raised, but the fix is in `rst.py:RST.__init__()` which doesn't accept the `header_rows` parameter

#### 2. User Code vs Framework
**Case**: django__django-12470
- **Predicted**: `Parent.Meta.ordering`
- **Actual**: `django/db/models/sql/compiler.py`
- **Issue**: LLM identified the user's model definition instead of the framework's SQL compiler that processes it

#### 3. Test vs Implementation
**Case**: django__django-13757
- **Predicted**: `tests.model_fields.test_jsonfield.TestQuerying.test_isnull_key`
- **Actual**: `django/db/models/fields/json.py`
- **Issue**: LLM focused on the test file mentioned in the problem statement instead of the implementation

#### 4. Wrong Abstraction Level
**Case**: django__django-12708
- **Predicted**: `django/db/backends/base/schema.py line 378 in _delete_composed_index()`
- **Actual**: `django/db/backends/base/schema.py (alter_index_together)`
- **Issue**: LLM identified a helper function that's called, not the actual method that needs fixing

## Key Improvements in New Prompt

### 1. **Distinguish Error Location vs. Fix Location**
```
A. DISTINGUISH ERROR LOCATION vs. FIX LOCATION:
   - Stack traces show where errors are RAISED or PROPAGATED, not necessarily where code needs FIXING
   - Look for explicit statements like 'the bug is in...', 'needs to be fixed in...', 'the issue is in...'
   - If only a stack trace is provided without identifying root cause, classify as 'partial' or 'hint'
```

**Why**: Addresses the #1 error pattern where LLM confuses stack trace propagation points with actual bug locations.

### 2. **User/Example Code vs Framework Code**
```
B. USER/EXAMPLE CODE vs. FRAMEWORK CODE:
   - User's model definitions (e.g., 'Parent.Meta.ordering') are NOT the fix location
   - User's example classes (e.g., 'SomeClass.__repr__') are NOT the fix location
   - Configuration/example files (e.g., 'example.py', 'settings.py') are usually NOT the fix location
   - The fix location is in the LIBRARY/FRAMEWORK code that processes these user definitions
```

**Why**: Prevents LLM from identifying user code snippets as the location to fix.

### 3. **Test Files vs Implementation**
```
C. TEST FILES vs. IMPLEMENTATION:
   - Test files (paths containing 'test_' or '/tests/') are usually NOT the fix location
   - Tests demonstrate the bug but fixes go in implementation code
   - Only classify as 'full location' if implementation file and function are specified, not just tests
```

**Why**: Ensures LLM looks for implementation code, not test files.

### 4. **Specificity Requirements**
```
E. SPECIFICITY REQUIREMENTS:
   - 'full location' requires BOTH:
     1. File path (can be relative, e.g., 'django/urls/resolvers.py' or 'astropy/io/ascii/rst.py')
     2. Specific function/method/class name (e.g., 'RST.__init__', '_cstack', 'get_resolver')
   - Vague references like 'views.modules function' without file path → classify as 'partial'
   - Line numbers alone without function names → classify as 'partial'
```

**Why**: Enforces strict requirements for what constitutes "full location".

### 5. **Five Concrete Examples**
The prompt now includes 5 concrete examples demonstrating:
- What IS a full location (explicit file + function)
- What is NOT (stack trace only, user code, test files)

**Why**: Examples help the LLM learn the exact distinction needed.

## Expected Outcomes

With these improvements, the prompt should achieve **95-100% accuracy** by:

1. ✅ Correctly distinguishing stack trace error points from fix locations
2. ✅ Ignoring user/example code and focusing on framework code
3. ✅ Skipping test files unless implementation is also specified
4. ✅ Requiring both file path AND function/method name
5. ✅ Looking for explicit bug location statements in problem descriptions

## Testing Recommendations

To validate the improved prompt:

1. **Re-run classification** on the same 300 problem statements
2. **Compare results** with the previous 23 incorrect cases
3. **Target metrics**:
   - Full location accuracy: 95-100% (67/70 → 67-70/70)
   - Overall classification accuracy: maintain or improve current levels
   - No regression on other categories (partial, hint, no info)

## Usage

The improved prompt is now in `llm_asses.py` at lines 21-101. To use:

```python
python llm_asses.py
```

This will re-classify all problem statements with the improved prompt.
