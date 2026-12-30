# Autonomous Commercial Insights System

An AI-powered multi-agent system that investigates retail
business performance, recommends commercial interventions,
and independently reviews those recommendations before
generating an executive report.

## Architecture

Synthetic Retail Data
    -> MySQL Database
    -> Data Validation
    -> SQL Analytics
    -> AI Strategy Agent
    -> AI Reviewer Agent
    -> Autonomous Revision Loop
    -> Executive Report and Dashboard

## Technology Stack

- Python
- MySQL
- SQL
- OpenAI Codex CLI
- JSON execution logs
- HTML and CSS

## Agent Responsibilities

### Data Validation
Detects duplicate transactions, invalid quantities,
missing references and revenue inconsistencies.

### Analytics
Analyzes revenue, orders, gross profit, store performance,
footfall, conversion and inventory availability.

### Strategy Agent
Uses an LLM to interpret analytical evidence and
recommend commercially relevant interventions.

### Reviewer Agent
Independently checks evidence, identifies unsupported
conclusions and approves or rejects recommendations.

### Orchestrator
A deterministic Python state machine that manages
execution, quality gates and bounded revision attempts.

## Verified Execution Results

Dataset:
- 64,176 transaction records
- 21,524 orders
- 4,924 unique customers
- 4 retail stores

Data quality:
- 64,174 valid records
- 2 rejected records
- 99.9969% data quality

Normal workflow:
- Execution time: 77.65 seconds
- LLM calls: 2
- Total tokens: 36,706
- Human inputs requested: 0

Controlled failure recovery:
- Execution time: 193.14 seconds
- LLM calls: 4
- Total tokens: 79,527
- Injected error successfully detected
- Strategy revised automatically
- Revised strategy approved
- Human inputs requested: 0

## Setup

Requirements:
- Python 3
- MySQL with window function support
- Authenticated Codex CLI supporting the execution flags
  used in agents/llm_client.py

Generate synthetic retail data:

    python data/generate_data.py

Create a MySQL database named
autonomous_commercial_insights.

Create the database tables:

    mysql -u root -p autonomous_commercial_insights < database/schema.sql

Generate and load the SQL data:

    python database/load_data.py

    mysql -u root -p autonomous_commercial_insights < database/load_data.sql

Create validation views:

    mysql -u root -p autonomous_commercial_insights < database/validation.sql

Create a dedicated local MySQL user with SELECT-only
permissions on the project database.

Configure its login path:

    mysql_config_editor set --login-path=commercial_insights --host=localhost --user=commercial_reader --password

If Codex is not available on PATH, set CODEX_BIN to
the installed Codex executable path.

## Run the system

Normal execution:

    python main.py

Controlled failure-recovery test:

    python main.py --inject-fault

Generate a dashboard from the most recent completed run:

    python -m agents.dashboard

## Responsible Automation

The system uses synthetic data only.

Database access is read-only for agents. The system
does not execute commercial interventions or change
production configurations.

LLM-generated recommendations require independent
review and human approval before implementation.

The controlled failure test deliberately introduces a
false analytical claim to evaluate reviewer detection
and autonomous correction.

## Limitations

- Short historical comparison window.
- Observational data does not establish causality.
- Reviewer approval is not a guarantee of factual accuracy.
- Manual time-saving benchmark has not yet been measured.
- Reported token counts are not equivalent to API charges.

