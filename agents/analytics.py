import json
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

from database.db import run_query
from agents.data_validation import validate_data


def percentage_change(current, previous):

    if previous == 0:
        return None

    return round(
        (current - previous) / previous * 100, 2
    )


def get_periods():

    result = run_query("""
        SELECT MAX(transaction_date) AS latest_date
        FROM transactions_clean
    """)

    current_end = date.fromisoformat(
        result[0]["latest_date"]
    )

    current_start = current_end - timedelta(days=27)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=27)

    return {
        "previous_start": str(previous_start),
        "previous_end": str(previous_end),
        "current_start": str(current_start),
        "current_end": str(current_end)
    }


def compare_sales(periods, dimensions):

    dimension_sql = {
        "overall": "",
        "store": "t.store_id, s.store_name, s.city",
        "category": "t.category",
        "store_category": "t.store_id, s.store_name, t.category"
    }

    group_fields = dimension_sql[dimensions]

    select_fields = (
        group_fields + "," if group_fields else ""
    )

    group_by = (
        ", " + group_fields if group_fields else ""
    )

    query = f"""
        SELECT

            CASE
                WHEN t.transaction_date >=
                    '{periods["current_start"]}'
                THEN 'current'
                ELSE 'previous'
            END AS period,

            {select_fields}

            ROUND(SUM(t.revenue), 2) AS revenue,

            COUNT(DISTINCT t.order_id) AS orders,

            SUM(t.quantity) AS units,

            ROUND(
                SUM(
                    (t.selling_price - t.unit_cost)
                    * t.quantity
                ), 2
            ) AS gross_profit

        FROM transactions_clean t

        LEFT JOIN stores s
            ON t.store_id = s.store_id

        WHERE t.transaction_date BETWEEN
            '{periods["previous_start"]}'
            AND '{periods["current_end"]}'

        GROUP BY period {group_by}
    """

    return run_query(query)


def compare_traffic(periods):

    return run_query(f"""
        SELECT

            CASE
                WHEN t.date >= '{periods["current_start"]}'
                THEN 'current'
                ELSE 'previous'
            END AS period,

            t.store_id,
            s.store_name,

            SUM(t.visitors) AS visitors,
            SUM(t.orders) AS orders,

            ROUND(
                SUM(t.orders) * 100.0
                / NULLIF(SUM(t.visitors), 0), 2
            ) AS conversion_rate

        FROM store_traffic t

        JOIN stores s
            ON t.store_id = s.store_id

        WHERE t.date BETWEEN
            '{periods["previous_start"]}'
            AND '{periods["current_end"]}'

        GROUP BY period, t.store_id, s.store_name
    """)


def compare_inventory(periods):

    return run_query(f"""
        SELECT

            CASE
                WHEN i.date >= '{periods["current_start"]}'
                THEN 'current'
                ELSE 'previous'
            END AS period,

            i.store_id,
            s.store_name,
            p.category,

            ROUND(
                AVG(i.in_stock) * 100, 2
            ) AS availability_rate

        FROM inventory_daily i

        JOIN stores s
            ON i.store_id = s.store_id

        JOIN products p
            ON i.product_id = p.product_id

        WHERE i.date BETWEEN
            '{periods["previous_start"]}'
            AND '{periods["current_end"]}'

        GROUP BY
            period,
            i.store_id,
            s.store_name,
            p.category
    """)


def build_comparison(rows, keys, metrics):

    grouped = {}

    for row in rows:

        key = tuple(row[k] for k in keys)

        if key not in grouped:

            grouped[key] = {
                k: row[k] for k in keys
            }

        grouped[key][row["period"]] = {

            metric: (
                float(row[metric])
                if row[metric] != "NULL"
                else None
            )

            for metric in metrics
        }

    output = []

    for item in grouped.values():

        previous = item.get("previous", {})
        current = item.get("current", {})

        for metric in metrics:

            old = previous.get(metric)
            new = current.get(metric)

            if old is None or new is None:
                item[f"{metric}_change"] = None
                item[f"{metric}_growth_pct"] = None
                continue

            item[f"{metric}_change"] = round(new - old, 2)

            item[f"{metric}_growth_pct"] = percentage_change(
                new, old
            )

        output.append(item)

    return output


def analyze_data():

    quality = validate_data()

    if quality["status"] != "PASS":
        raise Exception(
            "Data validation failed. Analytics stopped."
        )

    periods = get_periods()

    coverage = run_query(f"""
        SELECT
            COUNT(DISTINCT transaction_date) AS available_days
        FROM transactions_clean
        WHERE transaction_date BETWEEN
            '{periods["previous_start"]}'
            AND '{periods["current_end"]}'
    """)

    if int(coverage[0]["available_days"]) != 56:
        raise Exception(
            "Incomplete dates in the comparison window."
        )

    sales_metrics = [
        "revenue", "orders", "units", "gross_profit"
    ]

    overall = build_comparison(
        compare_sales(periods, "overall"),
        [],
        sales_metrics
    )

    stores = build_comparison(
        compare_sales(periods, "store"),
        ["store_id", "store_name", "city"],
        sales_metrics
    )

    categories = build_comparison(
        compare_sales(periods, "category"),
        ["category"],
        sales_metrics
    )

    store_categories = build_comparison(
        compare_sales(periods, "store_category"),
        ["store_id", "store_name", "category"],
        sales_metrics
    )

    traffic = build_comparison(
        compare_traffic(periods),
        ["store_id", "store_name"],
        ["visitors", "orders", "conversion_rate"]
    )

    inventory = build_comparison(
        compare_inventory(periods),
        ["store_id", "store_name", "category"],
        ["availability_rate"]
    )

    ranked_declines = sorted(
        [
            item for item in store_categories
            if item["revenue_change"] is not None
            and item["revenue_change"] < 0
        ],
        key=lambda item: item["revenue_change"]
    )

    report = {
        "agent": "Analytics Agent",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "COMPLETED",
        "periods": periods,
        "overall": overall,
        "stores": stores,
        "categories": categories,
        "store_categories": store_categories,
        "traffic": traffic,
        "inventory": inventory,
        "top_revenue_declines": ranked_declines[:5]
    }

    log_dir = Path(__file__).resolve().parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)

    with open(log_dir / "analytics.json", "w") as file:
        json.dump(report, file, indent=4)

    return report


if __name__ == "__main__":

    report = analyze_data()

    print("\nANALYTICS COMPLETED SUCCESSFULLY")

    print("\nOVERALL PERFORMANCE")
    print(json.dumps(report["overall"], indent=4))

    print("\nTOP 5 REVENUE DECLINES")
    print(json.dumps(
        report["top_revenue_declines"], indent=4
    ))

    print("\nFull report saved to logs/analytics.json")
