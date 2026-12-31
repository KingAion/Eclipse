"""Offline checks for Markdown links, client navigation and path case on macOS."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = (("README.md", "Docs/ru/README.md"), ("CHANGELOG.md", "Docs/ru/CHANGELOG.md"),
         ("Docs/en/INSTALL.md", "Docs/ru/INSTALL.md"),
         ("Docs/en/v6.md", "Docs/ru/v6.md"))
CLIENTS = ("codex", "claude-code", "gemini-cli", "opencode", "hermes-agent")


def pages():
    yield from ROOT.glob("*.md")
    for name in CLIENTS:
        yield ROOT / ("." + name) / "README.md"
    for folder in ("Docs", "tests", "benchmarks", "skills"):
        yield from (ROOT / folder).rglob("*.md")


def links(page):
    text = page.read_text(encoding="utf-8")
    urls = re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)
    urls.extend(re.findall(r'(?:href|src|srcset)="([^"]+)"', text))
    for url in urls:
        parts = urlsplit(url)
        if not parts.scheme and not parts.netloc:
            dest = (page.parent / unquote(parts.path)).resolve() if parts.path else page
            yield dest, unquote(parts.fragment)


class Navigation(unittest.TestCase):
    def test_localized_brand_assets(self):
        assets = ROOT / "Docs/assets"
        for home, cover in zip(PAGES[0], ("hero.png", "hero-ru.png")):
            targets = set(links(ROOT / home))
            for name in ("logo.png", "logo-dark.png", cover):
                self.assertIn((assets / name, ""), targets, home)
            self.assertIn((assets, ""), targets)

    def test_license_links(self):
        for home, history in zip(PAGES[0], PAGES[1]):
            targets = list(links(ROOT / home))
            self.assertIn((ROOT / "Docs/assets/license-mit.svg", ""), targets)
            self.assertIn((ROOT / "LICENSE", ""), targets)
            self.assertIn((ROOT / "LICENSE", ""), list(links(ROOT / history)))

    def test_changelog_navigation(self):
        for home, history in zip(PAGES[0], PAGES[1]):
            self.assertIn((ROOT / history, ""), list(links(ROOT / home)))
            self.assertIn((ROOT / history, ""), list(links(ROOT / "Docs/README.md")))

    def test_language_switches_are_reciprocal(self):
        for en, ru in PAGES:
            for current, other in ((en, ru), (ru, en)):
                self.assertIn((ROOT / other, ""), list(links(ROOT / current)), current)

    def test_client_navigation(self):
        for name in CLIENTS:
            port = ROOT / ("." + name)
            for home in PAGES[0]:
                self.assertIn((port, ""), list(links(ROOT / home)), home)
            targets = {path for path, _ in links(port / "README.md")}
            self.assertIn(port / "client.json", targets)
            self.assertIn(ROOT / "tests" / name, targets)
            self.assertIn(ROOT / "skills/eclipse-v6/SKILL.md", targets)
            self.assertIn(ROOT / "Docs/ru/INSTALL.md", targets)
            self.assertIn(ROOT / "Docs/en/INSTALL.md", targets)

    def test_local_pages_and_headings_exist(self):
        for page in pages():
            for dest, fragment in links(page):
                with self.subTest(page=page, target=dest, anchor=fragment):
                    self.assertTrue(dest.is_relative_to(ROOT))
                    self.assertTrue(dest.exists(), dest)
                    # exists() alone misses case errors on common macOS volumes.
                    parent = ROOT
                    for part in dest.relative_to(ROOT).parts:
                        self.assertIn(part, {p.name for p in parent.iterdir()})
                        parent = parent / part
                    if fragment:
                        titles = re.findall(r"^#+ (.+)$", dest.read_text(encoding="utf-8"), re.M)
                        anchors = [re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles]
                        self.assertIn(fragment, anchors)
