import json
import argparse

from pathlib import Path
from html import escape


PROJECT_DIR = Path(__file__).resolve().parent.parent


def load_json(path):
    return json.loads(path.read_text())


def money(value):
    return f"₹{value:,.0f}"


def generate_dashboard(run_id=None):

    runs_dir = PROJECT_DIR / "logs" / "runs"

    if run_id:
        run = runs_dir / run_id
    else:
        completed_runs = [
            folder for folder in runs_dir.iterdir()
            if folder.is_dir()
            and (folder / "run_summary.json").exists()
            and load_json(
                folder / "run_summary.json"
            )["status"] == "COMPLETED"
        ]

        if not completed_runs:
            raise RuntimeError("No completed workflows found")

        run = sorted(completed_runs)[-1]

    analytics = load_json(run / "analytics.json")
    strategy = load_json(run / "approved_strategy.json")
    summary = load_json(run / "run_summary.json")
    quality = load_json(run / "data_validation.json")

    overall = analytics["overall"][0]

    review = load_json(
        run / f'review_attempt_{summary["revisions"]}.json'
    )["review"]

    kpis = ""

    metrics = [
        ("Revenue", "revenue", True),
        ("Orders", "orders", False),
        ("Units Sold", "units", False),
        ("Gross Profit", "gross_profit", True)
    ]

    for label, metric, monetary in metrics:

        current = overall["current"][metric]
        previous = overall["previous"][metric]
        growth = overall[f"{metric}_growth_pct"]

        formatter = money if monetary else lambda v: f"{v:,.0f}"

        color = "positive" if growth >= 0 else "negative"

        kpis += f"""
        <div class="card">
            <div class="label">{label}</div>
            <h2>{formatter(current)}</h2>
            <span class="{color}">{growth:+.2f}%</span>
            <p>Previous: {formatter(previous)}</p>
        </div>
        """

    stores = ""

    for row in sorted(
        analytics["stores"],
        key=lambda x: x["revenue_change"]
    ):

        growth = row["revenue_growth_pct"]
        color = "positive" if growth >= 0 else "negative"

        stores += f"""
        <tr>
            <td>{escape(row["store_name"])}</td>
            <td>{escape(row["city"])}</td>
            <td>{money(row["previous"]["revenue"])}</td>
            <td>{money(row["current"]["revenue"])}</td>
            <td class="{color}">{growth:+.2f}%</td>
            <td class="{color}">
                {money(row["revenue_change"])}
            </td>
        </tr>
        """

    declines = ""

    ranked = analytics["top_revenue_declines"]

    maximum = max(
        abs(row["revenue_change"])
        for row in ranked
    ) if ranked else 1

    for row in ranked:

        width = abs(row["revenue_change"]) / maximum * 100

        declines += f"""
        <div class="bar-row">
            <div class="bar-label">
                {escape(row["store_name"])} ·
                {escape(row["category"])}
                <strong>{money(row["revenue_change"])}</strong>
            </div>
            <div class="track">
                <div class="bar" style="width:{width}%"></div>
            </div>
        </div>
        """

    findings = ""

    for finding in strategy["strategy"]["findings"]:

        findings += f"""
        <div class="insight">
            <h3>{escape(finding["title"])}</h3>
            <p>{escape(finding["interpretation"])}</p>
            <small>
                Confidence: {escape(finding["confidence"])}
            </small>
            <p class="evidence">
                {escape(", ".join(finding["evidence_ids"]))}
            </p>
        </div>
        """

    actions = ""

    for action in strategy["strategy"]["recommendations"]:

        actions += f"""
        <div class="insight">
            <span class="badge">
                {escape(action["priority"].upper())}
            </span>
            <h3>{escape(action["action"])}</h3>
            <p><b>Owner:</b> {escape(action["owner"])}</p>
            <p><b>KPI:</b> {escape(action["success_metric"])}</p>
            <p><b>Test:</b> {escape(action["test_plan"])}</p>
        </div>
        """

    review_issues = "".join(
        f'<li>{escape(issue["required_change"])}</li>'
        for issue in review["issues"]
    )

    limits = "".join(
        f"<li>{escape(limit)}</li>"
        for limit in strategy["strategy"]["limitations"]
    )

    periods = analytics["periods"]

    css = """
    * {box-sizing:border-box}
    body {
        background:#f4f6f9;
        font-family:system-ui, sans-serif;
        color:#182435;
        margin:0;
    }
    main {max-width:1250px;margin:auto;padding:36px}
    header {
        background:#142b47;color:white;
        padding:30px;border-radius:16px;
    }
    h1 {margin:0 0 12px;font-size:30px}
    h2 {margin:10px 0}
    h3 {font-size:17px}
    p {line-height:1.6}
    .grid {
        display:grid;
        grid-template-columns:repeat(4,1fr);
        gap:16px;margin:24px 0
    }
    .card,section {
        background:white;
        border-radius:12px;
        padding:22px;
        border:1px solid #e2e7ee;
    }
    section {margin:20px 0}
    .label,small {color:#687688;font-size:13px}
    .positive {color:#15803d;font-weight:600}
    .negative {color:#dc2626;font-weight:600}
    table {width:100%;border-collapse:collapse}
    th,td {
        padding:13px;text-align:left;
        border-bottom:1px solid #e5e7eb
    }
    th {background:#f4f6f9;font-size:13px}
    .bar-row {margin:18px 0}
    .bar-label {
        display:flex;justify-content:space-between;
        gap:12px;margin:6px 0
    }
    .track {
        height:12px;background:#f1f5f9;
        border-radius:6px;overflow:hidden
    }
    .bar {background:#dc2626;height:100%}
    .insight {
        padding:16px;
        border:1px solid #e5e7eb;
        border-radius:10px;
        margin:12px 0
    }
    .badge {
        background:#e6eef9;color:#1e40af;
        padding:5px 10px;border-radius:6px;
        font-size:12px
    }
    .evidence {color:#667085;font-size:12px}
    .table-wrap {overflow-x:auto}
    @media(max-width:800px) {
        main {padding:16px}
        .grid {grid-template-columns:1fr 1fr}
    }
    @media print {
        body {background:white}
        section,.card {break-inside:avoid}
    }
    """

    html = f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport"
              content="width=device-width,initial-scale=1">
        <title>Commercial Insights Dashboard</title>
        <style>{css}</style>
    </head>
    <body>
    <main>
        <header>
            <h1>Autonomous Commercial Insights</h1>
            <p>
                {periods["previous_start"]} to
                {periods["previous_end"]}
                versus
                {periods["current_start"]} to
                {periods["current_end"]}
            </p>
            <p>Reviewer decision: {escape(review["decision"])}</p>
        </header>

        <div class="grid">{kpis}</div>

        <section>
            <h2>Executive Summary</h2>
            <p>{escape(strategy["strategy"]["executive_summary"])}</p>
        </section>

        <section>
            <h2>Store Performance</h2>
            <div class="table-wrap">
                <table>
                    <thead><tr>
                        <th>Store</th><th>City</th>
                        <th>Previous Revenue</th>
                        <th>Current Revenue</th>
                        <th>Growth</th><th>Change</th>
                    </tr></thead>
                    <tbody>{stores}</tbody>
                </table>
            </div>
        </section>

        <section>
            <h2>Largest Revenue Declines</h2>
            {declines}
        </section>

        <section>
            <h2>AI-Generated Findings</h2>
            {findings}
        </section>

        <section>
            <h2>Recommended Actions</h2>
            {actions}
        </section>

        <section>
            <h2>Independent Review</h2>
            <p>{escape(review["summary"])}</p>
            <ul>{review_issues}</ul>
        </section>

        <section>
            <h2>Analytical Limitations</h2>
            <ul>{limits}</ul>
        </section>

        <section>
            <h2>System Execution</h2>
            <table>
                <tr><td>Data quality</td>
                    <td>{quality["data_quality_score"]}%</td></tr>
                <tr><td>Execution duration</td>
                    <td>{summary["duration_seconds"]} seconds</td></tr>
                <tr><td>Total tokens</td>
                    <td>{summary["token_usage"]["total_tokens"]:,}</td></tr>
                <tr><td>LLM calls</td>
                    <td>{summary["llm_calls"]}</td></tr>
                <tr><td>Revision attempts</td>
                    <td>{summary["revisions"]}</td></tr>
                <tr><td>Human inputs requested</td>
                    <td>{summary["human_inputs_requested"]}</td></tr>
                <tr><td>Fault injected</td>
                    <td>{summary["fault_injected"]}</td></tr>
                <tr><td>Fault detected</td>
                    <td>{summary["fault_detected"]}</td></tr>
            </table>
        </section>

        <p class="label">
            Synthetic retail data · Run {escape(summary["run_id"])}
            · Recommendations require human approval.
        </p>
    </main>
    </body>
    </html>
    """

    output = (
        PROJECT_DIR / "reports" /
        f'commercial_insights_{summary["run_id"]}.html'
    )

    output.parent.mkdir(exist_ok=True)
    output.write_text(html, encoding="utf-8")

    print("Dashboard generated:")
    print(output)

    return output


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id")
    args = parser.parse_args()

    generate_dashboard(args.run_id)
