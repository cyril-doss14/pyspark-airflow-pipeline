"""Refresh the README using measured run artifacts."""
import json
import re
from pathlib import Path


def update_section(text, marker, body):
    start, end = (f"<!-- {marker}:{edge} -->" for edge in ("START", "END"))
    if start not in text or end not in text:
        return text
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n{body.strip()}\n{end}{tail}"


def put_results(markdown, readme=Path("README.md")):
    if not readme.exists():
        return
    metrics = readme.parent / "results" / "metrics.json"
    s = readme.read_text(encoding="utf-8")
    detail = re.sub(r"^### (Results[^\n]*|Decision memo:[^\n]*)\n+", "", markdown.strip())
    detail = re.sub(r"^!\[[^\n]*\]\(results/[^\n]+\)\s*$", "", detail, flags=re.MULTILINE)
    if metrics.exists():
        m = json.loads(metrics.read_text(encoding="utf-8"))
        rows = [("Clean trips", f"{m['trips']:,}"), ("Days covered", str(m["days"])), ("Total fares and charges", f"${m['revenue']:,.2f}")]
        table = "| Metric | Value |\n|---|---:|\n" + "\n".join(f"| {key} | {value} |" for key, value in rows)
        s = update_section(s, "KEY", table)
    readme.write_text(update_section(s, "RESULTS", detail), encoding="utf-8")
