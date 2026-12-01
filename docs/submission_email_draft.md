# Submission e-mail draft

Send on Tuesday 08.12.2026, before 12:00 UTC (17:00 Tashkent). One e-mail only, all links checked in a private window.

---

**Subject:** Data Engineering integrations — Azizbek Bobokulov

Hello,

Azizbek Bobokulov, Data Engineering. Repository: https://github.com/azizbekb/fabric-nyc-analytics (see README, section "Integrations").

**1. Great Expectations + Telegram bot**
Video: <link>
Six GX suites (nulls, ranges, allowed sets, unique keys, row counts, quantiles, means) on Fabric Gold and Silver, run from a Telegram bot (`/check`, `/check taxi`); the reply has a pass/fail summary with top failures and an HTML report. The bot runs on Render and reads Fabric through a read-only service principal; one check fails on real data (missing passenger counts).

**2. Weather + time-series DB + Grafana**
Video: <link> · Dashboard: <public Grafana link>
Open-Meteo weather added through config, Bronze → Silver → Gold, enriched with daily taxi trips and air quality. A daily GitHub Actions job upserts it into TimescaleDB (Neon), shown in a public Grafana Cloud dashboard.

**3. Power Automate**
Video: <link>
JSON for a chosen period is uploaded to Dropbox through the API; a cloud flow parses it and sends Gmail e-mails with the date in the subject and the first rows as a table. The mobile notification goes to the super-admin through Telegram, because Microsoft retired the Power Automate mobile app on 31.08.2026.

Azizbek Bobokulov
