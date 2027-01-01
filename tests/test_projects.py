from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

import demo  # noqa: E402
import projects  # noqa: E402
from store import Store  # noqa: E402
from worker import execute  # noqa: E402


class ProjectsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Store(self.root)
        (self.root / "uploads").mkdir()
        self.pid = "a" * 32
        self.job("project_create", self.pid, host="example.org")

    def job(self, action, jid, contents=None, **kwargs):
        if contents:
            (self.root / "uploads" / (jid + ".csv")).write_text(
                contents, encoding="utf-8"
            )
        execute(self.store, dict(action=action, id=jid, project=self.pid, **kwargs))

    def test_domain_and_revision_isolation(self):
        rev, alien = ("b" * 32, "c" * 32)
        self.job("project_import", rev, "url;topic\nhttps://example.org/a;Setup\n")
        execute(
            self.store,
            dict(
                action="project_create",
                id="d" * 32,
                project="d" * 32,
                host="example.net",
            ),
        )
        other = self.root / "projects" / ("d" * 32)
        with self.assertRaisesRegex(ValueError, "project host"):
            self.job("project_import", alien, "url\nhttps://example.net/a\n")
        current = self.store.readj(self.root / "projects" / self.pid / "current.json")
        self.assertEqual(current["revision"], rev)
        self.assertFalse((other / "current.json").exists())

    def test_missing_and_zero_are_distinct(self):
        rev, gsc = ("b" * 32, "c" * 32)
        a = "https://example.org/a"
        self.job("project_import", rev, f"url;topic\n{a};Setup\n")
        self.job(
            "project_source",
            gsc,
            f"url;query;clicks;impressions\n{a};install guide;0;\n",
            revision=rev,
            source="gsc",
            period="June 2026",
        )
        project = self.root / "projects" / self.pid
        export = "e" * 32
        self.job(
            "project_build",
            export,
            revision=rev,
            gsc_revision=gsc,
            bundle="P0001",
            language="ru",
        )
        with ZipFile(project / "exports" / (export + ".zip")) as archive:
            query = json.loads(archive.read("pages.json"))[0]["queries"][0]
            self.assertEqual(query["clicks"], 0)
            self.assertIsNone(query["impressions"])
            self.assertIn(
                "Универсальное задание".encode(), archive.read("RUN_CHATGPT.md")
            )
        manifest = self.store.readj(project / "current.json")
        self.assertEqual(len(manifest["packages"]), 1)

    def test_gsc_refresh_requires_consistent_revision(self):
        rev, first, second, wstat, export = (key * 32 for key in "bcdef")
        url = "https://example.org/a"
        self.job("project_import", rev, f"url;topic\n{url};Setup\n")
        header = "url;query;clicks;impressions\n"
        self.job(
            "project_source",
            first,
            header + f"{url};old guide;5;45\n",
            revision=rev,
            source="gsc",
        )
        self.job(
            "project_enrich",
            wstat,
            "seed;phrase;count\nold guide;more old guides;12\n",
            revision=rev,
            gsc_revision=first,
        )
        self.job(
            "project_source",
            second,
            header + f"{url};new guide;8;80\n",
            revision=rev,
            source="gsc",
        )
        with self.assertRaisesRegex(ValueError, "GSC snapshot changed"):
            self.job(
                "project_build",
                export,
                revision=rev,
                gsc_revision=first,
                bundle="P0001",
            )
        self.job(
            "project_build", export, revision=rev, gsc_revision=second, bundle="P0001"
        )
        project = self.root / "projects" / self.pid
        with ZipFile(project / "exports" / (export + ".zip")) as archive:
            self.assertNotIn("wordstat_semantics.csv", archive.namelist())
            self.assertIn(b"new guide", archive.read("wordstat_seeds.csv"))

    def test_demo_has_independent_named_reports(self):
        output = self.root / "demo.zip"
        demo.build(output)
        with ZipFile(output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn(b";0", archive.read("ga4.csv"))
            self.assertIn(b";17", archive.read("metrika.csv"))
            self.assertIn(b"association", archive.read("wordstat_semantics.csv"))
            self.assertIn(b"# SEO editorial brief", archive.read("RUN_CHATGPT.md"))
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["traffic_sources"]["ga4"]["package_rows"], 2)
            self.assertEqual(manifest["traffic_sources"]["metrika"]["package_rows"], 1)
        with self.assertRaises(FileExistsError):
            demo.build(output)

    def test_spreadsheet_cells_remain_text(self):
        for value in ("=plain", " +text", "@tag", "-text"):
            self.assertEqual(projects.csv_cell(value), "'" + value)
        self.assertEqual(projects.csv_cell(0), 0)

    def test_package_limits_and_stable_order(self):
        pages = {
            f"https://example.org/{n}": dict(title="", topic="Manual", queries=[])
            for n in range(41)
        }
        packages = projects.package_pages(pages)
        self.assertEqual([len(x["urls"]) for x in packages], [20, 20, 1])
        self.assertEqual(
            packages, projects.package_pages(dict(reversed(list(pages.items()))))
        )


if __name__ == "__main__":
    unittest.main()
