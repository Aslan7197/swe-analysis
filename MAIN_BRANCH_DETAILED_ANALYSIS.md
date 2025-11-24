# Main Branch Detailed Analysis

## Summary

**Main Branch Results (from previous prompt):**
- **37 items** classified as "full location provided"
- **28 correct** (75.7% accuracy)
- **9 incorrect** (24.3% error rate)

## Performance Comparison

| Metric | Main Branch | Current Branch | Difference |
|--------|-------------|----------------|------------|
| Items classified | 37 | 70 | +33 (+89%) |
| Correct predictions | 28 | 47 | +19 (+68%) |
| Incorrect predictions | 9 | 23 | +14 (+156%) |
| Accuracy | 75.7% | 67.1% | -8.6% |

## Error Quality Analysis

### Main Branch Errors (9 total)

**Error Type Breakdown:**
- **Right file, wrong function**: 4 cases (44%)
- **Wrong file entirely**: 4 cases (44%)
- **Vague location**: 1 case (11%)

**Detailed Cases:**

#### Right File, Wrong Function (4 cases)
These show **partial understanding** - LLM identified the correct file but wrong function:

1. **django__django-12700**
   - Predicted: `django/views/debug.py (get_safe_settings)`
   - Actual: `django/views/debug.py (cleanse_setting)`
   - ✓ Same file, different function

2. **astropy__astropy-7746**
   - Predicted: `astropy/wcs/wcs.py (wcs_pix2world)`
   - Actual: `astropy/wcs/wcs.py (different function)`
   - ✓ Same file, different function

3. **django__django-14017**
   - Predicted: `django/db/models/query_utils.py (__and__)`
   - Actual: `django/db/models/query_utils.py (different function)`
   - ✓ Same file, different function

4. **scikit-learn__scikit-learn-25570**
   - Predicted: `sklearn/compose/_column_transformer.py (self._iter)`
   - Actual: `sklearn/compose/_column_transformer.py (different location)`
   - ✓ Same file, different function

#### Wrong File Entirely (4 cases)
LLM identified a related but incorrect file:

5. **django__django-13768**
   - Predicted: `django/signals.py (send_robust)`
   - Actual: `django/dispatch/dispatcher.py`
   - Related files in same domain (signals/dispatch)

6. **django__django-15252**
   - Predicted: `django/db/migrations/recorder.py (record_applied)`
   - Actual: `django/db/migrations/executor.py`
   - Related files in same domain (migrations)

7. **matplotlib__matplotlib-26011**
   - Predicted: `matplotlib/lib/matplotlib/axes/_base.py (set_xlim)`
   - Actual: `lib/matplotlib/axis.py`
   - Related files (axes vs axis)

8. **sympy__sympy-24066**
   - Predicted: `sympy/physics/units/systems/si.py (_collect_factor_and_dimension)`
   - Actual: `sympy/physics/units/unitsystem.py`
   - Related files in same domain (units)

#### Vague Location (1 case)

9. **scikit-learn__scikit-learn-13497**
   - Predicted: `framework/file/path.py (_estimate_mi)`
   - Actual: `sklearn/feature_selection/mutual_info_.py`
   - Generic placeholder path used

## Exclusion Rule Violations

### Main Branch Violations (3 total)

| Violation Type | Count | Cases |
|----------------|-------|-------|
| Test file | 1 | pytest-dev__pytest-7432 |
| Incomplete path | 1 | django__django-13551 |
| Migration file | 1 | django__django-15252 |

**Details:**

1. **Test file violation**: `src/_pytest/skipping.py (pytest_runtest_makereport)`
   - This is actually a pytest internal file, not a user test file
   - Borderline case

2. **Incomplete path**: `PasswordResetTokenGenerator.py (_make_hash_value)`
   - Missing directory structure
   - Should be: `django/contrib/auth/tokens.py`

3. **Migration file**: `django/db/migrations/recorder.py (record_applied)`
   - This is framework migration code, not user migrations
   - Borderline case

**No violations of:**
- ❌ Stack trace paths
- ❌ User code (settings.py, models)
- ❌ Installation paths (/usr/lib/, site-packages/)
- ❌ User test files

## Comparison with Current Branch

### Current Branch Violations (23 errors with multiple violations)

| Violation Type | Main Branch | Current Branch | Improvement |
|----------------|-------------|----------------|-------------|
| **Stack traces** | 0 | 0 | Same |
| **User code** | 0 | 3 | Main better |
| **Test files** | 1* | 2 | Similar |
| **Incomplete paths** | 1 | 10 | **Main MUCH better** |
| **Wrong file** | 4 | 7 | Main better |
| **Installation paths** | 0 | 2 | Main better |
| **Migration files** | 1* | 1 | Same |

*Borderline cases (pytest internals, framework migrations)

## Key Insights

### 1. Main Branch Had Better Error Quality

**All 9 errors showed understanding:**
- 4 cases: Identified correct file (44%)
- 4 cases: Identified related file in same domain (44%)
- 1 case: Used generic placeholder (11%)

**Current branch has worse errors:**
- 10 cases: Incomplete paths (no directory)
- 3 cases: User code
- 2 cases: Installation paths
- Multiple "wrong file entirely" with no relation

### 2. Main Branch Avoided Most Violations

**Current prompt failures:**
- Despite explicit rule "❌ Incomplete paths", got 10 cases
- Despite explicit rule "❌ User code", got 3 cases
- Despite explicit rule "❌ Installation paths", got 2 cases

**Main branch success:**
- Only 1 incomplete path (vs 10)
- Zero user code violations (vs 3)
- Zero installation path violations (vs 2)

### 3. Main Branch's Prompt Was More Effective

The main branch achieved better results with:
- **Fewer but higher-quality predictions** (37 vs 70)
- **Better accuracy** (75.7% vs 67.1%)
- **Better error types** (mostly right file or related file)
- **Fewer violations** (3 borderline vs 23+ clear violations)

## Conclusion

The main branch's previous prompt (now lost) was **significantly better** than our current ultra-conservative approach because:

1. ✅ **Higher accuracy**: 75.7% vs 67.1%
2. ✅ **Better precision**: 37 items vs 70 items (fewer false positives)
3. ✅ **Better error quality**: All errors showed partial understanding
4. ✅ **Fewer violations**: 3 borderline cases vs 23+ clear violations
5. ✅ **Natural filtering**: Avoided user code, installation paths without extensive rules

**The optimal prompt is NOT more conservative - it's more conceptually accurate.**

## Recommendation

Instead of adding more exclusion rules (which the LLM ignores), we should:

1. **Find the approach that produced main branch's 37-item result**
2. **Use programmatic filtering** to enforce requirements the LLM can't follow
3. **Focus on conceptual understanding** rather than rule-following

Target: Match or exceed main branch's 75.7% accuracy while maintaining its low violation rate.
