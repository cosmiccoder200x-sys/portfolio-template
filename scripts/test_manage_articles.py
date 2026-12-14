import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from manage_articles import manage, url_key

ARTICLE = dict(title="Systems and AI", url="https://example.com/systems?utm_source=test",
               description="Lessons from an AI project.", published="2026-12-13",
               platform="LinkedIn", tags="AI, systems, ai", featured="true",
               thumbnail="https://example.com/cover.png", category="Engineering")


class CatalogTests(unittest.TestCase):
    def test_publish_normalizes_and_sorts(self):
        articles, identifier = manage([], "publish", ARTICLE)
        self.assertEqual(articles[0]["slug"], "systems-and-ai")
        self.assertEqual(articles[0]["tags"], ["AI", "systems"])
        second = dict(ARTICLE, url="https://example.com/next", published="2026-12-14")
        updated, _ = manage(articles, "publish", second)
        self.assertEqual(updated[0]["slug"], "systems-and-ai-2")
        self.assertEqual(updated[1]["id"], identifier)

    def test_duplicate_and_invalid_urls(self):
        articles, _ = manage([], "publish", ARTICLE)
        for url in ("http://www.example.com/systems/#fragment", "javascript:alert(1)",
                    "https://user@example.com/", "https://example.com:bad/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                manage(articles, "publish", dict(ARTICLE, url=url))
        self.assertEqual(url_key("https://example.com/?id=1"), "//example.com/?id=1")

    def test_invalid_required_and_date(self):
        for change in (dict(title=""), dict(published="2026-02-30"), dict(featured="yes")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                manage([], "publish", dict(ARTICLE, **change))

    def test_edit_and_delete_preserve_unrelated_data(self):
        articles, identifier = manage([], "publish", ARTICLE)
        articles[0]["custom"] = 42
        edited, _ = manage(articles, "edit", {"title": "Changed", "thumbnail": "!clear",
                                               "featured": "false"}, identifier)
        self.assertEqual(edited[0]["slug"], articles[0]["slug"])
        self.assertEqual(edited[0]["custom"], 42)
        self.assertEqual(edited[0]["thumbnail"], "")
        self.assertFalse(edited[0]["featured"])
        self.assertEqual(articles[0]["title"], ARTICLE["title"])
        self.assertEqual(manage(edited, "delete", {}, identifier)[0], [])
        with self.assertRaises(ValueError):
            manage(edited, "delete", {}, "missing")

    def test_cli_lifecycle_and_atomic_failure(self):
        with TemporaryDirectory() as directory:
            catalog = Path(directory) / "articles.json"
            catalog.write_text("[]\n", encoding="utf-8")
            script = Path(__file__).with_name("manage_articles.py")

            def run(operation, **values):
                env = {key: val for key, val in os.environ.items() if not key.startswith("ARTICLE_")}
                env.update({f"ARTICLE_{key.upper()}": val for key, val in values.items()})
                return subprocess.run([sys.executable, str(script), operation, "--file", str(catalog)],
                                      env=env, capture_output=True, text=True, check=False)

            self.assertEqual(run("publish", **ARTICLE).returncode, 0)
            identifier = json.loads(catalog.read_text())[0]["id"]
            before = catalog.read_bytes()
            self.assertNotEqual(run("publish", **ARTICLE).returncode, 0)
            self.assertEqual(catalog.read_bytes(), before)
            self.assertEqual(run("edit", identifier=identifier, title="Updated").returncode, 0)
            self.assertEqual(json.loads(catalog.read_text())[0]["title"], "Updated")
            self.assertEqual(run("delete", identifier=identifier).returncode, 0)
            self.assertEqual(json.loads(catalog.read_text()), [])
