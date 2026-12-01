"""Telegram bot: /check runs the data quality suites and replies with a summary and an HTML report.

Webhook mode when WEBHOOK_BASE_URL (or Render's RENDER_EXTERNAL_URL) is set, long polling otherwise (local runs).
"""
import asyncio
import io
import os
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from integrations.dq_bot import checks, report
from integrations.settings import env

HELP = (
    "NYC analytics data quality bot (Great Expectations on the Fabric Gold and Silver layers).\n\n"
    "/check - run all suites\n"
    "/check <suite> - run one suite, or every suite starting with the name (e.g. /check taxi)\n"
    "/suites - list suites\n"
    "/id - your chat id (for notifications)\n"
    "/help - this message"
)


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP)


async def suites_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("\n".join(f"{name}: {s['description']}" for name, s in checks.SUITES.items()))


async def id_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your chat id: {update.effective_chat.id}")


async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        names = report.select_suites(context.args, list(checks.SUITES))
    except ValueError as e:
        await update.message.reply_text(str(e))
        return
    await update.message.reply_text(f"Running {len(names)} suite(s): {', '.join(names)}. About a minute...")
    rows = await asyncio.to_thread(checks.run, names)
    generated_at = now_utc()
    await update.message.reply_text(report.format_summary(rows, checks.DQ["top_failures"], generated_at))
    label = "all" if len(names) == len(checks.SUITES) else "_".join(names)
    file_name = checks.DQ["report_file"].format(suite=label, ts=generated_at[:16].replace(" ", "_").replace(":", ""))
    document = io.BytesIO(report.html_report(rows, generated_at).encode())
    await update.message.reply_document(document, filename=file_name, caption="Full report (open in a browser)")


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    if isinstance(update, Update) and update.message:
        await update.message.reply_text(f"Check failed: {context.error}")


def main():
    app = Application.builder().token(env("TELEGRAM_BOT_TOKEN")).build()
    app.add_handler(CommandHandler(["start", "help"], help_command))
    app.add_handler(CommandHandler("suites", suites_command))
    app.add_handler(CommandHandler("id", id_command))
    app.add_handler(CommandHandler("check", check_command, block=False))
    app.add_error_handler(on_error)
    base_url = os.environ.get("WEBHOOK_BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL")
    if base_url:
        path = checks.DQ["webhook_path"]
        app.run_webhook(listen="0.0.0.0", port=int(os.environ.get("PORT", checks.DQ["webhook_port"])), url_path=path,
                        webhook_url=f"{base_url}/{path}", secret_token=env("TELEGRAM_WEBHOOK_SECRET"))
    else:
        app.run_polling()


if __name__ == "__main__":
    main()
