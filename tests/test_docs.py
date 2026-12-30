"""Check the bilingual entry points and local navigation without network access."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = (("README.md", "i18n/README.ru.md"), ("INSTALL.md", "i18n/INSTALL.ru.md"),
         ("docs/v6.md", "i18n/v6.ru.md"))


def links(page):
    for url in re.findall(r"\[[^\]]+\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
        parts = urlsplit(url)
        if not parts.scheme and not parts.netloc:
            dest = (page.parent / unquote(parts.path)).resolve() if parts.path else page
            yield dest, unquote(parts.fragment)


class Navigation(unittest.TestCase):
    def test_language_switches_are_reciprocal(self):
        for en, ru in PAGES:
            for current, other in ((en, ru), (ru, en)):
                self.assertIn((ROOT / other, ""), list(links(ROOT / current)), current)

    def test_local_pages_and_headings_exist(self):
        for pair in PAGES:
            for name in pair:
                for dest, fragment in links(ROOT / name):
                    with self.subTest(page=name, target=dest, anchor=fragment):
                        self.assertTrue(dest.is_relative_to(ROOT))
                        self.assertTrue(dest.exists())
                        if fragment:
                            titles = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
                            anchors = [re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles]
                            self.assertIn(fragment, anchors)
