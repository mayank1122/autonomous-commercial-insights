import json
from pathlib import Path

from agents.analytics import analyze_data
from agents.llm_client import call_llm


PROJECT_DIR = Path(__file__).resolve().parent.parent


def build_evidence(report):

    evidence = {}

    evidence["OVERALL"] = report["overall"][0]

    for row in report["stores"]:
        evidence[f'STORE:{row["store_id"]}'] = row

    for row in report["categories"]:
        evidence[f'CATEGORY:{row["category"]}'] = row

    for row in report["traffic"]:
        evidence[f'TRAFFIC:{row["store_id"]}'] = row

    for row in report["top_revenue_declines"]:

        store_id = row["store_id"]
        category = row["category"]

        evidence[
            f'SALES:{store_id}:{category}'
        ] = row

        for inv in report["inventory"]:

            if (
                inv["store_id"] == store_id
                and inv["category"] == category
            ):
                evidence[
                    f'INVENTORY:{store_id}:{category}'
                ] = inv

    return evidence


def validate_strategy(strategy, evidence):

    for section in ["findings", "recommendations"]:

        if not isinstance(strategy.get(section), list):
            raise ValueError(f"Missing section: {section}")

        if not strategy[section]:
            raise ValueError(f"Empty section: {section}")

        for item in strategy[section]:

            references = item.get("evidence_ids", [])

            if not references:
                raise ValueError(
                    "A finding or recommendation has no evidence"
                )

            for reference in references:

                if reference not in evidence:
                    raise ValueError(
                        f"Unknown evidence reference: {reference}"
                    )

    if not strategy.get("limitations"):
        raise ValueError("Missing analytical limitations")


def create_strategy(analytics_report=None):

    if analytics_report is None:
        analytics_report = analyze_data()

    evidence = build_evidence(analytics_report)

    prompt = f"""
You are a senior commercial analytics strategy agent
for a multi-store retail business.

Business objective:
Investigate declining commercial performance and recommend
the highest-priority business interventions.

Analyze only the supplied evidence.

Rules:
- Do not use tools or access external files.
- Do not invent facts, figures or financial results.
- Every finding and recommendation must reference
  valid evidence IDs.
- Distinguish correlations from confirmed causes.
- Recommend measurable interventions.
- Include how each recommendation should be tested.
- Do not claim guaranteed business improvement.
- Use qualitative wording in the findings and actions;
  the source metrics will be displayed separately.
- Return valid JSON only.

Comparison periods:
{json.dumps(analytics_report["periods"])}

Available evidence:
{json.dumps(evidence)}

Use the following JSON structure:

{{
    "executive_summary": "Summary of the main problem",

    "findings": [
        {{
            "title": "Finding title",
            "interpretation": "Business interpretation",
            "confidence": "high, moderate or low",
            "evidence_ids": ["VALID_EVIDENCE_ID"]
        }}
    ],

    "recommendations": [
        {{
            "priority": "high, medium or low",
            "action": "Recommended business action",
            "owner": "Responsible business team",
            "success_metric": "Metric to monitor",
            "test_plan": "How to evaluate the intervention",
            "evidence_ids": ["VALID_EVIDENCE_ID"]
        }}
    ],

    "limitations": [
        "Important analytical limitation"
    ]
}}
"""

    print("Strategy Agent: Analyzing commercial evidence...")

    strategy, execution = call_llm(
        "Strategy Agent",
        prompt
    )

    validate_strategy(strategy, evidence)

    report = {
        "agent": "Strategy Agent",
        "status": "COMPLETED",
        "strategy": strategy,
        "evidence": evidence,
        "token_usage": execution["token_usage"],
        "duration_seconds": execution["duration_seconds"]
    }

    output_path = PROJECT_DIR / "logs" / "strategy.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return report


if __name__ == "__main__":

    report = create_strategy()

    print("\nSTRATEGY AGENT COMPLETED\n")

    print(json.dumps(
        report["strategy"],
        indent=4
    ))

    print("\nTOKEN USAGE")
    print(report["token_usage"])

    print("\nExecution time:",
          report["duration_seconds"], "seconds")
