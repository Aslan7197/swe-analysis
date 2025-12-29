import json
import os
from openai import OpenAI
from llm_asses_improved import IMPROVED_SYSTEM_PROMPT, classify_problem_statement

# Test cases that should be classified as FULL with the improved prompt
test_cases = [
    {
        "id": "astropy__astropy-6938",
        "expected": "full location provided",
        "reason": "Mentions fitsrec.py with directory context (io.fits) and shows exact code"
    },
    {
        "id": "django__django-11001",
        "expected": "full location provided",
        "reason": "Explicitly mentions SQLCompiler.get_order_by() from code analysis"
    },
    {
        "id": "django__django-11179",
        "expected": "full location provided",
        "reason": "Explicitly gives Django.db.models.deletion with line numbers"
    },
    {
        "id": "sympy__sympy-20154",
        "expected": "full location provided",
        "reason": "Already correctly classified - mentions sympy.utilities.iterables partitions()"
    },
    {
        "id": "sympy__sympy-19254",
        "expected": "full location provided",
        "reason": "Already correctly classified - mentions sympy.polys.factortools methods"
    }
]

def test_classification():
    # Load the original classified data
    with open("classified_output.json", "r", encoding="utf-8") as f:
        items = json.load(f)

    print("=" * 80)
    print("TESTING IMPROVED PROMPT ON SAMPLE CASES")
    print("=" * 80)

    results = []

    for test_case in test_cases:
        # Find the item
        item = next((x for x in items if x['instance_id'] == test_case['id']), None)
        if not item:
            print(f"\n❌ Could not find {test_case['id']}")
            continue

        print(f"\n{'=' * 80}")
        print(f"Test Case: {test_case['id']}")
        print(f"Expected: {test_case['expected']}")
        print(f"Reason: {test_case['reason']}")
        print(f"{'=' * 80}")

        # Show problem statement (first 400 chars)
        ps = item['problem_statement']
        print(f"\nProblem Statement (first 400 chars):")
        print(ps[:400] + ("..." if len(ps) > 400 else ""))

        # Test with improved prompt
        print("\nClassifying with improved prompt...")
        new_classification = classify_problem_statement(ps)

        # Compare
        old_category = item['classification']['category']
        new_category = new_classification['category']

        print(f"\n📊 Results:")
        print(f"   Old classification: {old_category}")
        print(f"   New classification: {new_category}")
        print(f"   Expected: {test_case['expected']}")

        if new_category == test_case['expected']:
            print(f"   ✅ PASS")
            status = "PASS"
        else:
            print(f"   ❌ FAIL")
            status = "FAIL"

        print(f"\n   New reason: {new_classification['reason']}")
        print(f"   New locations: {new_classification.get('final buggy locations', [])}")

        results.append({
            'id': test_case['id'],
            'status': status,
            'old_category': old_category,
            'new_category': new_category,
            'expected': test_case['expected']
        })

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    passed = sum(1 for r in results if r['status'] == 'PASS')
    total = len(results)
    print(f"Passed: {passed}/{total} ({passed/total*100:.1f}%)")

    for r in results:
        symbol = "✅" if r['status'] == 'PASS' else "❌"
        print(f"{symbol} {r['id']}: {r['old_category']} → {r['new_category']} (expected: {r['expected']})")

if __name__ == "__main__":
    # Check if API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set. Please set it to run this test.")
        print("   Run: export OPENAI_API_KEY='your-api-key'")
    else:
        test_classification()
