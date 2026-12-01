# Demo video scripts (silent)

Common setup for all three videos:

- OBS Studio: **Settings → Video** → base and output resolution **1920×1080**, 30 FPS; **Output** → recording format
  `mp4`, encoder x264 or hardware. Record a **Display Capture** (landscape). No microphone (**Audio** → disable Mic/Aux).
- Browser zoom 125 % so text is legible; close other tabs; hide bookmarks bar; dark or light theme, but the same in all videos.
- Instead of narration, show **title cards**: a full-screen text slide (e.g. a browser tab with a big heading, or an
  OBS **Text (FreeType 2)** source, white on dark, font size 64) for 3–4 seconds before each step. The texts are given below
  as `CARD:`.
- Upload: YouTube → **Visibility: Unlisted** (anyone with the link can watch) or Google Drive → **Share → Anyone with the link**.
  Check the link in a private browser window before sending.
- Never show `.env`, Render environment values, GitHub secret values, the bot token or client secrets on screen.

---

## Video 1: Great Expectations + Telegram bot (≈ 3–4 min)

Before recording: send `/help` to the bot to wake the Render service; open tabs: GitHub repo, Render service page, Telegram Web (or phone mirrored with scrcpy).

1. `CARD: Integration 1 — Data quality checks with Great Expectations, triggered from Telegram`
2. GitHub: open `config/dq_suites.json`, scroll slowly through the six suites. `CARD: Expectations: nulls, ranges, allowed sets, unique grain keys, row counts, quantiles, means — thresholds from config/sources.json`
3. Open `integrations/dq_bot/queries/taxi_silver.sql` (4 s), then `docs/governance.md` → section *Automated checks* (5 s).
4. `CARD: The bot runs in the cloud (Render, Docker) and reads Fabric Gold/Silver via the SQL endpoint with a service principal`
   Show the Render service page: status **Live**, URL `…onrender.com` (not localhost). Do not open Environment.
5. Telegram: `/help` → reply. `/suites` → reply.
6. `CARD: Run one suite` → `/check fx` → wait → summary with ✅ and the HTML file.
7. `CARD: Run all suites` → `/check` → wait (≈ 1–2 min, keep recording; speed up 4× in editing if needed) →
   summary shows ❌ `taxi_silver` with the top failure `passenger_missing_share: N of 182 rows break the rule`.
8. `CARD: Full report (HTML) attached by the bot` → open the attached `dq_report_all_….html` in the browser,
   scroll, point the mouse at the red **FAILED** row.
9. `CARD: Real data issue: TLC leaves passenger_count empty for ~10 % of trips — kept with a flag, not used in measures`
10. `CARD: Unknown suite is handled` → `/check nope` → reply lists available suites.
11. GitHub → **Actions** → **Tests** → last green run (pure functions tested: suite selection, summary formatting). End card: `github.com/azizbekb/fabric-nyc-analytics`.

## Video 2: Weather + external job + time-series DB + Grafana (≈ 4 min)

1. `CARD: Integration 2 — Weather as a new source, exported by an external job to TimescaleDB, analysed in Grafana`
2. GitHub `config/sources.json` → the `weather` block. `CARD: New source = config entry + small transform + table`
3. Open `fabric/nb_lib_weather.Notebook/notebook-content.py` (rules, temp bucket, rainy flag), then
   `fabric/wh_gold.Warehouse/dbo/Views/vw_weather_enriched.sql`. `CARD: Enriched = weather + daily taxi trips + PM2.5/NO2/O3 + weekday`
4. Fabric: `pl_daily` canvas with `Run df_weather` → **Monitor** → last run **Succeeded**. `wh_gold` → new SQL query:
   `SELECT TOP 10 * FROM dbo.vw_weather_enriched ORDER BY [date];` → run.
5. `CARD: External periodic job: GitHub Actions cron (daily 02:30 UTC)` → GitHub `.github/workflows/weather_export.yml` (show `schedule`),
   then **Actions** → **Weather export** → list of scheduled runs → **Run workflow** → open the run → log line
   `Upserted 182 daily points …`.
6. `CARD: Idempotent: upsert by day — rerun does not duplicate points` → run it a second time; then in Neon
   **SQL Editor**: `SELECT count(*) FROM weather_enriched;` → 182, and `SELECT * FROM export_runs ORDER BY run_at DESC;` → two runs.
7. `CARD: Grafana Cloud dashboard (public link)` → open the externally shared link in a private window (proves it is public).
   Hover over: temperature, precipitation, trips vs temperature, PM2.5 vs wind, the three bar charts. Show **Last export** = minutes ago.
8. Change the time range to March 2024 (dashboard owner view) → panels update. End card with repo link.

## Video 3: JSON → Dropbox → Power Automate → Gmail + mobile notification (≈ 3 min)

Before recording: phone screen mirrored with `scrcpy` (or film the phone notification separately and cut it in);
Gmail inbox open; flow **On**; choose a period that was **not** exported before (e.g. 2024-04-01, 5 days).

1. `CARD: Integration 3 — JSON from Gold uploaded to Dropbox via API starts a Power Automate cloud flow`
2. GitHub `integrations/file_export/export_json.py` (10 s). `CARD: Period is a parameter`
3. GitHub **Actions** → **JSON export to Dropbox** → **Run workflow**, `start = 2024-04-01`, `days = 5` → run → log
   `Uploaded 5 rows to Dropbox /exports/nyc_daily_2024-04-01_2024-04-05.json`.
4. Dropbox web → `Apps/nyc-analytics-export/exports` → the new file → preview the JSON.
5. Power Automate → **My flows** → `NYC daily report` → show the designer (trigger, Parse JSON, Create HTML table, Gmail, Telegram). `CARD: Flow: new file → read JSON → e-mail with the first rows → mobile notification`
6. **Run history** → the new run (refresh until it appears, the trigger polls every few minutes; cut the waiting) → open it → all steps green; expand Parse JSON output.
7. Gmail → the e-mail: subject `NYC daily report 2024-04-01 to 2024-04-05`, body with the HTML table of the first rows. Show it in the second recipient's inbox too.
8. Phone: Telegram push "New NYC report: nyc_daily_2024-04-01_2024-04-05.json — e-mail sent". `CARD: Mobile notification to the super-admin (Telegram; the Power Automate mobile app was retired on 2026-08-31)`
9. End card with repo link.
