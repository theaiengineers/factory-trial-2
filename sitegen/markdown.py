"""A small Markdown-to-HTML converter, enough for the policies and articles.

It understands: headings (# to ######), paragraphs, unordered lists (-, * or +), ordered lists (1. or 1)),
links [text](address), **bold**, *italic* or _italic_, and `inline code`. Everything else is shown as written:
any HTML in a document is escaped, never passed through.

Links: an https:// address is kept; a relative link to another document is turned into a link to its published
page by `resolve`. A link that is neither is shown as its text, without a link.
"""
import html
import re

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
BULLET = re.compile(r"^\s*[-*+]\s+(.*)$")
NUMBERED = re.compile(r"^\s*\d+[.)]\s+(.*)$")
CODE = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
ITALIC = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])|(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)")


def _emphasis(text: str) -> str:
    text = html.escape(text, quote=False)
    text = BOLD.sub(r"<strong>\1</strong>", text)
    return ITALIC.sub(lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)


def _links(text: str, resolve) -> str:
    out, last = [], 0
    for m in LINK.finditer(text):
        out.append(_emphasis(text[last:m.start()]))
        label, href = m.group(1), m.group(2)
        target = href if href.startswith("https://") else (resolve(href) if resolve else None)
        if target:
            out.append(f'<a href="{html.escape(target, quote=True)}">{_emphasis(label)}</a>')
        else:
            out.append(_emphasis(label))
        last = m.end()
    out.append(_emphasis(text[last:]))
    return "".join(out)


def inline(text: str, resolve=None) -> str:
    """One line or paragraph of text, as HTML."""
    out, last = [], 0
    for m in CODE.finditer(text):
        out.append(_links(text[last:m.start()], resolve))
        out.append(f"<code>{html.escape(m.group(1), quote=False)}</code>")
        last = m.end()
    out.append(_links(text[last:], resolve))
    return "".join(out)


def to_html(lines, resolve=None) -> str:
    """Markdown lines (a list, or one string) as HTML. `resolve(href)` returns the address of the published page
    for a relative link, or None to show the link's text only."""
    if isinstance(lines, str):
        lines = lines.splitlines()
    blocks, para, items, kind = [], [], [], None

    def flush():
        nonlocal para, items, kind
        if para:
            blocks.append(f"<p>{inline(' '.join(para), resolve)}</p>")
        if items:
            body = "\n".join(f"<li>{inline(' '.join(item), resolve)}</li>" for item in items)
            blocks.append(f"<{kind}>\n{body}\n</{kind}>")
        para, items, kind = [], [], None

    for line in lines:
        if not line.strip():
            flush()
            continue
        heading, bullet, numbered = HEADING.match(line), BULLET.match(line), NUMBERED.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            blocks.append(f"<h{level}>{inline(heading.group(2), resolve)}</h{level}>")
        elif bullet or numbered:
            wanted = "ul" if bullet else "ol"
            if para or (items and kind != wanted):
                flush()
            kind = wanted
            items.append([(bullet or numbered).group(1).strip()])
        elif items and line[:1].isspace():
            items[-1].append(line.strip())       # an indented line continues the list item above it
        else:
            if items:
                flush()
            para.append(line.strip())
    flush()
    return "\n".join(blocks)
