from pathlib import Path
import json
import re
import sys
import tempfile
import shutil
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import build
from refresh import extract


class PublicationTests(unittest.TestCase):
    def test_offline_canonical_profiles(self):
        config = json.loads((ROOT / "web/config.json").read_text())
        data = json.loads((ROOT / "web/data/catalogue.json").read_text())
        tool = json.loads((ROOT / "tool.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "web", root / "web")
            shutil.copy(ROOT / "tool.json", root)
            shutil.copy(ROOT / "README.md", root)
            count = build(root)
            out = root / "dist"
            urls = [
                n.text
                for n in ET.parse(out / "sitemap.xml").iter()
                if n.tag.endswith("}loc")
            ]
            self.assertEqual(len(urls), len(set(urls)))
            self.assertEqual(count, len(urls))
            base = "https://coolcode.ca" + tool["url"]
            for url in urls:
                self.assertTrue(url.startswith(base))
                page = (out / url.removeprefix(base) / "index.html").read_text()
                self.assertIn(f'<link rel="canonical" href="{url}">', page)
                self.assertNotIn("{{", page)
            home = (out / "index.html").read_text()
            graph = json.loads(
                re.search(
                    r'<script type="application/ld\+json">(.*?)</script>', home
                ).group(1)
            )["@graph"]
            self.assertEqual(len(urls), len(config["featured"]) + 2)
            self.assertEqual(len(data["events"]), data["counts"]["bursts"])
            self.assertEqual(
                sum(e["components"] for e in data["events"]), data["counts"]["rows"]
            )
            self.assertIn(
                "median gap", (out / "results/frb20180916b/index.html").read_text()
            )
            self.assertIn(data["published"], home)
            self.assertTrue(all(item["@type"] != "Dataset" for item in graph))

    def test_earliest_measured_component_and_partial_editions(self):
        meta = {
            "id": "catalog2",
            "version": "sample",
            "published_at": "2026-01-14",
            "doi": "example",
            "counts": {"bursts": 1, "rows": 2, "repeating_sources": 1},
        }
        header = (
            "tns_name,repeater_name,event_id,sub_num,mjd_400,exp_up,exp_low,exp_notes\n"
        )
        rows = "FRBa,S,212,0,,0,,note\nFRBa,S,212,1,60000,0,15,upper\n"
        event = extract(meta, header + rows)["events"][0]
        self.assertTrue(event["utc"].startswith("2023-02-25"))
        self.assertEqual(
            (event["components"], event["up"], event["low"], event["exposure_note"]),
            (2, 0, 15, "upper"),
        )
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            extract(meta, header + rows.splitlines()[0] + "\n")
