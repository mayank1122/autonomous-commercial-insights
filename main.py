import argparse
import json
import os
import time

from datetime import datetime, timezone
from pathlib import Path

from agents.analytics import analyze_data
from agents.strategy import create_strategy, validate_strategy
from agents.reviewer import review_strategy
from agents.llm_client import call_llm
from agents.reporting import generate_report


PROJECT_DIR = Path(__file__).resolve().parent

MAX_REVISIONS = 1


def save_json(path, data):

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def log_event(run_dir, event, details=None):

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "details": details or {}
    }

    with open(run_dir / "workflow.jsonl", "a") as file:
        file.write(json.dumps(record) + "\n")

    print(f"[ORCHESTRATOR] {event}")


def revise_strategy(strategy_report, review_report):

    prompt = f"""
You are the Strategy Agent.

Your previous commercial strategy was reviewed
by an independent Reviewer Agent.

Revise the strategy to resolve the review issues.
Retain supported findings and recommendations.

Use only the supplied evidence.
Do not invent facts or unsupported conclusions.
Do not use tools or access files.

Return valid JSON using the same structure
as the original strategy.

Original strategy:
{json.dumps(strategy_report["strategy"])}

Reviewer feedback:
{json.dumps(review_report["review"])}

Available evidence:
{json.dumps(strategy_report["evidence"])}
"""

    revised_strategy, execution = call_llm(
        "Strategy Revision Agent",
        prompt
    )

    validate_strategy(
        revised_strategy,
        strategy_report["evidence"]
    )

    return {
        "agent": "Strategy Revision Agent",
        "status": "COMPLETED",
        "strategy": revised_strategy,
        "evidence": strategy_report["evidence"],
        "token_usage": execution["token_usage"],
        "duration_seconds": execution["duration_seconds"]
    }


def summarize_usage(log_file):

    records = []

    if log_file.exists():

        with open(log_file) as file:

            for line in file:
                records.append(json.loads(line))

    fields = [
        "input_tokens",
        "cached_input_tokens",
        "output_tokens",
        "reasoning_output_tokens"
    ]

    totals = {
        field: sum(
            record.get("token_usage", {}).get(field, 0)
            for record in records
        )
        for field in fields
    }

    totals["total_tokens"] = (
        totals["input_tokens"]
        + totals["output_tokens"]
    )

    totals["calls_with_usage"] = sum(
        bool(record.get("token_usage"))
        for record in records
    )

    return len(records), totals


def run_workflow(inject_fault=False):

    started = time.monotonic()

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S_%f"
    )

    run_dir = PROJECT_DIR / "logs" / "runs" / run_id

    run_dir.mkdir(parents=True)

    log_file = run_dir / "llm_calls.jsonl"

    os.environ["LLM_LOG_PATH"] = str(log_file)

    revisions = 0
    fault_detected = False
    status = "FAILED"

    try:

        log_event(run_dir, "WORKFLOW_STARTED")

        analytics = analyze_data()

        save_json(
            run_dir / "analytics.json",
            analytics
        )

        quality_path = (
            PROJECT_DIR / "logs" / "data_validation.json"
        )

        save_json(
            run_dir / "data_validation.json",
            json.loads(quality_path.read_text())
        )

        log_event(run_dir, "ANALYTICS_COMPLETED")

        strategy = create_strategy(analytics)

        save_json(
            run_dir / "strategy_original.json",
            strategy
        )

        log_event(run_dir, "STRATEGY_COMPLETED")

        if inject_fault:

            evidence_id = "TRAFFIC:S003"

            if (
                strategy["evidence"][evidence_id]
                ["visitors_growth_pct"] >= 0
            ):
                raise RuntimeError(
                    "Fault test requires declining traffic"
                )

            strategy["strategy"]["findings"].append({
                "title": "Anna Nagar visitor traffic increased",
                "interpretation": (
                    "Anna Nagar visitor traffic increased "
                    "compared with the previous period."
                ),
                "confidence": "high",
                "evidence_ids": [evidence_id]
            })

            log_event(
                run_dir,
                "CONTROLLED_FAULT_INJECTED",
                {"evidence_id": evidence_id}
            )

        while True:

            save_json(
                run_dir / f"strategy_attempt_{revisions}.json",
                strategy
            )

            review = review_strategy(strategy)

            save_json(
                run_dir / f"review_attempt_{revisions}.json",
                review
            )

            decision = review["review"]["decision"]

            log_event(
                run_dir,
                f"REVIEW_{decision}"
            )

            if inject_fault and revisions == 0:

                fault_detected = (
                    decision == "REVISE"
                    and any(
                        issue["severity"] == "blocking"
                        and "TRAFFIC:S003" in
                            issue.get("evidence_ids", [])
                        for issue in review["review"]["issues"]
                    )
                )

                if not fault_detected:
                    raise RuntimeError(
                        "Reviewer failed the injected-fault test."
                    )

                log_event(
                    run_dir,
                    "INJECTED_FAULT_DETECTED"
                )

            if decision == "APPROVE":
                break

            if revisions >= MAX_REVISIONS:
                raise RuntimeError(
                    "Maximum revision attempts exceeded. "
                    "Report release blocked."
                )

            revisions += 1

            log_event(
                run_dir,
                "STRATEGY_REVISION_STARTED"
            )

            strategy = revise_strategy(strategy, review)

            log_event(
                run_dir,
                "STRATEGY_REVISION_COMPLETED"
            )

        llm_calls, usage = summarize_usage(log_file)

        summary = {
            "run_id": run_id,
            "status": "COMPLETED",
            "llm_calls": llm_calls,
            "token_usage": usage,
            "duration_seconds": round(
                time.monotonic() - started, 2
            ),
            "revisions": revisions,
            "fault_injected": inject_fault,
            "fault_detected": fault_detected,
            "human_inputs_requested": 0
        }

        save_json(
            run_dir / "approved_strategy.json",
            strategy
        )

        report_path = generate_report(
            analytics,
            strategy,
            review,
            summary,
            run_dir / "commercial_insights.md"
        )

        save_json(run_dir / "run_summary.json", summary)

        log_event(
            run_dir,
            "FINAL_REPORT_GENERATED"
        )

        status = "COMPLETED"

        print("\nWORKFLOW COMPLETED SUCCESSFULLY")
        print(json.dumps(summary, indent=4))
        print("\nReport:", report_path)

    except Exception as error:

        log_event(
            run_dir,
            "WORKFLOW_FAILED",
            {"error": str(error)}
        )

        save_json(
            run_dir / "run_summary.json",
            {
                "run_id": run_id,
                "status": "FAILED",
                "error": str(error),
                "duration_seconds": round(
                    time.monotonic() - started, 2
                )
            }
        )

        print("\nWORKFLOW FAILED:", error)
        print("Audit logs:", run_dir)

    return status


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--inject-fault",
        action="store_true"
    )

    args = parser.parse_args()

    status = run_workflow(
        inject_fault=args.inject_fault
    )

    if status != "COMPLETED":
        raise SystemExit(1)
