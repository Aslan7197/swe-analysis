# SWEbench Lite Classification Analysis and Improvement

This repository contains analysis and improvements for classifying bug reports in the SWEbench Lite dataset by location specificity.

## Overview

The goal is to increase the number of bug reports classified as "full location provided" while maintaining 100% accuracy. This is achieved through an improved classification prompt that recognizes more valid location formats.

## Current Results

- **Total items**: 300
- **Full location (old)**: 2 (0.7%) with 100% accuracy
- **Full location (improved)**: TBD (expected 15-25, or 5-8%) with 100% accuracy

## Repository Structure

```
source/
├── datasets/
│   └── swebench_lite.json          # Original dataset
├── llm_asses.py                     # Original classification script
├── llm_asses_improved.py            # ✨ Improved classification script
├── asses_result.py                  # Accuracy assessment script
├── improved_prompt.py               # ✨ Improved prompt definition
├── classified_output.json           # Original classifications
├── classified_output_improved.json  # New classifications (after running)
├── assessed_output.json             # Original accuracy assessment
├── analyze_results.py               # Analysis of current results
├── analyze_partial.py               # Analysis of partial classifications
├── find_candidates.py               # Find potential full location candidates
├── detailed_analysis.py             # Detailed analysis of specific cases
├── test_improved_prompt.py          # ✨ Test improved prompt on samples
└── compare_classifications.py       # ✨ Compare old vs new classifications

ANALYSIS_REPORT.md                   # ✨ Detailed analysis report
README.md                            # This file
```

## Quick Start

### Prerequisites

```bash
export OPENAI_API_KEY='your-openai-api-key'
```

### Step 1: Analyze Current State

```bash
cd source
python analyze_results.py
```

This shows the current classification distribution and accuracy.

### Step 2: Test Improved Prompt

```bash
python test_improved_prompt.py
```

This tests the improved prompt on 5 sample cases that should be classified as "full location".

### Step 3: Run Full Classification with Improved Prompt

```bash
python llm_asses_improved.py
```

This will:
- Process all 300 items with the improved prompt
- Create `classified_output_improved.json`
- Show progress and category distribution

**Note**: This uses OpenAI API and will incur costs (~$2-5 for 300 items with GPT-4o).

### Step 4: Compare Results

```bash
python compare_classifications.py
```

This compares old vs new classifications and shows:
- How many items were newly classified as "full location"
- Which specific items changed categories
- Overall category transitions

### Step 5: Assess Accuracy

Edit `asses_result.py` to use the new file:

```python
# Change this line:
assess_full_locations_parallel(
    input_json="classified_output_improved.json",  # <-- Changed
    output_json="assessed_output_improved.json",   # <-- Changed
    num_workers=8
)
```

Then run:

```bash
python asses_result.py
```

This validates that all "full location" classifications are correct by comparing to actual patches.

## Key Improvements in the Prompt

### Old Prompt Issues

The original prompt was **too conservative**, requiring:
- Exact file path format: `mylib/db/models/fields.py`
- Rejecting valid alternatives like module paths or Class.Method notation

### New Prompt Improvements

The improved prompt recognizes these additional valid formats:

1. **Module paths**: `django.db.models.deletion` → `django/db/models/deletion.py`
2. **Class.Method notation**: `SQLCompiler.get_order_by()` from code analysis
3. **Directory + file context**: "io.fits" + "fitsrec.py" → `io/fits/fitsrec.py`
4. **Code snippets as evidence**: File mentioned + exact code shown
5. **Line references with context**: Module path + line numbers

### Maintained Exclusions

All exclusions remain to ensure accuracy:
- ❌ Stack traces (even if precise)
- ❌ Installation paths (/usr/lib/, site-packages/)
- ❌ User code (settings.py, user models)
- ❌ Test files
- ❌ Generated files

## Examples of Improvements

### Example 1: Module Path

**Problem**: "See Django.db.models.deletion:276-281. Should update the model line 280."

- **Old**: PARTIAL (no complete file path)
- **New**: FULL (module path + line numbers)
- **Correct**: ✅ Patch is in `django/db/models/deletion.py`

### Example 2: Class.Method

**Problem**: "The bug is located in SQLCompiler.get_order_by()..."

- **Old**: PARTIAL (no complete file path)
- **New**: FULL (class.method from code analysis)
- **Correct**: ✅ Patch is in `django/db/models/sql/compiler.py`

### Example 3: Directory + File + Code

**Problem**: "I came across code in fitsrec.py: [shows exact code]" (in context of io.fits)

- **Old**: PARTIAL (incomplete path)
- **New**: FULL (directory context + file + code snippet)
- **Correct**: ✅ Patch is in `astropy/io/fits/fitsrec.py`

## Validation Criteria

For a classification to be "FULL", all criteria must be met:

1. ✅ Framework/library code (not user code or tests)
2. ✅ Specific location in one of the valid formats
3. ✅ Explicitly stated (not just from stack traces)
4. ✅ Code analysis by reporter (not just error symptoms)

## Expected Results

Based on manual analysis:

- **Newly classified as FULL**: 15-25 items (up from 2)
- **Final percentage**: ~5-8% (up from 0.7%)
- **Accuracy**: Maintained at 100%
- **False positives**: 0 (all exclusions enforced)

## Files Generated

| File | Description |
|------|-------------|
| `classified_output_improved.json` | New classifications with improved prompt |
| `assessed_output_improved.json` | Accuracy assessment of new classifications |

## Analysis Scripts

### analyze_results.py
Shows current classification distribution and accuracy statistics.

### analyze_partial.py
Samples "partial location" items to find improvement opportunities.

### find_candidates.py
Identifies items that mention file paths or functions (potential full locations).

### detailed_analysis.py
Deep dive into specific promising cases.

### test_improved_prompt.py
Tests improved prompt on known cases before full run.

### compare_classifications.py
Compares old and new classifications to measure improvement.

## Troubleshooting

### API Rate Limits

If you hit rate limits, adjust `num_workers` in the scripts:

```python
classify_input_file(num_workers=4)  # Reduce from 8 to 4
```

### Cost Estimation

Approximate cost with GPT-4o-2024-05-13:
- Input tokens: ~1000 per item (prompt + problem statement)
- Output tokens: ~200 per item
- Total for 300 items: ~360,000 tokens
- Estimated cost: $2-5

### Verification

After running the improved classification:

1. Check category distribution makes sense
2. Verify newly classified items are actually full locations
3. Ensure no regression (original 2 items still classified correctly)
4. Validate 100% accuracy maintained

## Contributing

To further improve the prompt:

1. Analyze cases in `compare_classifications.py` output
2. Identify patterns in false positives/negatives
3. Update prompt in `llm_asses_improved.py`
4. Test on sample cases
5. Run full classification and validate

## References

- **Dataset**: SWEbench Lite (300 items from SWEbench)
- **Model**: GPT-4o (gpt-4o-2024-05-13)
- **Analysis**: See `ANALYSIS_REPORT.md` for detailed findings

## License

See repository license.
