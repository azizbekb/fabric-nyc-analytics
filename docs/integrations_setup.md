# Integrations: setup guide (click by click)

Everything here is free. Secrets go only into `.env` locally (git-ignored), **GitHub → Settings → Secrets and
variables → Actions**, and **Render → Environment**. Names of all variables: [`.env.example`](../.env.example).

Order: **A** (shared Fabric access) → **B** (Integration 1) → **C** (Integration 2) → **D** (Integration 3).

**Push timing.** After `git push`, the next scheduled `pl_daily` run (06:00 Tashkent) reads the new config, which
calls `load_fact_weather_daily` and makes `nb_silver` read `bronze_weather_daily`. Do step **C.1** on the same day
as the push (Update all, create and run `df_weather`), or the scheduled run fails at Silver/Gold until you do.

Checked against the official docs on 2026-12-01: Fabric service principals, GX Core 1.25, python-telegram-bot 22.8,
Render free tier, Open-Meteo, Neon free plan + TimescaleDB, Grafana Cloud free + shared dashboards, Dropbox OAuth,
Power Automate licensing, Gmail connector policy, Notifications connector.

---

## A. Fabric access for external programs (service principal)

All three integrations read Gold through the **Warehouse SQL connection string** (TDS, port 1433) as an
Entra **service principal** (an app identity with a client secret). This is free (no Azure subscription needed).

### A.1 App registration

1. <https://entra.microsoft.com> → sign in with `aziz@azizboboqulovoutlook.onmicrosoft.com`.
2. **Entra ID** → **App registrations** → **+ New registration**.
3. Name `nyc-integrations`, **Supported account types**: *Accounts in this organizational directory only (Single tenant)*,
   no redirect URI → **Register**.
4. On **Overview** copy **Application (client) ID** → `FABRIC_CLIENT_ID`, **Directory (tenant) ID** → `FABRIC_TENANT_ID`.
5. **Certificates & secrets** → **Client secrets** → **+ New client secret** → description `integrations`,
   expires **90 days** → **Add** → copy the **Value** right away (shown once) → `FABRIC_CLIENT_SECRET`.

### A.2 Tenant setting

<https://app.fabric.microsoft.com> → gear icon → **Admin portal** → **Tenant settings** → section
**Developer settings** → **Service principals can call Fabric public APIs** (older docs call it
*Service principals can use Fabric APIs*) → **Enabled**, **Apply to: The entire organization** → **Apply**.
It can take up to 15 minutes to apply.

### A.3 Workspace access (read only)

Workspace `nyc-analytics` → **Manage access** → **+ Add people or groups** → type `nyc-integrations` → role
**Viewer** → **Add**. Viewer can read the Warehouse and the lakehouse SQL endpoints, nothing else.

### A.4 Server name

Workspace → `wh_gold` → **…** → **Copy SQL connection string**. It looks like
`xxxxxxxx.datawarehouse.fabric.microsoft.com` → `FABRIC_SQL_SERVER` (host only, no port).

### A.5 Check (local)

```bash
source .venv/bin/activate
pip install -r integrations/requirements.txt
python -m integrations.fabric_sql
```

Expected: the workspace list contains `nyc-analytics`, then a one-row table with `fact_taxi_rows`.
The first call to the Fabric REST API is required: a new service principal cannot log in to the SQL endpoint
before Fabric has seen it once. Fabric tokens of the service principal expire after 30 days without use.

---

## B. Integration 1: Great Expectations + Telegram bot

### B.1 Bot token

Telegram → **@BotFather** → `/newbot` → name `NYC Data Quality` → username e.g. `nyc_dq_azizbek_bot` → copy the
token → `TELEGRAM_BOT_TOKEN`. Then `/setcommands` → choose the bot → paste:

```
check - run data quality suites (all, or /check taxi)
suites - list suites
id - your chat id
help - help
```

### B.2 Local run (polling, optional)

With `.env` filled (A + B.1) and `WEBHOOK_BASE_URL` empty: `python -m integrations.dq_bot.bot`, then send `/check` to the bot.

### B.3 Always-on host: Render (free, webhook)

Why Render: free web service, no card needed, Docker support, outbound calls to Telegram and Fabric allowed.
It sleeps after 15 minutes without requests; a Telegram webhook request wakes it (about one minute), and Telegram
retries delivery, so the first `/check` after a pause answers late but does answer.

1. <https://render.com> → **Get Started** → sign up with GitHub.
2. **New +** → **Blueprint** → connect `azizbekb/fabric-nyc-analytics` → Render reads `render.yaml`.
3. Fill the variables marked *sync: false*: `TELEGRAM_BOT_TOKEN`, `FABRIC_SQL_SERVER`, `FABRIC_TENANT_ID`,
   `FABRIC_CLIENT_ID`, `FABRIC_CLIENT_SECRET` (`TELEGRAM_WEBHOOK_SECRET` is generated) → **Apply**.
4. Wait for **Live** in the service's **Events**. Logs end with the webhook set to `https://nyc-dq-bot-….onrender.com/telegram`.
   `RENDER_EXTERNAL_URL` and `PORT` come from Render; nothing points to localhost.
5. In Telegram: `/help`, `/suites`, `/check taxi`, `/check`.

Before recording, open the bot and send `/help` once to wake the service.

---

## C. Integration 2: weather → Fabric → TimescaleDB → Grafana

### C.1 Fabric part (new source through config)

1. Push the repo (config with the `weather` block, `nb_lib_weather`, `nb_silver`, Gold SQL files).
2. Fabric → workspace → **Source control** → **Update all**. New items: `nb_lib_weather`; in `wh_gold`:
   `FactWeatherDaily`, `load_fact_weather_daily`, `vw_weather_enriched`; changed: `nb_silver`, `load_dim_date`.
3. Dataflow: **+ New item** → **Dataflow Gen2** → name `df_weather` → **Create** → **Get data** → **Blank query**
   → paste [`drafts/df_weather.pq`](../drafts/df_weather.pq) (open the GitHub raw URL in a browser and copy from
   there) → **Next** → rename the query to `bronze_weather_daily`. Connection to `archive-api.open-meteo.com`:
   **Anonymous**, privacy **Public**. **Data destination** → **Lakehouse** → `lh_bronze` → **New table**
   `bronze_weather_daily` → update method **Replace** → **Save settings** → **Save & run**.
   After the first successful run, delete `drafts/df_weather.pq` and commit the item from Fabric (one copy of the code).
4. `pl_daily` → **Activities** → **Dataflow** → name `Run df_weather`, dataflow `df_weather` → arrow **On success**
   from `Copy config` to it and from it to `Run nb_silver` → **Save**. Check `dependsOn` in the committed
   `pipeline-content.json`: `Run nb_silver` must depend on seven activities.
5. **Run** `pl_daily`. Gold procedures come from `gold.load_procedures` in config, so the pipeline has no other change.
6. Check on `wh_gold`: `SELECT COUNT(*) FROM dbo.vw_weather_enriched;` → 182 (2024-01-01 … 2024-06-30).

### C.2 Time-series DB: Neon Postgres + TimescaleDB

Why not InfluxDB Cloud free or Grafana Cloud metrics: their free tiers keep data 30 / 14 days counted from
the point's timestamp, and our data is from 2024, so old points would be dropped or not queryable.
Neon free is permanent, needs no card, has no time-based retention, and supports the TimescaleDB extension
(Apache-2 features: hypertables).

1. <https://console.neon.tech> → sign up with GitHub → **Create project**: name `nyc-timeseries`, Postgres version
   default, region **AWS US East (N. Virginia)** → **Create**.
2. **Connect** → copy the connection string (`postgresql://…neon.tech/neondb?sslmode=require`) → `TIMESERIES_DB_URL`.
   The job creates the extension and tables itself ([`schema.sql`](../integrations/weather_export/schema.sql)).

### C.3 The external periodic job: GitHub Actions

1. GitHub repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**, one by one:
   `FABRIC_SQL_SERVER`, `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID`, `FABRIC_CLIENT_SECRET`, `TIMESERIES_DB_URL`.
2. **Actions** → **Weather export (Fabric Gold -> TimescaleDB)** → **Run workflow**. Log line:
   `Upserted 182 daily points into weather_enriched (2024-01-01 .. 2024-06-30)`.
3. Schedule: every day 02:30 UTC (`.github/workflows/weather_export.yml`). GitHub disables schedules in a public repo
   after 60 days without activity; re-enable with **Enable workflow**.

### C.4 Grafana Cloud dashboard

1. <https://grafana.com> → **Create free account** (no card) → create a stack → **Launch**.
2. **Connections** → **Data sources** → **+ Add new data source** → **PostgreSQL**. From the Neon connection string:
   **Host URL** `ep-…neon.tech:5432`, **Database name** `neondb`, **Username**, **Password**, **TLS/SSL Mode** `require`,
   **Version** the Neon Postgres version, **TimescaleDB** on → **Save & test** → *Database Connection OK*.
3. **Dashboards** → **New** → **Import** → upload [`grafana/nyc_weather_dashboard.json`](../grafana/nyc_weather_dashboard.json)
   → select the data source for *Neon TimescaleDB* → **Import**.
4. Public link: **Share** (top right) → **Share externally** → **Link access**: *Anyone with the link* → tick the
   confirmation → **Accept** → **Copy external link**. Put the link into the README and the e-mail.
   (Externally shared dashboards do not support template variables; this dashboard has none.)

---

## D. Integration 3: JSON → Dropbox → Power Automate → Gmail + mobile notification

### D.1 Feasibility (checked 2026-12-01)

| Question | Answer (source: Microsoft Learn) |
|---|---|
| Free Power Automate with the work account, no M365 licence? | **Yes**: *Power Automate Free* covers cloud flows with **standard** connectors for every work account in an Entra tenant (6,000 actions/day). |
| Personal Microsoft account? | **No**: personal accounts cannot sign in to the Power Automate portal any more (deprecated 2025). |
| Developer Plan? | **No**: since 2026-11-15 sign-up no longer creates a developer environment; old ones are suspended from 2026-12-15. |
| Dropbox trigger, Gmail, Data operations | Standard connectors: available in Free. |
| "Send me a mobile notification" | **Deprecated**: the Power Automate mobile app was retired on 2026-08-31 and no longer gets pushes. So the rooted phone does not matter. |
| Gmail + Dropbox in one flow | Blocked for `@gmail.com` accounts with Microsoft's shared Google app (Dropbox is not on Google's allow list; the flow is saved **disabled**). Fix: **Bring your own application** (own Google OAuth client), which Microsoft documents for services outside the list. |
| Mobile notification replacement | **Telegram Bot** connector → message to the super-admin's Telegram (push on the phone). It is a **premium** connector: start the free **90-day Power Automate Premium trial** from the designer. |

### D.2 Dropbox app (upload API)

1. <https://www.dropbox.com/developers/apps> → **Create app** → **Scoped access** → **App folder** → name
   `nyc-analytics-export` → **Create app**.
2. **Permissions** tab → tick `files.content.write` and `files.content.read` → **Submit**.
3. **Settings** tab → **App key** → `DROPBOX_APP_KEY`, **App secret** (**Show**) → `DROPBOX_APP_SECRET`.
4. Locally: `python -m integrations.file_export.dropbox_auth` → open the link → **Allow** → paste the code →
   the printed `DROPBOX_REFRESH_TOKEN=…` goes to `.env` and to GitHub secrets (together with key and secret).
   Refresh tokens do not expire; the SDK gets a new 4-hour access token by itself.
5. Test: `python -m integrations.file_export.export_json --start 2024-03-01 --days 7` → Dropbox shows
   `Apps/nyc-analytics-export/exports/nyc_daily_2024-03-01_2024-03-07.json`.
   From GitHub: **Actions** → **JSON export to Dropbox** → **Run workflow** (inputs `start`, `days`).

### D.3 Google OAuth client for Gmail (Bring your own application)

1. <https://console.cloud.google.com> → project picker → **New project** `nyc-flow` → **Create**.
2. **APIs & Services** → **Library** → **Gmail API** → **Enable**.
3. **Google Auth Platform** (OAuth consent screen) → **Get started**: app name `NYC flow`, support e-mail = your Gmail
   → **Audience: External** → contact e-mail → **Create**. **Branding** → **Authorized domains** → add `azure-apim.net`.
   **Audience** → **Test users** → **+ Add users** → your Gmail. **Data access** → **Add or remove scopes** →
   `https://mail.google.com/` → **Update** → **Save**.
4. **Clients** → **+ Create client** → **Web application** → **Authorized redirect URIs** →
   `https://global.consent.azure-apim.net/redirect` → **Create** → copy **Client ID** and **Client secret**
   (they stay in Power Automate only, never in Git).

### D.4 The cloud flow

<https://make.powerautomate.com> with the work account → **+ Create** → **Automated cloud flow** →
name `NYC daily report` → trigger **Dropbox – When a file is created** → **Create**.

| # | Step | Settings |
|---|---|---|
| 1 | Dropbox **When a file is created** | sign in to Dropbox; **Folder** `/Apps/nyc-analytics-export/exports`; **Infer Content Type** `No` |
| 2 | **Data operation – Parse JSON** (rename `Parse JSON`) | **Content** (expression): `json(base64ToString(triggerBody()?['$content']))`; **Schema**: paste [`power_automate/payload_schema.json`](../power_automate/payload_schema.json) (or **Use sample payload** with `sample_payload.json`) |
| 3 | **Data operation – Create HTML table** | **From** (expression): `take(body('Parse_JSON')?['rows'], body('Parse_JSON')?['preview_rows'])`; **Columns** Automatic |
| 4 | **Gmail – Send email (V2)** | new connection → **Authentication type** *Bring your own application* → Client ID / secret from D.3 → sign in (Google shows "unverified app": **Advanced** → **Go to …**). **To**: the recipients separated by `;`. **Subject** (expression): `concat('NYC daily report ', body('Parse_JSON')?['period']?['start'], ' to ', body('Parse_JSON')?['period']?['end'])`. **Body**: `<h2>` title, a sentence with `row_count`, then the **Output** of step 3. **Is HTML** `Yes` (in *Advanced parameters*) |
| 5 | **Telegram Bot – Send Message** (premium → **Start free trial**) | **Bot Token**: the bot token from B.1; **Chat ID**: super-admin's id (send `/id` to the bot); **Text**: `New NYC report: ` + file name (dynamic **File name** from step 1) + ` — e-mail sent`. Step **Settings** → **Secure inputs** On, so the token is hidden in run history |

**Save** → **Test** → **Manually** → run the JSON export (D.2) with a **new** period → the run shows all steps green,
the e-mail arrives with the date in the subject, the phone gets the Telegram push.

Notes: the trigger polls (a run starts within a few minutes). Overwriting an existing file does not start the flow
(it is not *created*), so a rerun of the same period does not send e-mails twice.
If the Gmail step is still blocked, the fallback is **Mail – Send an email notification (V3)** (standard, sender is
Microsoft's no-reply address; the docs say it may be restricted for new tenants).

### D.5 Export the flow into the repo

**My flows** → `NYC daily report` → **…** → **Export** → **Package (.zip)** → name → **Export**. Unzip, open
`Microsoft.Flow/flows/*/definition.json`, replace the bot token with `<TELEGRAM_BOT_TOKEN>` and the chat id
with `<CHAT_ID>`, save it as `power_automate/flow_definition.json` and commit only that file (never the zip).
Check with `git diff --cached` that no token is inside.
