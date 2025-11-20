import json
import time
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

# Initialize OpenAI client
client = OpenAI(api_key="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")


def assess_location_correctness(problem_statement: str, patch: str, llm_locations: list):
    """
    Assess if the provided locations (from LLM) correctly point to the buggy
    functions/fields modified in the patch.
    """
    if not llm_locations:
        return {
            "is_correct": False,
            "confidence": "low",
            "reason": "No locations provided by the LLM."
        }

    system_prompt = (
        "You are a software engineering expert. "
        "Given a bug report's problem statement, the locations identified by an LLM, "
        "and the patch showing actual code changes, determine if the LLM's locations "
        "correctly indicate the buggy code that was modified in the patch. "
        "Assess correctness and explain."
    )

    user_prompt = f"""
Problem Statement:
{problem_statement}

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
            model="gpt-4o",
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
# Process 1 item (for parallel execution)
# ------------------------------------------------------------
def process_item(item):
    """Process a single 'full location provided' item."""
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
# Parallel assessment for all full-location items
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
    print(f"Loaded {total} items total.")

    # Filter only "full location provided" items
    full_location_items = []
    for item in items:
        classification = item.get("classification", {})
        category = classification.get("category", "").lower()
        if category == "full location provided":
            full_location_items.append(item)

    full_count = len(full_location_items)
    print(f"Found {full_count} 'full location provided' items to assess.")
    print(f"Skipping {total - full_count} items from other categories.")

    if full_count == 0:
        print("No 'full location provided' items to assess!")
        return

    # Process only full location items in parallel
    results = []
    completed = 0

    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(process_item, item) for item in full_location_items]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            completed += 1

            # Show progress
            assessment = result.get("full_location_assessment", {})
            is_correct = assessment.get("is_correct")
            status = "✓" if is_correct else "✗" if is_correct is False else "?"
            print(f"[{completed}/{full_count}] {status} {result.get('instance_id', 'unknown')}")

    # Save output JSON
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    # Print summary
    correct = sum(1 for r in results if r.get("full_location_assessment", {}).get("is_correct") == True)
    incorrect = sum(1 for r in results if r.get("full_location_assessment", {}).get("is_correct") == False)

    print(f"\n{'='*60}")
    print(f"ASSESSMENT SUMMARY")
    print(f"{'='*60}")
    print(f"Total assessed: {full_count}")
    print(f"Correct:        {correct} ({correct/full_count*100:.1f}%)")
    print(f"Incorrect:      {incorrect} ({incorrect/full_count*100:.1f}%)")
    print(f"Accuracy:       {correct}/{full_count} = {correct/full_count*100:.1f}%")
    print(f"{'='*60}")
    print(f"\nSaved assessed results → {output_json}")


# ------------------------------------------------------------
# Run script
# ------------------------------------------------------------
if __name__ == "__main__":
    assess_full_locations_parallel(num_workers=8)
