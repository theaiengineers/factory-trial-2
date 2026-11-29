import pathlib
import tempfile
import unittest

import sitegen


class Hours(unittest.TestCase):
    def test_hours_open(self):
        self.assertEqual(sitegen.hours_open({"open": "09:00", "close": "17:30"}), 8.5)
        self.assertEqual(sitegen.hours_open({"open": None, "close": None}), 0)

    def test_a_closed_day_says_closed(self):
        self.assertIn("Closed", sitegen.row({"day": "Sunday", "open": None, "close": None}))

    def test_the_page_has_every_day_the_total_and_the_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = sitegen.build(pathlib.Path(tmp), "abc123").read_text(encoding="utf-8")
        for word in ("Monday", "Sunday", "Open 46.5 hours a week.", "<!-- version: abc123 -->"):
            self.assertIn(word, text)

    def test_names_are_escaped(self):
        self.assertIn("&lt;b&gt;", sitegen.page({"shop": "<b>", "days": []}))


if __name__ == "__main__":
    unittest.main()
