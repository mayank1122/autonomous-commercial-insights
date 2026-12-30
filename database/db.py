import csv
import io
import subprocess


def run_query(query):

    command = [
        "mysql",
        "--no-defaults",
        "--login-path=commercial_insights",
        "--user=commercial_reader",
        "--host=localhost",
        "--database=autonomous_commercial_insights",
        "--batch",
        "--raw",
        "-e",
        query
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=60
    )

    reader = csv.DictReader(
        io.StringIO(result.stdout),
        delimiter="\t"
    )

    return list(reader)
