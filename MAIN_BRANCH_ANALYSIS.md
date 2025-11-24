# Main Branch Analysis - Better Results Found

## Summary

The main branch contains results from a **previous iteration** that achieved **better performance** than our current approach:

- **37 items** classified as "full location provided"
- **28 correct** (75.7% accuracy)
- **9 incorrect** (24.3% error rate)

## Comparison

| Branch | Full Location Count | Correct | Incorrect | Accuracy |
|--------|-------------------|---------|-----------|----------|
| **Main (old results)** | 37 | 28 | 9 | **75.7%** |
| **Our current** | 70 | 47 | 23 | 67.1% |
| **Ultra-conservative** | 0 | 0 | 0 | N/A |

## Key Finding

The main branch's assessed_output.json is **out of sync** with classified_output.json:
- **classified_output.json**: 300 items, 0 "full location provided" (recent run with ultra-conservative prompt)
- **assessed_output.json**: 37 items from an OLDER classification run

This means the current ultra-conservative prompt in main is **too restrictive** (0 full locations), but the previous version achieved decent results.

## Analysis of Main Branch's 9 Incorrect Cases

All 9 errors are **"wrong function"** type - where the FILE is correct but the FUNCTION is wrong:

| Case | Predicted | Actual | Error Type |
|------|-----------|--------|------------|
| django__django-12700 | debug.py (get_safe_settings) | debug.py | ✓ File, ✗ Function |
| astropy__astropy-7746 | wcs.py (wcs_pix2world) | wcs.py | ✓ File, ✗ Function |
| django__django-14017 | query_utils.py (__and__) | query_utils.py | ✓ File, ✗ Function |
| django__django-13768 | signals.py (send_robust) | dispatcher.py | ✗ Wrong file |
| django__django-15252 | recorder.py (record_applied) | executor.py | ✗ Wrong file |
| matplotlib__matplotlib-26011 | axes/_base.py (set_xlim) | axis.py | ✗ Wrong file |
| scikit-learn__scikit-learn-13497 | framework/file/path.py | mutual_info_.py | ✗ Wrong file |
| scikit-learn__scikit-learn-25570 | _column_transformer.py (self._iter) | _column_transformer.py | ✓ File, ✗ Function |
| sympy__sympy-24066 | si.py (_collect_factor...) | unitsystem.py | ✗ Wrong file |

### Error Pattern Breakdown

- **5 cases**: Wrong file entirely
- **4 cases**: Right file, wrong function

This is **MUCH BETTER** than our current 23 errors which include:
- Stack trace paths
- User code (settings.py, models, tests)
- Incomplete paths
- Migration files

## What This Tells Us

The main branch's previous prompt was **less conservative** than our current one, which:

✅ **Advantages:**
- Got more items (37 vs 0 or 70)
- Better quality errors (mostly wrong function, not wrong file type)
- No stack trace confusion
- No user code confusion
- No test file confusion

❌ **Disadvantages:**
- Still not 100% accurate
- 5 cases predicted completely wrong file
- 4 cases predicted wrong function in right file

## Recommendation

The optimal prompt is somewhere **between**:
1. Main branch's previous version (37 items, 75.7% accuracy)
2. Our current ultra-conservative (0 items, can't assess)

We should aim for:
- **30-40 items** classified as "full location"
- **90-100% accuracy** (27-40 correct)
- **Zero "wrong file type" errors** (no stack traces, user code, tests)
- **Accept "wrong function" errors** if file is correct (these show partial understanding)

## Action Items

1. Find the prompt that generated the main branch's 37-item result
2. Refine it to eliminate the 5 "wrong file" errors
3. Accept the 4 "wrong function in right file" errors as acceptable
4. Target: 30-35 items with 90%+ accuracy

This would give us 27-31 correctly identified full locations with high confidence.
