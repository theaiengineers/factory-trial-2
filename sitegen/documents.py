"""Builds the policy and article pages:

    policies/index.html          the register: title, owner, version, approved, review by; by title
    policies/<slug>/index.html   one policy, with its details at the top
    articles/index.html          the articles, newest first, with date and summary
    articles/<slug>/index.html   one article

Every page ends with the same `<!-- version: ... -->` line as the home page, and links back to it. The home page
itself is not changed here.
"""
import html
import pathlib

import doccheck

from . import markdown

ORG = "Example Co"
STYLE = ("body{font:1rem/1.6 system-ui,sans-serif;max-width:42rem;margin:0 auto;padding:1rem;color:#222}"
         "a{color:#0b5394}table{border-collapse:collapse;width:100%}"
         "th,td{text-align:left;padding:.3rem .5rem;border-bottom:1px solid #ddd;vertical-align:top}"
         "dl{display:grid;grid-template-columns:max-content 1fr;gap:.1rem 1rem}dt{font-weight:600}dd{margin:0}"
         "code{background:#f3f3f3;padding:0 .2rem}.meta{color:#555}nav{margin:1rem 0}")


def nice_date(value: str) -> str:
    day = doccheck.parse_date(value)
    return f"{day.day} {day:%B %Y}" if day else value


def shell(title: str, heading: str, body: str, version: str, home: str, back: tuple = None) -> str:
    links = [f'<a href="{home}">Home</a>']
    if back:
        links.append(f'<a href="{back[0]}">{html.escape(back[1])}</a>')
    nav = f"<nav>{' · '.join(links)}</nav>"
    return (f"<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>\n"
            f"<body>\n{nav}\n<h1>{html.escape(heading)}</h1>\n{body}\n"
            f"<!-- version: {html.escape(version)} -->\n</body></html>\n")


def resolver(root: pathlib.Path, source: pathlib.Path):
    """Turns a relative .md link in `source` into the address of that document's published page. Document pages
    sit two folders deep (policies/<slug>/), so the address starts ../../."""
    def resolve(href: str):
        target = doccheck.link_target(source, href, root)
        if target is None:
            return None
        kind, slug, fragment = target
        return f"../../{kind}/{slug}/" + (f"#{fragment}" if fragment else "")
    return resolve


def write(path: pathlib.Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_policies(root: pathlib.Path, out: pathlib.Path, version: str):
    docs = sorted(doccheck.documents(root, "policies"), key=lambda d: d.meta.get("title", "").lower())
    rows = []
    for doc in docs:
        m, slug = doc.meta, doc.path.stem
        rows.append(f'<tr><td><a href="{slug}/">{html.escape(m.get("title", slug))}</a></td>'
                    f'<td>{html.escape(m.get("owner", ""))}</td><td>{html.escape(m.get("version", ""))}</td>'
                    f'<td>{html.escape(nice_date(m.get("approved", "")))}</td>'
                    f'<td>{html.escape(nice_date(m.get("review_by", "")))}</td></tr>')
        details = (f'<dl class="meta"><dt>Owner</dt><dd>{html.escape(m.get("owner", ""))}</dd>'
                   f'<dt>Version</dt><dd>{html.escape(m.get("version", ""))}</dd>'
                   f'<dt>Approved</dt><dd>{html.escape(nice_date(m.get("approved", "")))}</dd>'
                   f'<dt>Review by</dt><dd>{html.escape(nice_date(m.get("review_by", "")))}</dd></dl>')
        body = details + "\n" + markdown.to_html(doc.body, resolver(root, doc.path))
        write(out / "policies" / slug / "index.html",
              shell(f"{m.get('title', slug)}: {ORG} policy", m.get("title", slug), body, version,
                    "../../", ("../", "All policies")))
    table = ("<p>The policies everyone at " + ORG + " works to, who owns each one, and when it is next reviewed.</p>\n"
             "<table>\n<thead><tr><th>Policy</th><th>Owner</th><th>Version</th><th>Approved</th><th>Review by</th>"
             "</tr></thead>\n<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>")
    write(out / "policies" / "index.html", shell(f"{ORG}: policies", "Policies", table, version, "../"))


def build_articles(root: pathlib.Path, out: pathlib.Path, version: str):
    docs = sorted(doccheck.documents(root, "articles"),
                  key=lambda d: (d.meta.get("date", ""), d.meta.get("title", "")), reverse=True)
    items = []
    for doc in docs:
        m, slug = doc.meta, doc.path.stem
        items.append(f'<li><a href="{slug}/">{html.escape(m.get("title", slug))}</a> '
                     f'<span class="meta">{html.escape(nice_date(m.get("date", "")))}</span><br>'
                     f'{html.escape(m.get("summary", ""))}</li>')
        details = (f'<p class="meta">By {html.escape(m.get("author", ""))}, '
                   f'{html.escape(nice_date(m.get("date", "")))}</p>\n'
                   f'<p><strong>{html.escape(m.get("summary", ""))}</strong></p>')
        body = details + "\n" + markdown.to_html(doc.body, resolver(root, doc.path))
        write(out / "articles" / slug / "index.html",
              shell(f"{m.get('title', slug)}: {ORG}", m.get("title", slug), body, version,
                    "../../", ("../", "All articles")))
    listing = "<p>News and notes from " + ORG + ", newest first.</p>\n<ul>\n" + "\n".join(items) + "\n</ul>"
    write(out / "articles" / "index.html", shell(f"{ORG}: articles", "Articles", listing, version, "../"))


def build(root: pathlib.Path, out: pathlib.Path, version: str = ""):
    build_policies(pathlib.Path(root), out, version)
    build_articles(pathlib.Path(root), out, version)
