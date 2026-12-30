import json
from datetime import datetime, timezone
from pathlib import Path
from database.db import run_query


def validate_data():

    query = """
        SELECT
            validation_reason,
            COUNT(*) AS records
        FROM transactions_validation
        GROUP BY validation_reason
    """

    results = run_query(query)

    total_records = sum(
        int(row["records"]) for row in results
    )

    valid_records = sum(
        int(row["records"])
        for row in results
        if row["validation_reason"] == "VALID"
    )

    rejected_records = total_records - valid_records

    quality_score = (
        round(valid_records / total_records * 100, 4)
        if total_records else 0
    )

    status = (
        "PASS"
        if total_records > 0 and quality_score >= 99
        else "FAIL"
    )

    report = {
        "agent": "Data Validation Agent",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "total_records": total_records,
        "valid_records": valid_records,
        "rejected_records": rejected_records,
        "data_quality_score": quality_score,
        "validation_details": results,
        "recommendation": (
            "Proceed with clean data"
            if status == "PASS"
            else "Stop workflow and investigate data quality"
        )
    }

    log_dir = Path(__file__).resolve().parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "data_validation.json"

    with open(log_file, "w") as file:
        json.dump(report, file, indent=4)

    return report


if __name__ == "__main__":

    report = validate_data()

    print(json.dumps(report, indent=4))
