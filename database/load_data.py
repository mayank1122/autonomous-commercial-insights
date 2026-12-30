import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
SQL_FILE = PROJECT_DIR / "database" / "load_data.sql"

table_mapping = {
    "stores.csv": "stores",
    "products.csv": "products",
    "inventory_daily.csv": "inventory_daily",
    "store_traffic.csv": "store_traffic",
    "transactions.csv": "transactions_raw"
}

batch_size = 1000


def sql_value(value):
    value = value.replace("\\", "\\\\").replace("'", "''")
    return "'" + value + "'"


def write_batch(sql_file, table_name, columns, rows):

    column_names = ", ".join(
        f"`{column}`" for column in columns
    )

    values = ",\n".join(rows)

    sql_file.write(
        f"INSERT INTO `{table_name}` "
        f"({column_names}) VALUES\n{values};\n\n"
    )


with open(SQL_FILE, "w", encoding="utf-8") as sql_file:

    sql_file.write(
        "USE autonomous_commercial_insights;\n"
    )

    sql_file.write("START TRANSACTION;\n\n")

    for filename, table_name in table_mapping.items():

        csv_path = DATA_DIR / filename

        with open(csv_path, newline="", encoding="utf-8") as csv_file:

            reader = csv.reader(csv_file)
            columns = next(reader)

            batch = []
            total_rows = 0

            for row in reader:

                values = ", ".join(
                    sql_value(value) for value in row
                )

                batch.append(f"({values})")
                total_rows += 1

                if len(batch) >= batch_size:

                    write_batch(
                        sql_file,
                        table_name,
                        columns,
                        batch
                    )

                    batch = []

            if batch:

                write_batch(
                    sql_file,
                    table_name,
                    columns,
                    batch
                )

        print(f"{table_name}: {total_rows:,} rows prepared")

    sql_file.write("COMMIT;\n")


print("\nSQL loading script generated successfully.")
print(f"Output file: {SQL_FILE}")
