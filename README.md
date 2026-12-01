# NYC Unified Analytics on Microsoft Fabric

Course project (Itransition, Data Engineering). One analytics platform that combines
**mobility** (NYC Yellow Taxi), **environment** (OpenAQ air quality) and **economy**
(World Bank GDP, ECB USD/EUR) and **weather** (Open-Meteo) using the medallion architecture **Bronze → Silver → Gold**.

## Architecture

| Layer | Fabric item | Content |
|---|---|---|
| Bronze | Lakehouse `lh_bronze` | Raw data, unchanged, plus ingestion metadata |
| Silver | Lakehouse `lh_silver` | Cleaned, typed, deduplicated Delta tables + quarantine tables |
| Gold | Warehouse | Star schema (facts + dimensions) |
| Report | Power BI | Dashboards on the Warehouse semantic model |

Ingestion: Data Pipeline (taxi files) and Dataflow Gen2 (APIs). Transformation: PySpark notebooks.
See [docs/lineage.md](docs/lineage.md).

## Repository layout

```
config/sources.json   single source of truth: sources, months, table names
reference/            small committed reference data (monitor_zones.csv)
scripts/              local one-off scripts (profiling, monitor mapping)
fabric/               Fabric Git integration folder (*.Notebook, *.DataPipeline, ...)
integrations/         external programs: data quality bot, weather export job, JSON export (see Integrations)
grafana/              Grafana dashboard JSON
power_automate/       Power Automate flow contract (payload schema, sample) and exported definition
.github/workflows/    tests, scheduled weather export, manual JSON export
tests/                pytest tests; they load library notebook source files directly
docs/                 data dictionary, lineage, governance, data profile, sources, setup_fabric
```

## Setup from scratch

Step by step: [docs/setup_fabric.md](docs/setup_fabric.md) (Phase 0: capacity, workspace, Runtime 2.0, lakehouses, warehouse, Git; Phase 1: pipeline and dataflows; Phase 3: warehouse; Phase 5: orchestration and schedule).

### Local development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # put your OPENAQ_API_KEY here; .env is git-ignored
```

PySpark 4.1 needs Java 17 or newer. `JAVA_HOME` is exported in `.venv/bin/activate`.

### How to run tests

```bash
./scripts/run_tests.sh              # all tests; expected last line: "37 passed"
./scripts/run_tests.sh -k taxi      # only tests whose name contains "taxi"
```

The script activates `.venv` (Python + `JAVA_HOME`) and runs `pytest`. Running plain `pytest`
without the activated venv fails with errors at Spark start-up, because Java is not found.
Tests load the library notebooks exactly as Fabric runs them (see `tests/notebook_loader.py`).

### Local Gold check

```bash
source .venv/bin/activate
python scripts/check_gold.py 2024-01   # needs data/yellow_tripdata_2024-01.parquet and data/ecb_fx.csv
```

### Fabric runtime

The workspace uses **Fabric Runtime 2.0** (Spark 4.1, Python 3.13, Delta 4.2). Runtime 1.3 is in
end-of-support. Local tests use the same Spark version (`pyspark==4.1.1`).
Set in **Workspace settings** → **Data Engineering/Science** → **Spark settings** → **Environment** → **Runtime version** 2.0.

## How to run

Everything runs from one pipeline, **`pl_daily`** (scheduled daily at 06:00, Tashkent time):

```
Copy config → Lookup config → taxi months, zone files ┐
            └→ df_ecb, df_worldbank, df_openaq ────────┴→ nb_silver → refresh lh_silver endpoint
                                                          → Gold procedures (sequential) → refresh model
```

Manual run: open `pl_daily` → **Run**, then watch the **Output** tab (about 8 minutes).
To change months, sources or quality limits, edit `config/sources.json` and push: the pipeline copies
the config from GitHub at the start of each run. Details: [docs/setup_fabric.md](docs/setup_fabric.md#phase-5-orchestration-and-schedule).

## How to add a new source

Example: a new API source `<name>`. No existing code changes, only additions.

1. **Config.** Add a block to `config/sources.json`: `type`, `base_url`, `path`, `bronze_table`,
   `silver_table`, `quarantine_table`, `library` and any quality limits. Push.
2. **Bronze.** API: create Dataflow Gen2 `df_<name>` that reads `Files/config/sources.json` from
   `lh_bronze` (same first steps as `df_worldbank`), writes the `bronze_table` with **Replace**, and adds
   `source` and `load_ts`. File: add a **Copy data** activity in `pl_daily` with paths from config.
   Record the Bronze columns in [docs/sources.md](docs/sources.md#bronze-contract-for-api-tables).
3. **Silver rules.** Create notebook `nb_lib_<name>` with a pure function
   `transform_<name>(df) -> (silver, rejected)`, built from `split_by_rules` and `keep_first` in
   `nb_lib_common`, so every rejected row gets a `reject_reason`. Add `tests/test_<name>.py` and run `pytest`.
4. **Silver run.** In `nb_silver` add `%run nb_lib_<name>` and one cell like the World Bank one:
   ```python
   src = cfg["<name>"]
   raw = bronze_table(src)
   save_split(src, *transform_<name>(raw), raw.count())   # asserts silver + quarantine = Bronze rows
   ```
5. **Pipeline.** Add the dataflow activity to `pl_daily` and an **On success** arrow from it to `Run nb_silver`.
6. **Gold (if needed).** Create the table and a `load_<table>` procedure in `wh_gold`, then add the
   procedure name to `gold.load_procedures` in config. The pipeline itself does not change.
7. **Docs.** Add the tables to [docs/data_dictionary.md](docs/data_dictionary.md) and [docs/lineage.md](docs/lineage.md).
8. Commit from Fabric (Source control), then `git pull` locally.

A new taxi month needs only step 1: add it to `taxi.months`.

### When air quality monitors change

Monitor → taxi zone / borough mapping is a committed reference file, built locally with geopandas
(Fabric needs no geo libraries):

```bash
python scripts/map_monitors_to_zones.py   # uses openaq + taxi_zones settings from config
git add reference/monitor_zones.csv && git commit -m "Refresh monitor zones" && git push
```

Run it again after changing `openaq.parameters`, `radius_m` or `monitors_only`, or when OpenAQ adds a monitor.
Monitors outside NYC get `borough = "Outside NYC"` and an empty zone.

## Integrations

Three programs outside Fabric read Gold through the Warehouse SQL endpoint as one read-only Entra
service principal (workspace role **Viewer**). Setup click by click: [docs/integrations_setup.md](docs/integrations_setup.md).
Demo videos: [docs/demo_scripts.md](docs/demo_scripts.md).

```mermaid
flowchart LR
    OM[Open-Meteo API] -->|df_weather| B[(lh_bronze)]
    B -->|nb_silver| S[(lh_silver)]
    S -->|load procedures| G[(wh_gold<br/>vw_weather_enriched)]
    subgraph Fabric
        B
        S
        G
    end
    U[Telegram user] -->|/check| BOT[DQ bot<br/>Render, Docker]
    BOT -->|SQL, service principal| G
    BOT -->|SQL| S
    BOT -->|summary + HTML report| U
    GHA[GitHub Actions<br/>daily cron] -->|read view| G
    GHA -->|upsert by day| TS[(Neon Postgres<br/>TimescaleDB)]
    TS --> GR[Grafana Cloud<br/>shared dashboard]
    JX[JSON export<br/>GitHub Actions / CLI] -->|read period| G
    JX -->|upload API| DB[(Dropbox<br/>/exports)]
    DB -->|new file trigger| PA[Power Automate flow]
    PA -->|Gmail| M[E-mail with first rows]
    PA -->|Telegram Bot| P[Super-admin phone]
```

| # | Integration | Code | Runs on |
|---|---|---|---|
| 1 | Great Expectations + Telegram bot | `integrations/dq_bot/`, suites in `config/dq_suites.json` | Render free web service (webhook) |
| 2 | Weather source + export to a time-series DB + Grafana | Fabric: `nb_lib_weather`, `df_weather`, `FactWeatherDaily`, `vw_weather_enriched`; job: `integrations/weather_export/`; dashboard: `grafana/` | GitHub Actions cron, Neon, Grafana Cloud |
| 3 | JSON → Dropbox → Power Automate (Gmail + notification) | `integrations/file_export/`, `power_automate/` | GitHub Actions (manual) or CLI, Power Automate |

### How to run

```bash
source .venv/bin/activate
pip install -r integrations/requirements.txt          # once
python -m integrations.fabric_sql                      # check Fabric access of the service principal
python -m integrations.dq_bot.bot                      # bot in polling mode (local); on Render it uses a webhook
python -m integrations.weather_export.export_job       # Gold -> TimescaleDB (idempotent upsert)
python -m integrations.file_export.export_json --start 2024-03-01 --days 7   # Gold -> JSON -> Dropbox
```

### Environment variables (values never in Git)

| Name | Used by | Where it is set |
|---|---|---|
| `FABRIC_SQL_SERVER`, `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID`, `FABRIC_CLIENT_SECRET` | all three | `.env`, GitHub Actions secrets, Render |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` | bot | `.env`, Render (secret generated by Render) |
| `TIMESERIES_DB_URL` | weather export | `.env`, GitHub Actions secrets |
| `DROPBOX_APP_KEY`, `DROPBOX_APP_SECRET`, `DROPBOX_REFRESH_TOKEN` | JSON export | `.env`, GitHub Actions secrets |

Public links: bot `https://t.me/<bot username>`, Grafana `<shared dashboard link>` (filled after setup).
