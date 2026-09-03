# Azure Compliance Function

The scheduled cloud version of the [`vehicle-compliance-etl`](https://github.com/senseikartikey/vehicle-compliance-etl)
pipeline, packaged as an **Azure Functions app (Python v2 programming model)**.

A timer trigger runs `DailyComplianceETL` every day at **01:00 UTC** (`0 0 1 * * *`):

1. **Extract** – reads `USA_cars_datasets.csv` bundled with the function.
2. **Transform** – tags each vehicle with a mock "SAE-J1979" compliance status
   (`Compliant` / `Non-Compliant (Safety | Emissions | Ford Emissions)`).
3. **Load** – replaces the `ComplianceData` table in Azure SQL with the fresh output.

## Layout

| File | Purpose |
|------|---------|
| `function_app.py` | The function app – timer trigger + ETL logic. |
| `host.json` | Functions host config (extension bundle v4). |
| `USA_cars_datasets.csv` | Sample input data, deployed with the function. |
| `.funcignore` / `.vscode/` | Deployment ignore list and VS Code tasks. |

## Configuration

Set as **Application settings** on the Function App (never commit these):

| Setting | Notes |
|---------|-------|
| `DB_PASSWORD` | Azure SQL password – the function aborts if unset. |
| `AzureWebJobsStorage` | Standard Functions storage connection string. |

Server / database / username are currently constants at the top of
`function_app.py` – move them to app settings alongside `DB_PASSWORD` for a real
deployment.

## Run locally

```bash
pip install azure-functions pandas pyodbc sqlalchemy
func start
```

(There is no `requirements.txt` checked in yet – add one with the packages above
before deploying.)

Requires the [Azure Functions Core Tools](https://learn.microsoft.com/azure/azure-functions/functions-run-local)
and ODBC Driver 17 for SQL Server.

## Deploy

```bash
func azure functionapp publish <your-function-app-name>
```
