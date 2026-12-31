# Autonomous Commercial Insights System

An evidence-driven, multi-agent retail analytics workflow built with Python, MySQL and Codex. It investigates declining sales, identifies commercially meaningful patterns, recommends measurable interventions, and independently reviews the recommendations before releasing an executive report.

**Live dashboard:** [View the executive dashboard](https://mayank1122.github.io/autonomous-commercial-insights/) (GitHub Pages must be enabled for this published snapshot to load).

**Execution evidence:** [Read the execution transcript](docs/execution_transcript.md) · [Dashboard source](docs/index.html)

## Architecture

```text
Synthetic retail CSVs
        |
        v
     MySQL
        |
        v
Data validation and SQL analytics
        |
        v
Strategy Agent (Codex)
        |
        v
Independent Reviewer Agent (Codex)
     /              \
APPROVE           REVISE
   |                 |
   |       Strategy Revision Agent
   |                 |
   |<----- Re-review |
   v
Markdown report + HTML dashboard
```

The data-validation and analytics components use deterministic SQL and Python.
The strategy, review and revision roles are separate LLM sessions. A deterministic
orchestrator coordinates the quality gates and limits revision attempts.

## What the system does

- Validates and quarantines duplicate or invalid transaction lines.
- Compares the latest complete 28-day sales window against the preceding 28 days.
- Investigates store, category, traffic, conversion, and inventory performance.
- Generates evidence-linked commercial findings and testable recommendations.
- Rejects and revises strategies when the independent reviewer identifies material errors.
- Captures prompts, final responses, execution events, elapsed time and token usage.

All data is synthetic. No former-employer data is used.

## Verified demonstration

| Metric | Normal run | Controlled fault recovery |
|---|---:|---:|
| Status | Completed | Completed |
| Recorded duration | 77.65 s | 193.14 s |
| LLM calls | 2 | 4 |
| Total input + output tokens | 36,706 | 79,527 |
| Cached input tokens (subset of input) | 17,920 | 30,592 |
| Revision attempts | 0 | 1 |
| Human inputs requested after launch | 0 | 0 |

The dataset contains 64,176 raw transaction records, of which 64,174 passed validation. Two deliberately introduced bad records were rejected.

In the controlled test, an intentionally false claim asserted that Anna Nagar visitor traffic had increased. The reviewer independently identified that traffic actually fell from 4,393 to 3,322 (24.38%), rejected the strategy, and approved the corrected draft following one automated revision.

A human initiates each run. Manual setup and development time are not included in the recorded durations. The fault was intentionally seeded, rather than an unplanned production incident. A manual time-saving benchmark has not yet been measured.

---

## Prerequisites

- Git
- Python 3, tested on Python 3.15.2
- A running MySQL server, tested on MySQL 9.7.4; window functions must be supported
- The MySQL command-line client and `mysql_config_editor`
- An authenticated Codex CLI that supports the options in `agents/llm_client.py`
- An active AI usage allowance for live LLM calls

Only the Python standard library is used; there are no external Python package dependencies.

## First-time setup

### 1. Clone the repository

```bash
git clone https://github.com/mayank1122/autonomous-commercial-insights.git
cd autonomous-commercial-insights

python3 -m venv .venv
source .venv/bin/activate
python --version
```

On macOS, if you installed MySQL using its native installer and the command is not found, check its installation location. The following path is typical but should be verified on your system:

```bash
export PATH="/usr/local/mysql/bin:$PATH"
mysql --version
```

### 2. Confirm MySQL and Codex access

```bash
mysql -u root -p -e "SELECT VERSION();"
codex --version
codex login status
```

If the Codex executable is not on your PATH, set `CODEX_BIN` to its actual installed path before running the program.

For the specific ChatGPT desktop installation used in this demo on macOS:

```bash
export CODEX_BIN="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
"$CODEX_BIN" --version
"$CODEX_BIN" login status
```

This bundled executable path is installation-specific; use the standard installed Codex CLI where available.

### 3. Generate the synthetic retail data

```bash
python data/generate_data.py
ls -lh data
```

Five CSV files are generated: stores, products, transactions, store traffic and daily inventory.

### 4. Create the schema and load the data

**Run this section only for a new, empty project database.** Do not repeat the import into a populated database.

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS autonomous_commercial_insights;"

mysql -u root -p autonomous_commercial_insights < database/schema.sql

python database/load_data.py

mysql -u root -p autonomous_commercial_insights < database/load_data.sql

mysql -u root -p autonomous_commercial_insights < database/validation.sql
```

Verify the loaded tables:

```bash
mysql -u root -p autonomous_commercial_insights -e "SHOW TABLES;"
```

The schema and views preserve raw transactions, including deliberately introduced validation errors.

### 5. Configure read-only agent access

Connect to MySQL using an administrator account:

```bash
mysql -u root -p
```

Execute the following SQL once to create the project's dedicated local read-only account:

```sql
CREATE USER 'commercial_reader'@'localhost'
IDENTIFIED BY RANDOM PASSWORD;

GRANT SELECT ON autonomous_commercial_insights.*
TO 'commercial_reader'@'localhost';

EXIT;
```

Securely save the generated password. Never put it into source code, the Git repository or an execution transcript. If the account already exists, use its current credentials instead of creating it again.

Configure the named login path:

```bash
mysql_config_editor set --login-path=commercial_insights --host=localhost --user=commercial_reader --password
```

Enter the generated password when prompted.

Verify read-only connectivity:

```bash
mysql --login-path=commercial_insights autonomous_commercial_insights -e "SELECT COUNT(*) FROM transactions_clean;"
```

Expected clean row count: 64,174.

### 6. Test the deterministic components

```bash
python -m agents.data_validation
python -m agents.analytics
```

Validation and analytics run locally in MySQL and do not consume LLM tokens.

## Run the complete autonomous workflow

From the project root, with the virtual environment active and database access configured:

```bash
python main.py
```

The system runs validation, analytics, strategy generation, independent review and report generation. A review rejection triggers a bounded strategy revision and another independent review.

The terminal prints the unique run ID, number of LLM calls, measured token usage, recorded duration and report location.

### Run the controlled error-recovery demonstration

```bash
python main.py --inject-fault
```

The orchestrator intentionally inserts a false statement about traffic into the draft. The reviewer must identify it as a blocking issue. If detection fails or review does not approve within the revision limit, the workflow fails closed instead of releasing a report.

Both workflow commands consume live AI usage. Run each once unless repeating a test is necessary.

### Generate and open the dashboard

```bash
python -m agents.dashboard
```

This selects the newest completed run. To select a given run:

```bash
python -m agents.dashboard --run-id YOUR_RUN_ID
```

Replace `YOUR_RUN_ID` with the printed identifier.

On macOS, open the latest generated HTML file:

```bash
open "$(ls -t reports/commercial_insights_*.html | head -1)"
```

On other systems, open the generated HTML file in a browser. No server or additional packages are required.

The checked-in `docs/index.html` is a static demonstration snapshot, not a live connection to the database.

## Optional: run individual LLM agents

These commands are useful for debugging and consume live AI usage:

```bash
python -m agents.strategy
python -m agents.reviewer
```

The reviewer reads the strategy generated by the previous command. To exercise the actual automated coordination, use `python main.py` instead.

## Project structure

```text
agents/
    analytics.py         SQL-derived analytical evidence
    data_validation.py   Validation and data quality gate
    strategy.py          LLM-generated commercial strategy
    reviewer.py          Independent LLM review
    llm_client.py        Codex integration and usage logging
    reporting.py         Markdown report rendering
    dashboard.py         HTML dashboard rendering
database/
    schema.sql           MySQL table definitions
    load_data.py         Generates batch SQL from synthetic CSVs
    validation.sql       Data quality views
    db.py                Read-only MySQL query interface
data/
    generate_data.py     Synthetic data generator
docs/
    index.html           Published static dashboard
    execution_transcript.md  Curated execution evidence
main.py                  Orchestrator and controlled fault test
requirements.txt         Python dependencies (standard library only)
```

Each complete run writes audit artifacts into `logs/runs/<run_id>/`:

- `workflow.jsonl`: orchestration events
- `llm_calls.jsonl`: actual agent prompts, final responses and token usage
- `data_validation.json`: validation results
- `analytics.json`: numerical evidence
- `strategy_attempt_*.json`: strategy drafts
- `review_attempt_*.json`: independent review decisions
- `approved_strategy.json`: approved findings and recommendations
- `run_summary.json`: execution metrics
- `commercial_insights.md`: final report

Generated local logs and data are ignored by Git. Review logs before sharing them because they contain model inputs and outputs.

## Responsible automation and limitations

- AI agents receive aggregated analytical evidence rather than database credentials.
- Agent database access is read-only; commercial decisions, customer contact and production writes require human approval.
- The automated test proves recovery from one deliberately injected contradiction, not reliability against every possible error.
- Observational short-window data does not establish causality. Recommendations require controlled evaluation.
- Reviewer approval does not guarantee every claim is correct.
- Recorded token counts are not a monetary cost estimate; cached input is not counted twice.
- The recorded duration is measured just before final report writing. Manual time savings remain unmeasured.
