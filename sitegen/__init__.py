"""Builds the opening-hours page, and the pages for the company's policies and articles."""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def hours_open(day: dict) -> float:
    """How many hours the shop is open on a day; 0 when it is closed."""
    if not day.get("open") or not day.get("close"):
        return 0.0
    (h1, m1), (h2, m2) = (map(int, day[k].split(":")) for k in ("open", "close"))
    return (h2 * 60 + m2 - h1 * 60 - m1) / 60


def row(day: dict) -> str:
    when = f"{day['open']} to {day['close']}" if hours_open(day) else "Closed"
    return f"<tr><th>{html.escape(day['day'])}</th><td>{html.escape(when)}</td></tr>"


def page(data: dict, version: str = "") -> str:
    rows = "\n".join(row(d) for d in data["days"])
    total = sum(hours_open(d) for d in data["days"])
    return (f"<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>{html.escape(data['shop'])}: opening hours</title></head>\n"
            f"<body>\n<h1>{html.escape(data['shop'])}</h1>\n<table>\n{rows}\n</table>\n<p>Open {total:g} hours a week.</p>\n"
            f"<!-- version: {html.escape(version)} -->\n</body></html>\n")


def build(out: pathlib.Path, version: str = "") -> pathlib.Path:
    from . import documents
    documents.refuse_unchecked_names(ROOT)   # before anything is written: a refused build publishes nothing
    data = json.loads((ROOT / "data" / "hours.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    target = out / "index.html"
    target.write_text(page(data, version), encoding="utf-8")
    documents.build(ROOT, out, version)
    return target
