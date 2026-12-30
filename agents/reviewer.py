import json
from pathlib import Path

from agents.llm_client import call_llm
from agents.strategy import validate_strategy


PROJECT_DIR = Path(__file__).resolve().parent.parent


def validate_review(review, evidence):

    decision = review.get("decision")

    if decision not in ["APPROVE", "REVISE"]:
        raise ValueError("Invalid review decision")

    issues = review.get("issues")

    if not isinstance(issues, list):
        raise ValueError("Invalid review issues")

    for issue in issues:

        if issue.get("severity") not in [
            "blocking", "minor"
        ]:
            raise ValueError("Invalid issue severity")

        for reference in issue.get("evidence_ids", []):

            if reference not in evidence:
                raise ValueError(
                    f"Unknown evidence reference: {reference}"
                )

    if decision == "REVISE" and not issues:
        raise ValueError(
            "Revision requested without identified issues"
        )

    blocking_issues = [
        issue for issue in issues
        if issue.get("severity") == "blocking"
    ]

    if decision == "APPROVE" and blocking_issues:
        raise ValueError(
            "Cannot approve a strategy with blocking issues"
        )


def review_strategy(strategy_report=None):

    if strategy_report is None:

        path = PROJECT_DIR / "logs" / "strategy.json"

        with open(path, encoding="utf-8") as file:
            strategy_report = json.load(file)

    strategy = strategy_report["strategy"]
    evidence = strategy_report["evidence"]

    validate_strategy(strategy, evidence)

    prompt = f"""
You are an independent senior commercial analytics reviewer.

Your task is to critically evaluate the Strategy Agent's
findings and recommendations against the supplied evidence.

You are an independent reviewer, not the author.

Review the following:

1. Numerical and directional accuracy.
2. Whether evidence supports each interpretation.
3. Whether correlations are incorrectly presented as causes.
4. Unsupported business or financial claims.
5. Double-counting of overlapping revenue opportunities.
6. Feasibility of recommendations and measurement plans.
7. Missing analytical limitations.
8. Whether priorities match the commercial evidence.

Rules:
- Use only the supplied data and evidence.
- Do not use tools or access external files.
- Do not introduce unsupported numerical claims.
- A material factual error or unsupported conclusion
  must be classified as a blocking issue.
- Minor wording improvements need not block approval.
- Return REVISE if there are blocking issues.
- Return APPROVE only if the strategy is sufficiently
  accurate and evidence-based.
- Return valid JSON only.

STRATEGY:
{json.dumps(strategy)}

SUPPORTING EVIDENCE:
{json.dumps(evidence)}

Required response format:

{{
    "decision": "APPROVE or REVISE",
    "summary": "Overall assessment of the strategy",

    "issues": [
        {{
            "severity": "blocking or minor",
            "section": "Relevant strategy section",
            "problem": "Specific problem identified",
            "required_change": "Corrective action",
            "evidence_ids": ["RELEVANT_EVIDENCE_ID"]
        }}
    ],

    "approved_strengths": [
        "Well-supported finding or recommendation"
    ]
}}
"""

    print("Reviewer Agent: Reviewing commercial strategy...")

    review, execution = call_llm(
        "Reviewer Agent",
        prompt
    )

    validate_review(review, evidence)

    report = {
        "agent": "Reviewer Agent",
        "status": "COMPLETED",
        "review": review,
        "token_usage": execution["token_usage"],
        "duration_seconds": execution["duration_seconds"]
    }

    output_path = PROJECT_DIR / "logs" / "review.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return report


if __name__ == "__main__":

    report = review_strategy()

    print("\nREVIEWER AGENT COMPLETED\n")

    print(json.dumps(
        report["review"],
        indent=4
    ))

    print("\nTOKEN USAGE")
    print(report["token_usage"])

    print("\nExecution time:",
          report["duration_seconds"], "seconds")
