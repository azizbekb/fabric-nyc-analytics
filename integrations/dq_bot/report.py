"""Pure formatting of check results: Telegram summary text and a standalone HTML report."""
import html

import pandas as pd


def select_suites(args, available):
    """'/check' -> all suites; '/check taxi' -> every suite whose name starts with 'taxi'."""
    if not args:
        return list(available)
    chosen = [s for s in available if any(s == a or s.startswith(a) for a in args)]
    if not chosen:
        raise ValueError(f"Unknown suite: {' '.join(args)}. Available: {', '.join(available)}")
    return chosen


def short_value(value):
    if isinstance(value, float):
        return f"{value:.4g}"
    if isinstance(value, dict) and "values" in value:
        return ", ".join(short_value(v) for v in value["values"])
    return str(value)


def failure_detail(row):
    if row["error"]:
        return f"error: {row['error']}"
    if row["unexpected_count"] is not None:
        return f"{row['unexpected_count']:,} of {row['element_count']:,} rows break the rule, e.g. {short_value(row['examples'])}"
    return f"observed {short_value(row['observed'])}"


def suite_lines(rows):
    lines = []
    for suite, group in pd.DataFrame(rows).groupby("suite", sort=False):
        passed = int(group["success"].sum())
        mark = "✅" if passed == len(group) else "❌"
        lines.append(f"{mark} {suite}: {passed}/{len(group)} passed")
    return lines


def format_summary(rows, top, generated_at):
    failed = [r for r in rows if not r["success"]]
    lines = [f"Data quality report, {generated_at}", ""] + suite_lines(rows)
    if failed:
        lines += ["", f"Top failures ({min(top, len(failed))} of {len(failed)}):"]
        lines += [f"• {r['suite']} / {r['column']} / {r['expectation']}: {failure_detail(r)}" for r in failed[:top]]
    else:
        lines += ["", "All expectations passed."]
    return "\n".join(lines)


def html_report(rows, generated_at):
    table = pd.DataFrame(rows).assign(
        result=lambda d: d["success"].map({True: "passed", False: "FAILED"}),
        detail=[failure_detail(r) for r in rows],
    )[["suite", "column", "expectation", "result", "detail"]]
    styled = table.style.format(escape="html").apply(lambda col: ["color: #b00020; font-weight: bold" if v == "FAILED" else "" for v in col],
                               subset=["result"]).hide(axis="index")
    summary = "".join(f"<li>{html.escape(line)}</li>" for line in suite_lines(rows))
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>Data quality report</title>"
            "<style>body{font-family:sans-serif;margin:2em}table{border-collapse:collapse}"
            "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}</style></head><body>"
            f"<h1>Data quality report</h1><p>Generated {html.escape(generated_at)} by Great Expectations</p>"
            f"<ul>{summary}</ul>{styled.to_html()}</body></html>")
