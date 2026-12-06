"""Builds the policy and article pages:

    policies/index.html          the register: title, owner, version, approved, review by; by title
    policies/<slug>/index.html   one policy, with its details at the top
    articles/index.html          the articles, newest first, with date and summary
    articles/<slug>/index.html   one article

Every page ends with the same `<!-- version: ... -->` line as the home page, and links back to it. The home page
itself is not changed here.

It does not rely on the checker having run: every file name and every detail from a document is escaped where it
is written, and a document whose file name fails the checker's rule stops the build (`refuse_unchecked_names`),
because a page should never be published from a name nobody checked.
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


class BuildRefused(Exception):
    """The pages cannot be built safely; nothing should be published."""


def refuse_unchecked_names(root: pathlib.Path):
    """Raises BuildRefused, naming the file, when a policy or article has a file name the checker would refuse."""
    for kind in doccheck.KINDS:
        folder = pathlib.Path(root) / kind
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else ():
            if not doccheck.FILE_NAME.match(path.name):
                raise BuildRefused(
                    f"Not building: {kind}/{path.name!r} is not a name a document may have (lower-case words "
                    f"joined by hyphens, ending .md). Rename it, run `python3 -m doccheck`, then build again.")


def e(value) -> str:
    """Escaped for HTML text and for a quoted attribute."""
    return html.escape(str(value), quote=True)


def nice_date(value: str) -> str:
    day = doccheck.parse_date(value)
    return f"{day.day} {day:%B %Y}" if day else value


def shell(title: str, heading: str, body: str, version: str, home: str, back: tuple = None) -> str:
    links = [f'<a href="{e(home)}">Home</a>']
    if back:
        links.append(f'<a href="{e(back[0])}">{e(back[1])}</a>')
    nav = f"<nav>{' · '.join(links)}</nav>"
    return (f"<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{e(title)}</title><style>{STYLE}</style></head>\n"
            f"<body>\n{nav}\n<h1>{e(heading)}</h1>\n{body}\n"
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


def register_row(doc) -> str:
    m, slug = doc.meta, doc.path.stem
    return (f'<tr><td><a href="{e(slug)}/">{e(m.get("title", slug))}</a></td>'
            f'<td>{e(m.get("owner", ""))}</td><td>{e(m.get("version", ""))}</td>'
            f'<td>{e(nice_date(m.get("approved", "")))}</td><td>{e(nice_date(m.get("review_by", "")))}</td></tr>')


def policy_details(doc) -> str:
    m = doc.meta
    return (f'<dl class="meta"><dt>Owner</dt><dd>{e(m.get("owner", ""))}</dd>'
            f'<dt>Version</dt><dd>{e(m.get("version", ""))}</dd>'
            f'<dt>Approved</dt><dd>{e(nice_date(m.get("approved", "")))}</dd>'
            f'<dt>Review by</dt><dd>{e(nice_date(m.get("review_by", "")))}</dd></dl>')


def article_item(doc) -> str:
    m, slug = doc.meta, doc.path.stem
    return (f'<li><a href="{e(slug)}/">{e(m.get("title", slug))}</a> '
            f'<span class="meta">{e(nice_date(m.get("date", "")))}</span><br>{e(m.get("summary", ""))}</li>')


def article_details(doc) -> str:
    m = doc.meta
    return (f'<p class="meta">By {e(m.get("author", ""))}, {e(nice_date(m.get("date", "")))}</p>\n'
            f'<p><strong>{e(m.get("summary", ""))}</strong></p>')


def build_policies(root: pathlib.Path, out: pathlib.Path, version: str):
    docs = sorted(doccheck.documents(root, "policies"), key=lambda d: d.meta.get("title", "").lower())
    rows = []
    for doc in docs:
        m, slug = doc.meta, doc.path.stem
        rows.append(register_row(doc))
        body = policy_details(doc) + "\n" + markdown.to_html(doc.body, resolver(root, doc.path))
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
        items.append(article_item(doc))
        body = article_details(doc) + "\n" + markdown.to_html(doc.body, resolver(root, doc.path))
        write(out / "articles" / slug / "index.html",
              shell(f"{m.get('title', slug)}: {ORG}", m.get("title", slug), body, version,
                    "../../", ("../", "All articles")))
    listing = "<p>News and notes from " + ORG + ", newest first.</p>\n<ul>\n" + "\n".join(items) + "\n</ul>"
    write(out / "articles" / "index.html", shell(f"{ORG}: articles", "Articles", listing, version, "../"))


def build(root: pathlib.Path, out: pathlib.Path, version: str = ""):
    refuse_unchecked_names(root)
    build_policies(pathlib.Path(root), out, version)
    build_articles(pathlib.Path(root), out, version)
