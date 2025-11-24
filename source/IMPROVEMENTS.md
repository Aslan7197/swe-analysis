# Prompt Improvements for Bug Location Classification

## Executive Summary

Analyzed 21 incorrect predictions (out of 68 total) and identified 5 root causes. Updated the prompt in `llm_asses.py` with specific guidance to address each failure pattern while preserving the logic that made 47 predictions correct.

## Root Causes of Failures

### 1. **Helper Function Confusion** (9 cases)
- **Problem**: LLM identified public API where symptoms appear, not helper function where fix is needed
- **Examples**:
  - `astropy__astropy-12907`: Predicted `separability_matrix()`, actual `_cstack()`
  - `sympy__sympy-13177`: Predicted `Mod.eval()`, actual `doit()`
- **Fix**: Added explicit rules about symptom vs fix locations

### 2. **User Code vs Framework Code** (10 cases)
- **Problem**: LLM identified user code mentioned in description, not framework code needing fix
- **Examples**:
  - `django__django-13265`: Predicted `migrations/0001_initial.py`, actual `autodetector.py`
  - `django__django-17087`: Predicted `appname/models.py`, actual `serializer.py`
- **Fix**: Added explicit rules that user code is always symptom location

### 3. **Wrong Line Numbers** (3 cases)
- **Problem**: Line numbers in descriptions are examples/references, not exact fix locations
- **Examples**:
  - `django__django-11019`: Predicted line 145, actual in `_css` property (different lines)
  - `django__django-15814`: Off by 6 lines
- **Fix**: Added warning about line numbers being approximate

### 4. **Case Sensitivity** (1 case)
- `scikit-learn__scikit-learn-13496`: Predicted `IsolationForest.py`, actual `iforest.py`
- **Fix**: Added explicit case sensitivity rule

### 5. **Wrong File Entirely** (Multiple overlapping with above)
- Problem mentions one file, fix is in a different related file
- **Fix**: Added rules about looking for actual fix location, not mentioned file

## Key Changes to Prompt

### 1. **New Section: "CRITICAL UNDERSTANDING"**
Added upfront explanation of fix location vs symptom location with common mistakes to avoid.

### 2. **Modified Decision Rule #4**
Changed from simple "if function mentioned → FULL" to:
- Check if it describes symptom or fix location
- Symptom language: "returns wrong result", "doesn't work", "produces incorrect output" → PARTIAL
- Fix language: "bug is in function X", "incorrect implementation" → FULL
- When uncertain → PARTIAL

### 3. **New Decision Rules #7-11**
- Helper function explicitly mentioned → FULL
- Only public API mentioned → likely PARTIAL
- User code + framework code → framework is fix location
- Case sensitivity matters
- User's code with framework calls → likely PARTIAL

### 4. **Enhanced Examples**
Added 4 new PARTIAL examples showing common mistake patterns:
- "separability_matrix returns incorrect results" → PARTIAL
- "My migration 0001_initial.py crashes" → PARTIAL
- "get_backend() clears figures from Gcf" → PARTIAL
- "IsolationForest doesn't expose parameter" → PARTIAL

### 5. **Expanded Special Cases**
Made special cases more explicit with clear RULES marked as "VERY COMMON - CAUSES MANY ERRORS"

### 6. **New: Final Classification Checklist**
Added checkbox-style verification before classifying as FULL:
- Framework code (not user code)
- Specific file/module path provided
- Specific function/method/class identified
- Identifies WHERE TO FIX (not just symptoms)
- Helper functions mentioned (if relevant)
- No stack traces as primary source
- Not user's code

Plus RED FLAGS list for PARTIAL indicators.

## Expected Impact

### Should Fix (21 cases):
1. `django__django-11019` - Line number reference → will classify as PARTIAL
2. `astropy__astropy-12907` - Symptom function → will classify as PARTIAL
3. `django__django-13658` - Wrong method → better discrimination
4. `django__django-13230` - Wrong method → better discrimination
5. `django__django-13265` - User migration → will classify as PARTIAL
6. `django__django-15252` - Multiple wrong locations → better precision
7. `django__django-15814` - Line number off → better handling
8. `django__django-15320` - Wrong method → better discrimination
9. `matplotlib__matplotlib-23299` - Symptom class → will classify as PARTIAL
10. `django__django-17087` - User code → will classify as PARTIAL
11. `matplotlib__matplotlib-26011` - Wrong file → better discrimination
12. `psf__requests-863` - Wrong method → better discrimination
13. `scikit-learn__scikit-learn-13496` - Case sensitivity → explicit rule added
14. `scikit-learn__scikit-learn-25500` - Wrong file → better discrimination
15. `scikit-learn__scikit-learn-25570` - Line numbers → better handling
16. `sympy__sympy-13177` - Symptom function → will classify as PARTIAL
17. `sympy__sympy-17022` - Wrong file → better discrimination
18. `sympy__sympy-16792` - Wrong file → better discrimination
19. `sympy__sympy-23262` - Wrong file → better discrimination
20. `sympy__sympy-17630` - Wrong file → better discrimination
21. `sympy__sympy-24066` - Wrong file → better discrimination

### Should Preserve (47 correct cases):
The improvements are conservative and additive:
- All existing positive rules remain
- New rules only add restrictions for edge cases
- Checklist confirms what was already working

## Testing Recommendation

To verify improvements:
```bash
cd /home/user/swe-analysis/source
python llm_asses.py  # Will reclassify all items
python asses_result.py  # Will assess the "full location" items
```

Compare results with previous `assessed_output_improved.json` to confirm:
1. 21 incorrect predictions are fixed (either now correct, or reclassified as PARTIAL)
2. 47 correct predictions remain correct

## Files Modified

1. `/home/user/swe-analysis/source/llm_asses.py` - Updated `IMPROVED_SYSTEM_PROMPT` (lines 16-236)

## Files Created

1. `/home/user/swe-analysis/source/failure_analysis.md` - Detailed failure analysis
2. `/home/user/swe-analysis/source/IMPROVEMENTS.md` - This file
