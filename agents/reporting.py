from pathlib import Path


def generate_report(
    analytics,
    strategy_report,
    review_report,
    run_summary,
    output_path
):

    strategy = strategy_report["strategy"]
    review = review_report["review"]

    overall = analytics["overall"][0]

    lines = [
        "# Autonomous Commercial Insights Report",
        "",
        f'Run ID: {run_summary["run_id"]}',
        "",
        f'Review status: {review["decision"]}',
        "",
        "## Executive Summary",
        "",
        strategy["executive_summary"],
        "",
        "## Overall Business Performance",
        "",
        "| Metric | Previous | Current | Growth |",
        "|---|---:|---:|---:|"
    ]

    for metric in [
        "revenue", "orders", "units", "gross_profit"
    ]:

        previous = overall["previous"][metric]
        current = overall["current"][metric]
        growth = overall[f"{metric}_growth_pct"]

        lines.append(
            f"| {metric.replace('_', ' ').title()} "
            f"| {previous:,.2f} "
            f"| {current:,.2f} "
            f"| {growth}% |"
        )

    lines.extend(["", "## Key Findings", ""])

    for index, finding in enumerate(
        strategy["findings"], start=1
    ):

        lines.extend([
            f'### {index}. {finding["title"]}',
            "",
            finding["interpretation"],
            "",
            f'Confidence: {finding["confidence"]}',
            "",
            "Evidence: " + ", ".join(
                finding["evidence_ids"]
            ),
            ""
        ])

    lines.extend(["## Recommended Actions", ""])

    for index, recommendation in enumerate(
        strategy["recommendations"], start=1
    ):

        lines.extend([
            f'### Action {index}',
            "",
            f'Priority: {recommendation["priority"]}',
            "",
            recommendation["action"],
            "",
            f'Owner: {recommendation["owner"]}',
            "",
            f'KPI: {recommendation["success_metric"]}',
            "",
            f'Test plan: {recommendation["test_plan"]}',
            ""
        ])

    lines.extend(["## Reviewer Observations", ""])

    lines.append(review["summary"])

    for issue in review["issues"]:

        lines.extend([
            "",
            f'- {issue["severity"]}: '
            f'{issue["required_change"]}'
        ])

    lines.extend(["", "## Limitations", ""])

    for limitation in strategy["limitations"]:
        lines.append(f"- {limitation}")

    lines.extend([
        "",
        "## Execution Summary",
        "",
        f'LLM calls: {run_summary["llm_calls"]}',
        "",
        f'Token usage: {run_summary["token_usage"]}',
        "",
        f'Execution duration: '
        f'{run_summary["duration_seconds"]} seconds',
        "",
        f'Revision attempts: {run_summary["revisions"]}',
        "",
        "This report uses synthetic retail data.",
        "",
        "Recommendations require human approval "
        "before implementation."
    ])

    output_path = Path(output_path)

    output_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return output_path
