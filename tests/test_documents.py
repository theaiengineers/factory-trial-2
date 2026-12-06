import pathlib
import re
import tempfile
import textwrap
import unittest

import doccheck
import sitegen
from sitegen import markdown

GOOD_POLICY = """\
---
title: Tidy desks
owner: Head of Operations
version: 1.0
approved: 2026-01-10
review_by: 2027-01-10
---

## Purpose

Keep papers out of sight.

## Scope

Everyone.

## Policy

Clear your desk at the end of the day.

## Responsibilities

Managers check.

## Exceptions

None without the owner's agreement.
"""

GOOD_ARTICLE = """\
---
title: A short note
author: The Example Co team
date: 2026-11-01
summary: A short note about nothing much.
---

Some text with a [link to a page](https://example.org/page) and `click here` in code.

## Sources

- [A source](https://example.org/source)
"""

STYLE = "avoid: click here\navoid: going forward\nrecieve -> receive\nseperate -> separate\n"


class Folder:
    """A throwaway repository layout: policies/, articles/ and style/house.txt."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        for kind in doccheck.KINDS:
            (self.root / kind).mkdir()
        (self.root / "style").mkdir()
        (self.root / "style" / "house.txt").write_text(STYLE, encoding="utf-8")
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def write(self, relative: str, text: str) -> pathlib.Path:
        path = self.root / relative
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def problems(self):
        return doccheck.check_all(self.root)


class TheRealDocuments(unittest.TestCase):
    def test_every_policy_and_article_passes_the_checks(self):
        problems = doccheck.check_all(doccheck.ROOT)
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_there_are_documents_to_check(self):
        self.assertTrue(doccheck.documents(doccheck.ROOT, "policies"))
        self.assertTrue(doccheck.documents(doccheck.ROOT, "articles"))


class Policies(unittest.TestCase):
    def check(self, text, name="tidy-desks.md", extra=None):
        with Folder() as f:
            f.write(f"policies/{name}", text)
            for relative, body in (extra or {}).items():
                f.write(relative, body)
            return "\n".join(f.problems())

    def test_a_good_policy_passes(self):
        self.assertEqual(self.check(GOOD_POLICY), "")

    def test_missing_owner(self):
        out = self.check(GOOD_POLICY.replace("owner: Head of Operations\n", ""))
        self.assertIn("policies/tidy-desks.md: 'owner' is missing", out)

    def test_empty_field(self):
        self.assertIn("'owner' is empty", self.check(GOOD_POLICY.replace("Head of Operations", "")))

    def test_no_front_matter(self):
        self.assertIn("does not start with its details", self.check(GOOD_POLICY.split("---\n", 2)[2]))

    def test_review_date_before_approval(self):
        out = self.check(GOOD_POLICY.replace("review_by: 2027-01-10", "review_by: 2025-12-01"))
        self.assertIn("is not after the approval date", out)

    def test_review_more_than_twelve_months_out(self):
        out = self.check(GOOD_POLICY.replace("review_by: 2027-01-10", "review_by: 2027-01-11"))
        self.assertIn("more than 12 months after approval", out)

    def test_review_exactly_twelve_months_out_is_fine(self):
        self.assertEqual(self.check(GOOD_POLICY), "")

    def test_not_a_real_date(self):
        self.assertIn("not a real date", self.check(GOOD_POLICY.replace("2026-01-10", "2026-02-30")))

    def test_bad_version(self):
        self.assertIn("two numbers with a dot", self.check(GOOD_POLICY.replace("version: 1.0", "version: v1")))

    def test_missing_section(self):
        out = self.check(GOOD_POLICY.replace("## Scope\n\nEveryone.\n\n", ""))
        self.assertIn("the section '## Scope' is missing", out)

    def test_sections_out_of_order(self):
        text = GOOD_POLICY.replace("## Purpose\n\nKeep papers out of sight.\n\n## Scope\n\nEveryone.",
                                   "## Scope\n\nEveryone.\n\n## Purpose\n\nKeep papers out of sight.")
        self.assertIn("the sections are out of order", self.check(text))

    def test_empty_section(self):
        out = self.check(GOOD_POLICY.replace("Managers check.\n", ""))
        self.assertIn("the section '## Responsibilities' is empty", out)

    def test_unknown_section(self):
        self.assertIn("is not one of a policy's sections", self.check(GOOD_POLICY + "\n## Notes\n\nMore.\n"))

    def test_bad_file_name(self):
        self.assertIn("lower-case words joined by hyphens", self.check(GOOD_POLICY, name="Tidy_Desks.md"))

    def test_broken_relative_link(self):
        out = self.check(GOOD_POLICY.replace("Managers check.", "See [the other](no-such-policy.md)."))
        self.assertIn("points at a policy or article that does not exist", out)

    def test_working_relative_link(self):
        text = GOOD_POLICY.replace("Managers check.", "See [the note](../articles/a-short-note.md#top).")
        self.assertEqual(self.check(text, extra={"articles/a-short-note.md": GOOD_ARTICLE}), "")

    def test_http_link(self):
        out = self.check(GOOD_POLICY.replace("Managers check.", "See [this](http://example.org/)."))
        self.assertIn("uses http://", out)

    def test_other_kinds_of_link(self):
        for href in ("mailto:someone@example.org", "notes.txt", "/policies/x.md", "#purpose"):
            with self.subTest(href=href):
                out = self.check(GOOD_POLICY.replace("Managers check.", f"See [this]({href})."))
                self.assertIn("neither an https:// address nor a relative link", out)

    def test_leftovers(self):
        for word in ("TODO", "tbc", "Lorem ipsum"):
            with self.subTest(word=word):
                self.assertIn("placeholder left in", self.check(GOOD_POLICY.replace("Everyone.", f"{word} more")))

    def test_a_main_heading_in_the_body(self):
        self.assertIn("is a main heading", self.check(GOOD_POLICY.replace("## Purpose", "# Tidy desks\n\n## Purpose")))

    def test_problems_name_the_file(self):
        out = self.check(GOOD_POLICY.replace("version: 1.0", "version: one"))
        self.assertTrue(out.startswith("policies/tidy-desks.md: "), out)


class Articles(unittest.TestCase):
    def check(self, text, name="a-short-note.md"):
        with Folder() as f:
            f.write(f"articles/{name}", text)
            return "\n".join(f.problems())

    def test_a_good_article_passes(self):
        self.assertEqual(self.check(GOOD_ARTICLE), "")

    def test_no_sources(self):
        text = GOOD_ARTICLE.split("## Sources")[0]
        self.assertIn("does not end with a '## Sources' section", self.check(text))

    def test_sources_not_last(self):
        self.assertIn("does not end with a '## Sources' section", self.check(GOOD_ARTICLE + "\n## Later\n\nMore.\n"))

    def test_sources_without_a_link(self):
        text = GOOD_ARTICLE.replace("- [A source](https://example.org/source)", "- A book I read once.")
        self.assertIn("has no https:// link", self.check(text))

    def test_banned_phrase(self):
        out = self.check(GOOD_ARTICLE.replace("Some text", "Going  forward, some text"))
        self.assertIn("not to use 'going forward'", out)

    def test_banned_phrase_in_the_title(self):
        self.assertIn("'title': house style", self.check(GOOD_ARTICLE.replace("A short note", "Click here")))

    def test_misspelling(self):
        out = self.check(GOOD_ARTICLE.replace("Some text", "We Recieve some text"))
        self.assertIn("'Recieve' is misspelt; write 'receive'", out)

    def test_whole_words_only(self):
        self.assertEqual(self.check(GOOD_ARTICLE.replace("Some text", "Some recieved text")), "")

    def test_code_and_link_addresses_are_ignored(self):
        text = GOOD_ARTICLE.replace("Some text", "Some `recieve` and [text](https://example.org/seperate)")
        self.assertEqual(self.check(text), "")

    def test_doubled_spaces(self):
        self.assertIn("two or more spaces in a row", self.check(GOOD_ARTICLE.replace("Some text", "Some  text")))

    def test_heading_that_skips_a_level(self):
        self.assertIn("jumps from level 2 to level 4", self.check(GOOD_ARTICLE.replace(
            "Some text", "## Part\n\n#### Detail\n\nSome text")))

    def test_first_heading_cannot_be_level_three(self):
        self.assertIn("jumps from level 1 to level 3", self.check(GOOD_ARTICLE.replace("Some text", "### Part\n\nSome")))

    def test_title_too_long(self):
        self.assertIn("shorten it to 70", self.check(GOOD_ARTICLE.replace("A short note", "x" * 71)))

    def test_summary_too_long(self):
        self.assertIn("shorten it to 160", self.check(GOOD_ARTICLE.replace("A short note about nothing much.", "y" * 161)))

    def test_missing_author(self):
        self.assertIn("'author' is missing", self.check(GOOD_ARTICLE.replace("author: The Example Co team\n", "")))

    def test_unknown_field(self):
        self.assertIn("'owner' is not one of the details", self.check(GOOD_ARTICLE.replace("---\n\n", "owner: x\n---\n\n", 1)))

    def test_broken_relative_link(self):
        self.assertIn("does not exist", self.check(GOOD_ARTICLE.replace("https://example.org/page", "nothing.md")))

    def test_http_link(self):
        self.assertIn("uses http://", self.check(GOOD_ARTICLE.replace("https://example.org/page", "http://example.org/")))

    def test_bad_file_name(self):
        self.assertIn("lower-case words joined by hyphens", self.check(GOOD_ARTICLE, name="A Note.md"))

    def test_leftover(self):
        self.assertIn("placeholder left in", self.check(GOOD_ARTICLE.replace("Some text", "TODO text")))


class HouseStyleFile(unittest.TestCase):
    def test_the_real_file_has_rules(self):
        style, problems = doccheck.load_style(doccheck.ROOT / doccheck.STYLE_FILE)
        self.assertEqual(problems, [])
        self.assertIn("click here", style.avoid)
        self.assertEqual(style.misspellings["recieve"], "receive")
        self.assertGreaterEqual(len(style.misspellings), 30)

    def test_a_line_that_is_not_a_rule(self):
        with Folder() as f:
            f.write("style/house.txt", "# a note\n\nnot a rule\n")
            self.assertIn("line 3: 'not a rule' is not a rule", "\n".join(f.problems()))

    def test_a_stray_file(self):
        with Folder() as f:
            f.write("policies/notes.txt", "x")
            self.assertIn("only .md files belong", "\n".join(f.problems()))


class Markdown(unittest.TestCase):
    def test_blocks(self):
        out = markdown.to_html("## Head\n\nOne\ntwo.\n\n- a\n- b\n\n1. x\n2. y\n")
        self.assertEqual(out, "<h2>Head</h2>\n<p>One two.</p>\n<ul>\n<li>a</li>\n<li>b</li>\n</ul>\n"
                              "<ol>\n<li>x</li>\n<li>y</li>\n</ol>")

    def test_inline(self):
        self.assertEqual(markdown.inline("**b** *i* _j_ `c` [t](https://e.org/?a=1&b=2)"),
                         '<strong>b</strong> <em>i</em> <em>j</em> <code>c</code> '
                         '<a href="https://e.org/?a=1&amp;b=2">t</a>')

    def test_html_is_escaped(self):
        out = markdown.to_html('<script>alert(1)</script>\n\n- <b>x</b> & "y"\n\n`<i>`')
        self.assertNotIn("<script>", out)
        self.assertNotIn("<b>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("<code>&lt;i&gt;</code>", out)

    def test_a_link_that_is_not_allowed_is_shown_as_text(self):
        self.assertEqual(markdown.inline("[x](javascript:alert(1))"), "x)")
        self.assertEqual(markdown.inline("[x](http://e.org/)"), "x")

    def test_relative_links_use_the_resolver(self):
        self.assertEqual(markdown.inline("[p](other.md)", lambda h: "../../policies/other/"),
                         '<a href="../../policies/other/">p</a>')

    def test_underscores_inside_words_stay(self):
        self.assertEqual(markdown.inline("review_by and snake_case"), "review_by and snake_case")

    def test_list_item_continuation(self):
        self.assertEqual(markdown.to_html("- one\n  more\n- two"), "<ul>\n<li>one more</li>\n<li>two</li>\n</ul>")


class Site(unittest.TestCase):
    VERSION = "0123456789abcdef0123456789abcdef01234567"

    def build(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = pathlib.Path(tmp.name)
        sitegen.build(out, self.VERSION)
        return out

    def test_the_home_page_is_unchanged(self):
        out = self.build()
        data = __import__("json").loads((sitegen.ROOT / "data" / "hours.json").read_text(encoding="utf-8"))
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), sitegen.page(data, self.VERSION))

    def test_every_new_page_is_complete(self):
        out = self.build()
        pages = [p for p in out.rglob("index.html") if p.parent != out]
        expected = 2 + len(doccheck.documents(doccheck.ROOT, "policies")) + len(doccheck.documents(doccheck.ROOT, "articles"))
        self.assertEqual(len(pages), expected)
        for page in pages:
            text = page.read_text(encoding="utf-8")
            with self.subTest(page=str(page.relative_to(out))):
                self.assertIn('<html lang="en">', text)
                self.assertIn('<meta name="viewport"', text)
                self.assertRegex(text, r"<title>[^<]+</title>")
                self.assertEqual(text.count("<h1>"), 1)
                home = "../" if page.parent.parent == out else "../../"
                self.assertIn(f'<a href="{home}">Home</a>', text)
                self.assertTrue(text.endswith(f"<!-- version: {self.VERSION} -->\n</body></html>\n"))

    def test_the_policy_register(self):
        text = (self.build() / "policies" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Policies</h1>", text)
        titles = re.findall(r'<td><a href="[^"]+/">([^<]+)</a></td>', text)
        self.assertEqual(titles, sorted(titles, key=str.lower))
        self.assertEqual(len(titles), len(doccheck.documents(doccheck.ROOT, "policies")))

    def test_articles_newest_first(self):
        text = (self.build() / "articles" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Articles</h1>", text)
        dates = [d.meta["date"] for d in doccheck.documents(doccheck.ROOT, "articles")]
        shown = [sitegen.documents.nice_date(d) for d in sorted(dates, reverse=True)]
        positions = [text.index(s) for s in shown]
        self.assertEqual(positions, sorted(positions))

    def test_links_between_documents_point_at_pages(self):
        out = self.build()
        for page in out.rglob("index.html"):
            for href in re.findall(r'href="(?!https://)([^"#]*)', page.read_text(encoding="utf-8")):
                with self.subTest(page=str(page.relative_to(out)), href=href):
                    self.assertTrue((page.parent / href / "index.html").resolve().is_file())
                    self.assertNotIn(".md", href)


class TheGeneratorDoesNotTrustTheChecker(unittest.TestCase):
    """The site generator must be safe on its own, whether or not `doccheck` has been run."""

    def built(self, files):
        with Folder() as f:
            for relative, text in files.items():
                f.write(relative, text)
            with tempfile.TemporaryDirectory() as tmp:
                out = pathlib.Path(tmp)
                error = None
                try:
                    sitegen.documents.build(f.root, out, "v")
                except sitegen.documents.BuildRefused as refused:
                    error = str(refused)
                pages = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*")
                         if p.is_file()}
        return error, pages

    def test_a_bad_file_name_stops_the_build_and_names_the_file(self):
        for name in ('say-"hi".md', "a<b>.md", "x'y.md"):
            for kind, text in (("policies", GOOD_POLICY), ("articles", GOOD_ARTICLE)):
                with self.subTest(kind=kind, name=name):
                    error, pages = self.built({f"{kind}/{name}": text})
                    self.assertIsNotNone(error)
                    self.assertIn(f"{kind}/{name!r}", error)
                    self.assertEqual(pages, {})          # nothing at all was written
                    stem = name[:-3]
                    self.assertFalse(any(stem in text for text in pages.values()))

    def test_the_whole_build_refuses_before_writing_the_home_page(self):
        with Folder() as f:
            f.write('policies/say-"hi".md', GOOD_POLICY)
            original = sitegen.ROOT
            sitegen.ROOT = f.root
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    with self.assertRaises(sitegen.documents.BuildRefused):
                        sitegen.build(pathlib.Path(tmp), "v")
                    self.assertEqual(list(pathlib.Path(tmp).iterdir()), [])
            finally:
                sitegen.ROOT = original

    def test_names_are_escaped_where_they_are_written(self):
        doc = doccheck.Document(pathlib.Path('policies/a"b<c>.md'), {"title": "T"}, [], 1, [])
        for text in (sitegen.documents.register_row(doc), sitegen.documents.article_item(doc)):
            self.assertIn('href="a&quot;b&lt;c&gt;/"', text)
            self.assertNotIn('a"b', text)
            self.assertNotIn("<c>", text)

    def test_html_in_the_details_is_escaped_everywhere(self):
        evil = '<script>x</script>"'
        policy = (GOOD_POLICY.replace("title: Tidy desks", f"title: Tidy {evil}")
                  .replace("owner: Head of Operations", f"owner: Head {evil}"))
        article = (GOOD_ARTICLE.replace("title: A short note", f"title: Note {evil}")
                   .replace("summary: A short note about nothing much.", f"summary: Sum {evil}")
                   .replace("author: The Example Co team", f"author: Team {evil}"))
        error, pages = self.built({"policies/tidy-desks.md": policy, "articles/a-short-note.md": article})
        self.assertIsNone(error)
        for page in ("policies/index.html", "policies/tidy-desks/index.html",
                     "articles/index.html", "articles/a-short-note/index.html"):
            with self.subTest(page=page):
                self.assertNotIn("<script>", pages[page])
                self.assertIn("&lt;script&gt;x&lt;/script&gt;&quot;", pages[page])
        self.assertIn("Tidy &lt;script&gt;", pages["policies/index.html"])
        self.assertIn("Head &lt;script&gt;", pages["policies/index.html"])
        self.assertIn("Head &lt;script&gt;", pages["policies/tidy-desks/index.html"])
        self.assertIn("Sum &lt;script&gt;", pages["articles/index.html"])
        self.assertIn("Sum &lt;script&gt;", pages["articles/a-short-note/index.html"])
        self.assertIn("Team &lt;script&gt;", pages["articles/a-short-note/index.html"])
        self.assertIn("<title>Note &lt;script&gt;", pages["articles/a-short-note/index.html"])


if __name__ == "__main__":
    unittest.main()
