"""Checks the form of the company's policies (policies/*.md) and articles (articles/*.md).

It checks form only: that each document has the details, sections, links and spelling the rules below ask for.
Whether what a document says is true, sensible or approved is for the reviewer (docs/REVIEW_STANDARD.md).

Every problem is one line: the file, where useful the line, what is wrong and how to put it right.
"""
import datetime
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

KINDS = ("policies", "articles")
POLICY_FIELDS = ("title", "owner", "version", "approved", "review_by")
ARTICLE_FIELDS = ("title", "author", "date", "summary")
POLICY_SECTIONS = ("Purpose", "Scope", "Policy", "Responsibilities", "Exceptions")
TITLE_MAX = 70
SUMMARY_MAX = 160
STYLE_FILE = pathlib.Path("style") / "house.txt"

FILE_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")
CODE_SPAN = re.compile(r"`[^`]*`")
BARE_URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+", re.IGNORECASE)
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
LEFTOVER = re.compile(r"\b(TODO|TBC)\b|\blorem\s+ipsum\b", re.IGNORECASE)
VERSION = re.compile(r"^\d+\.\d+$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Document:
    """A Markdown file split into its front matter and its body."""

    def __init__(self, path: pathlib.Path, meta: dict, body: list, body_start: int, problems: list):
        self.path = path
        self.meta = meta              # field -> value, as written
        self.body = body              # the lines after the front matter
        self.body_start = body_start  # the line number (from 1) of body[0]
        self.problems = problems      # what was wrong with the front matter itself

    def headings(self):
        """(line number, level, text) for each heading in the body."""
        for i, line in enumerate(self.body):
            m = HEADING.match(line)
            if m:
                yield self.body_start + i, len(m.group(1)), m.group(2)


def read(path: pathlib.Path) -> Document:
    """Reads a document. Problems with its front matter are kept on the Document, not raised."""
    lines = path.read_text(encoding="utf-8").splitlines()
    meta, problems = {}, []
    if not lines or lines[0].strip() != "---":
        return Document(path, meta, lines, 1, [
            "it does not start with its details between two '---' lines; put them at the very top"])
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return Document(path, meta, lines[1:], 2, [
            "its details at the top are not closed; add a line '---' after the last of them"])
    for n in range(1, end):
        line = lines[n]
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        key = key.strip()
        if not sep or not re.fullmatch(r"[a-z_]+", key):
            problems.append(f"line {n + 1} of its details is not 'name: value'; write it that way")
            continue
        if key in meta:
            problems.append(f"line {n + 1}: '{key}' is given twice; keep one")
        meta[key] = value.strip()
    return Document(path, meta, lines[end + 1:], end + 2, problems)


def parse_date(value: str):
    """The date for a YYYY-MM-DD value, or None when it is not a real date in that form."""
    if not DATE.match(value or ""):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def twelve_months_after(day: datetime.date) -> datetime.date:
    try:
        return day.replace(year=day.year + 1)
    except ValueError:  # 29 February
        return day.replace(year=day.year + 1, day=28)


def link_target(source: pathlib.Path, href: str, root: pathlib.Path):
    """Where a relative link in `source` points: (kind, slug, fragment), or None when it is not a link to an
    existing policy or article. Used by the checker and by the site generator, so both agree."""
    address, _, fragment = href.partition("#")
    if not address.endswith(".md") or SCHEME.match(address) or address.startswith("/"):
        return None
    target = (source.parent / address).resolve()
    if not target.is_file() or target.parent.name not in KINDS or target.parent.parent != root.resolve():
        return None
    return target.parent.name, target.stem, fragment


def visible_text(line: str) -> str:
    """The words a reader sees on a line: without code spans, with links reduced to their text, and without
    bare web addresses."""
    line = CODE_SPAN.sub(" ", line)
    line = LINK.sub(lambda m: m.group(1), line)
    return BARE_URL.sub(" ", line)


# ---------------------------------------------------------------------------------------------------------------
# The rules. Each returns a list of problems (strings without the file name; check_* adds it).

def check_file_name(path: pathlib.Path) -> list:
    if FILE_NAME.match(path.name):
        return []
    return [f"the file name '{path.name}' should be lower-case words joined by hyphens, ending .md "
            f"(for example 'working-from-home.md')"]


def check_fields(doc: Document, fields: tuple) -> list:
    problems = list(doc.problems)
    for field in fields:
        if field not in doc.meta:
            problems.append(f"'{field}' is missing from the details at the top; add a line '{field}: ...'")
        elif not doc.meta[field]:
            problems.append(f"'{field}' is empty; fill it in")
    for field in doc.meta:
        if field not in fields:
            problems.append(f"'{field}' is not one of the details this kind of document has "
                            f"({', '.join(fields)}); remove it or correct its name")
    return problems


def check_leftovers(path: pathlib.Path) -> list:
    problems = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        for m in LEFTOVER.finditer(line):
            problems.append(f"line {n}: '{m.group(0)}' is a placeholder left in; finish or remove that part")
    return problems


def check_links(doc: Document, root: pathlib.Path) -> list:
    problems = []
    for i, line in enumerate(doc.body):
        n = doc.body_start + i
        text = CODE_SPAN.sub(" ", line)
        for m in LINK.finditer(text):
            href = m.group(2)
            if href.startswith("https://"):
                if len(href) <= len("https://"):
                    problems.append(f"line {n}: the link '{m.group(1)}' has no address after https://")
                continue
            if href.lower().startswith("http://"):
                problems.append(f"line {n}: the link '{href}' uses http://; use the https:// address")
            elif not href:
                problems.append(f"line {n}: the link '{m.group(1)}' has no address; add one")
            elif SCHEME.match(href) or href.startswith(("/", "#")) or not href.partition("#")[0].endswith(".md"):
                problems.append(f"line {n}: the link '{href}' is neither an https:// address nor a relative link "
                                f"to another policy or article (a .md file); change it to one of those")
            elif link_target(doc.path, href, root) is None:
                problems.append(f"line {n}: the link '{href}' points at a policy or article that does not exist; "
                                f"correct the file name or remove the link")
        for m in BARE_URL.finditer(LINK.sub(" ", text)):
            if m.group(0).lower().startswith("http://"):
                problems.append(f"line {n}: '{m.group(0)}' uses http://; use the https:// address")
    return problems


def check_headings(doc: Document) -> list:
    """No '#' heading in the body (the title comes from the details at the top and is the page's only main
    heading), and no heading that skips a level (## then ####)."""
    problems, previous = [], 1
    for n, level, text in doc.headings():
        if level == 1:
            problems.append(f"line {n}: '# {text}' is a main heading; the title comes from 'title:' at the top, "
                            f"so remove this line or make it a '##' heading")
            continue
        if level > previous + 1:
            problems.append(f"line {n}: the heading '{text}' jumps from level {previous} to level {level}; "
                            f"use {'#' * (previous + 1)} instead")
        previous = level
    return problems


def section_text(doc: Document) -> dict:
    """For each '##' section: its heading line number and whether it holds any text other than headings."""
    sections, current = [], None
    for i, line in enumerate(doc.body):
        m = HEADING.match(line)
        if m and len(m.group(1)) == 2:
            current = {"name": m.group(2), "line": doc.body_start + i, "lines": []}
            sections.append(current)
        elif current is not None and line.strip() and not m:
            current["lines"].append(line)
    return sections


def check_policy_sections(doc: Document) -> list:
    sections = section_text(doc)
    names = [s["name"] for s in sections]
    wanted = list(POLICY_SECTIONS)
    order = ", ".join(f"'## {s}'" for s in wanted)
    problems = []
    for s in sections:
        if s["name"] not in wanted:
            problems.append(f"line {s['line']}: '## {s['name']}' is not one of a policy's sections ({order}); "
                            f"rename it, or make it a '###' heading inside one of them")
    for name in wanted:
        if name not in names:
            problems.append(f"the section '## {name}' is missing; a policy has the sections {order}, in that order")
        elif names.count(name) > 1:
            problems.append(f"the section '## {name}' appears more than once; keep one")
    present = [n for n in names if n in wanted]
    if present != [n for n in wanted if n in present]:
        problems.append(f"the sections are out of order ({', '.join(present)}); put them in the order {order}")
    for s in sections:
        if s["name"] in wanted and not s["lines"]:
            problems.append(f"line {s['line']}: the section '## {s['name']}' is empty; write what belongs in it")
    return problems


def check_policy_details(doc: Document) -> list:
    problems = []
    meta = doc.meta
    version = meta.get("version")
    if version and not VERSION.match(version):
        problems.append(f"the version '{version}' should be two numbers with a dot between, like 1.0 or 2.3")
    dates = {}
    for field in ("approved", "review_by"):
        value = meta.get(field)
        if value:
            dates[field] = parse_date(value)
            if dates[field] is None:
                problems.append(f"'{field}: {value}' is not a real date written YYYY-MM-DD (for example 2026-03-31)")
    approved, review_by = dates.get("approved"), dates.get("review_by")
    if approved and review_by:
        if review_by <= approved:
            problems.append(f"the review date {review_by} is not after the approval date {approved}; "
                            f"set review_by to a later date")
        elif review_by > twelve_months_after(approved):
            problems.append(f"the review date {review_by} is more than 12 months after approval ({approved}); "
                            f"set it no later than {twelve_months_after(approved)}")
    return problems


def check_article_details(doc: Document) -> list:
    problems = []
    title, summary, date = doc.meta.get("title"), doc.meta.get("summary"), doc.meta.get("date")
    if title and len(title) > TITLE_MAX:
        problems.append(f"the title is {len(title)} characters long; shorten it to {TITLE_MAX} or fewer")
    if summary and len(summary) > SUMMARY_MAX:
        problems.append(f"the summary is {len(summary)} characters long; shorten it to {SUMMARY_MAX} or fewer")
    if date and parse_date(date) is None:
        problems.append(f"'date: {date}' is not a real date written YYYY-MM-DD (for example 2026-03-31)")
    return problems


def check_sources(doc: Document) -> list:
    sections = section_text(doc)
    if not sections or sections[-1]["name"] != "Sources":
        return ["it does not end with a '## Sources' section; add one at the end listing the https:// pages "
                "that support what the article says"]
    links = [m.group(2) for line in sections[-1]["lines"] for m in LINK.finditer(CODE_SPAN.sub(" ", line))]
    if not any(href.startswith("https://") for href in links):
        return [f"line {sections[-1]['line']}: the '## Sources' section has no https:// link; "
                f"list at least one page that supports what the article says"]
    return []


def check_spacing(doc: Document) -> list:
    problems = []
    for i, line in enumerate(doc.body):
        if re.search(r"\S {2,}\S", CODE_SPAN.sub("``", line.strip())):
            problems.append(f"line {doc.body_start + i}: two or more spaces in a row inside a sentence; use one")
    return problems


# ---------------------------------------------------------------------------------------------------------------
# House style, read from style/house.txt so that editors can change it without touching this code.

class Style:
    def __init__(self, avoid=(), misspellings=None):
        self.avoid = list(avoid)                 # phrases not to use
        self.misspellings = dict(misspellings or {})  # wrong -> right


def load_style(path: pathlib.Path):
    """Reads the house style file: (Style, problems). One rule per line:

        avoid: click here        a phrase not to use
        recieve -> receive       a misspelling and its correction
        # ...                    a comment; blank lines are ignored
    """
    style, problems = Style(), []
    if not path.is_file():
        return style, [f"{path.name}: the house style file is missing; it should be at {STYLE_FILE}"]
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("avoid:") and line[6:].strip():
            style.avoid.append(line[6:].strip())
        elif "->" in line and all(part.strip() for part in line.split("->", 1)):
            wrong, right = (part.strip() for part in line.split("->", 1))
            style.misspellings[wrong] = right
        else:
            problems.append(f"{STYLE_FILE} line {n}: '{line}' is not a rule; write 'avoid: <phrase>' "
                            f"or '<misspelling> -> <correction>'")
    return style, problems


def phrase_pattern(phrase: str):
    words = [re.escape(w) for w in phrase.split()]
    return re.compile(r"(?<![\w'])" + r"\s+".join(words) + r"(?![\w'])", re.IGNORECASE)


def check_style(doc: Document, style: Style) -> list:
    problems = []
    lines = [(f"'{field}'", doc.meta.get(field, "")) for field in ("title", "summary")]
    lines += [(f"line {doc.body_start + i}", visible_text(line)) for i, line in enumerate(doc.body)]
    avoid = [(p, phrase_pattern(p)) for p in style.avoid]
    wrong = [(w, r, phrase_pattern(w)) for w, r in style.misspellings.items()]
    for where, text in lines:
        for phrase, pattern in avoid:
            if pattern.search(text):
                problems.append(f"{where}: house style says not to use '{phrase}'; reword it")
        for misspelt, right, pattern in wrong:
            m = pattern.search(text)
            if m:
                problems.append(f"{where}: '{m.group(0)}' is misspelt; write '{right}'")
    return problems


# ---------------------------------------------------------------------------------------------------------------

def _named(root: pathlib.Path, path: pathlib.Path, problems: list) -> list:
    try:
        name = path.relative_to(root).as_posix()
    except ValueError:
        name = path.name
    return [f"{name}: {p}" for p in problems]


def check_policy(path: pathlib.Path, root: pathlib.Path = ROOT) -> list:
    doc = read(path)
    problems = (check_file_name(path) + check_fields(doc, POLICY_FIELDS) + check_policy_details(doc)
                + check_policy_sections(doc) + check_headings(doc) + check_links(doc, root) + check_leftovers(path))
    return _named(root, path, problems)


def check_article(path: pathlib.Path, root: pathlib.Path = ROOT, style: Style = None) -> list:
    if style is None:
        style, _ = load_style(root / STYLE_FILE)
    doc = read(path)
    problems = (check_file_name(path) + check_fields(doc, ARTICLE_FIELDS) + check_article_details(doc)
                + check_sources(doc) + check_style(doc, style) + check_spacing(doc) + check_headings(doc)
                + check_links(doc, root) + check_leftovers(path))
    return _named(root, path, problems)


def check_all(root: pathlib.Path = ROOT) -> list:
    """Every problem in every policy and article under `root`, and in the house style file."""
    root = pathlib.Path(root)
    style, problems = load_style(root / STYLE_FILE)
    for kind in KINDS:
        folder = root / kind
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.is_dir() or path.suffix != ".md":
                problems.append(f"{kind}/{path.name}: only .md files belong in {kind}/; move or remove it")
            elif kind == "policies":
                problems += check_policy(path, root)
            else:
                problems += check_article(path, root, style)
    return problems


def documents(root: pathlib.Path, kind: str) -> list:
    """The documents of one kind, read, in file-name order."""
    folder = pathlib.Path(root) / kind
    return [read(p) for p in sorted(folder.glob("*.md"))] if folder.is_dir() else []
