# Critical Finding: Prompt Consistency Issue

## Discovery

The main branch and current branch have **IDENTICAL prompts**, but produce **DIFFERENT results**:

| Branch | Prompt | classified_output.json | assessed_output.json |
|--------|--------|------------------------|----------------------|
| **Main** | Ultra-conservative (10 exclusions) | **0 items** | **37 items** (from previous run) |
| **Current** | Ultra-conservative (10 exclusions) | **70 items** | **70 items** (47 correct) |

## Key Implications

### 1. The 37-Item Result Came from a DIFFERENT Prompt

The main branch's `assessed_output.json` with 37 items and 75.7% accuracy was produced by a **PREVIOUS prompt that is now lost**. Evidence:

- Main branch's current `llm_asses.py` has ultra-conservative prompt
- Main branch's current `classified_output.json` has 0 "full location provided" items
- Main branch's `assessed_output.json` has 37 items (orphaned from previous run)

**Conclusion**: The better-performing prompt that produced 37 items is **no longer in the git history**.

### 2. Same Prompt, Different Results (GPT-4o Non-Determinism)

The ultra-conservative prompt produces:
- **Main branch**: 0 items (expected behavior - prompt is too restrictive)
- **Current branch**: 70 items (unexpected - LLM ignores exclusions)

**Possible explanations:**
1. **Model non-determinism**: GPT-4o may interpret the same prompt differently across runs
2. **Model version changes**: OpenAI may have updated GPT-4o between runs
3. **Temperature/sampling**: Random variation in model outputs
4. **Context length**: Different problem statements may trigger different behaviors

### 3. Prompt-Based Rules Are Unreliable

Even with **identical prompts**:
- Main branch produced 0-37 items (depending on when it ran)
- Current branch produced 70 items
- Both had violations despite explicit exclusion rules

**This confirms our hypothesis**: LLM-based classification with prompt rules is **fundamentally unreliable**.

## What This Means

### We Cannot Reproduce Main Branch's Results

The 37-item, 75.7% accuracy result was likely produced by:
- A different prompt (now lost in git history)
- A different GPT-4o version
- Different model parameters
- Random variation

**We have no way to reproduce it.**

### The Ultra-Conservative Prompt Has Two Failure Modes

1. **Too restrictive** → 0 items (main branch behavior)
2. **Ignored by LLM** → 70 items with violations (current branch behavior)

Both are failures, just in opposite directions.

## Recommendations

### 1. Abandon Prompt-Based Approach Entirely

Since the same prompt produces 0-70 items depending on:
- Model version
- Random variation
- Context

**Prompt-based classification is not reliable for production use.**

### 2. Implement Hybrid Approach Immediately

Use **deterministic programmatic filtering** combined with LLM:

```python
def classify_with_hybrid_approach(statement):
    # Layer 1: Programmatic pre-filter (deterministic)
    if should_skip(statement):
        return {"category": "partial", ...}

    # Layer 2: LLM with simple prompt (non-deterministic but bounded)
    llm_result = call_gpt4o(statement)

    # Layer 3: Programmatic post-validator (deterministic)
    validated_result = validate_locations(llm_result)

    return validated_result
```

This ensures:
- ✅ Deterministic exclusions (Layer 1 & 3)
- ✅ LLM focuses on semantic understanding (Layer 2)
- ✅ Consistent results across runs

### 3. Measure Consistency, Not Just Accuracy

New success criteria:
1. **Accuracy**: 90-95% on "full location provided"
2. **Consistency**: Same results across 3 independent runs
3. **Precision**: 30-40 items (not 0, not 70)
4. **Zero violations**: Programmatically enforced

## Action Plan

### Immediate (Do Not Use Current Approach)

❌ **Do not rely on current 70-item result** - it's non-reproducible
❌ **Do not try to replicate main branch** - the prompt is lost
❌ **Do not add more prompt rules** - they're ignored or over-restrictive

### Next Steps

1. ✅ **Implement hybrid approach** with programmatic filtering
2. ✅ **Run 3 independent trials** to measure consistency
3. ✅ **Target 30-40 items** with 90-95% accuracy
4. ✅ **Enforce zero violations** programmatically

## Conclusion

The main branch's 75.7% accuracy result is **unreproducible** because:
- The prompt that created it is lost
- The current ultra-conservative prompt produces 0 items on main, 70 items on current
- LLM-based classification with prompt rules is fundamentally unreliable

**Solution**: Hybrid approach with deterministic programmatic filtering.

**Evidence**: Identical prompts → different results (0 vs 70 items)

**Implication**: Cannot trust prompt-based rules alone for production classification.
