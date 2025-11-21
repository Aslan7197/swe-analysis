import json
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

# Initialize OpenAI client
client = OpenAI(api_key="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")


def assess_location_correctness(problem_statement: str, patch: str, llm_locations: list):
    if not llm_locations:
        return {
            "is_correct": False,
            "confidence": "low",
            "reason": "No locations provided by the LLM."
        }

    system_prompt = (
        "You are a software engineering expert. "
        "Given the locations identified by an LLM, "
        "and the patch showing actual code changes, determine if the LLM's locations "
        "correctly indicate the buggy code that was modified in the patch. "
        "Assess correctness and explain."
    )

    user_prompt = f"""
LLM Predicted Buggy Locations:
{json.dumps(llm_locations)}

Patch:
{patch}

Question: Are the LLM-predicted locations correct according to the patch? 
Respond with a JSON object:
{{
    "is_correct": true/false,
    "confidence": "<low/medium/high>",
    "reason": "<your reasoning>"
}}
"""

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-2024-05-13",
            temperature=0,
            top_p=1,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"}
        )
        return json.loads(resp.choices[0].message.content)

    except Exception as e:
        return {
            "is_correct": False,
            "confidence": "unknown",
            "reason": str(e)
        }


# ------------------------------------------------------------
# Process 1 item
# ------------------------------------------------------------
def process_item(item):
    classification = item.get("classification", {})
    llm_locations = classification.get("final buggy locations", [])

    assessment = assess_location_correctness(
        item.get("problem_statement", ""),
        item.get("patch", ""),
        llm_locations
    )

    new_item = item.copy()
    new_item["full_location_assessment"] = assessment
    return new_item


# ------------------------------------------------------------
# Parallel assessment
# ------------------------------------------------------------
def assess_full_locations_parallel(
        input_json="classified_output.json",
        output_json="assessed_output.json",
        num_workers=8
):
    # Load data
    with open(input_json, "r", encoding="utf-8") as f:
        items = json.load(f)

    total = len(items)
    print(f"Loaded {total} items total.\n")

    # ------------------------------------------------------------
    # Count all categories
    # ------------------------------------------------------------
    stats = {
        "full location provided": 0,
        "partial location provided": 0,
        "hint provided": 0,
        "no info": 0,
        "unknown": 0
    }

    for item in items:
        classification = item.get("classification", {})
        category = classification.get("category", "").lower()

        if category in stats:
            stats[category] += 1
        else:
            stats["unknown"] += 1

    # ------------------------------------------------------------
    # Print category summary
    # ------------------------------------------------------------
    print("CATEGORY DISTRIBUTION")
    print("=" * 40)
    for cat, count in stats.items():
        pct = (count / total) * 100
        print(f"{cat:<28} : {count:>4}  ({pct:5.1f}%)")
    print("=" * 40 + "\n")

    # ------------------------------------------------------------
    # Extract full-location items
    # ------------------------------------------------------------
    full_location_items = [
        item for item in items
        if item.get("classification", {}).get("category", "").lower() == "full location provided"
    ]

    full_count = len(full_location_items)
    print(f"Processing {full_count} 'full location provided' items.\n")

    if full_count == 0:
        print("Nothing to assess. Exiting.")
        return

    # ------------------------------------------------------------
    # Run assessment in parallel
    # ------------------------------------------------------------
    results = []
    completed = 0

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(process_item, item) for item in full_location_items]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            completed += 1

            # Progress
            assessment = result.get("full_location_assessment", {})
            is_correct = assessment.get("is_correct")
            status = "✓" if is_correct else "✗" if is_correct is False else "?"
            print(f"[{completed}/{full_count}] {status} {result.get('instance_id', 'unknown')}")

    # ------------------------------------------------------------
    # Save output
    # ------------------------------------------------------------
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    # ------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------
    correct = sum(1 for r in results if r.get("full_location_assessment", {}).get("is_correct") is True)
    incorrect = sum(1 for r in results if r.get("full_location_assessment", {}).get("is_correct") is False)

    print("\n" + "=" * 60)
    print("ASSESSMENT SUMMARY")
    print("=" * 60)
    print(f"Total assessed: {full_count}")
    print(f"Correct:        {correct} ({correct/full_count*100:.1f}%)")
    print(f"Incorrect:      {incorrect} ({incorrect/full_count*100:.1f}%)")
    print(f"Accuracy:       {correct}/{full_count} = {correct/full_count*100:.1f}%")
    print("=" * 60)
    print(f"\nSaved assessed results → {output_json}")


# ------------------------------------------------------------
# Run script
# ------------------------------------------------------------
if __name__ == "__main__":
    assess_full_locations_parallel(num_workers=8)
