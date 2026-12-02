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
from spectrum_data import extract_spectra
from spectrum_pages import spectrum_pages, validate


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
            self.assertEqual(len(urls), len(config["featured"]) + len(config["spectrum_examples"]) + 3)
            self.assertEqual(len(data["events"]), data["counts"]["bursts"])
            self.assertEqual(
                sum(e["components"] for e in data["events"]), data["counts"]["rows"]
            )
            self.assertIn(
                "median gap", (out / "results/frb20180916b/index.html").read_text()
            )
            self.assertIn(data["published"], home)
            spectrum = (out / "spectra/frb20181222a/index.html").read_text()
            self.assertIn("includes 600 MHz (#3)", spectrum)
            self.assertIn("q=FRB20181222A&amp;mhz=600", spectrum)
            self.assertTrue(all(item["@type"] != "Dataset" for item in graph))

    def test_additional_worked_burst_and_legacy_snapshot(self):
        config = json.loads((ROOT / "web/config.json").read_text())
        cat = json.loads((ROOT / "web/data/catalogue.json").read_text())
        spectra = json.loads((ROOT / "web/data/spectra.json").read_text())
        config["spectrum_examples"].append({"burst":"FRB20201014B", "mhz":600})
        page, examples = spectrum_pages(spectra, cat, config)
        self.assertIn('href="frb20201014b/"', page)
        self.assertTrue(any(p["count"] == 7 and p["slug"] == "frb20201014b" for p in examples))
        older, examples = spectrum_pages(None, cat, config)
        self.assertIn("predates", older)
        self.assertEqual(examples, [])

    def test_spectrum_replay_preserves_partial_bounds_and_validates_units_and_identity(self):
        cat = {"version": "a", "published": "2026-01-01", "events": [{"id":"X", "components":2, "source":None}]}
        meta = {"version":"a","published_at":"2026-01-01","columns":[{"key":k,"unit":"MHz"} for k in ("low_freq","peak_freq","high_freq")]}
        header = "tns_name,sub_num,low_freq,peak_freq,high_freq\n"
        rows = "X,1,,650,700\nX,0,500,600,650\n"
        result = extract_spectra(meta, header + rows, cat)
        validate(result, cat)
        self.assertEqual(result["events"][0]["bands"], [[0,500,600,650],[1,None,650,700]])
        with self.assertRaisesRegex(ValueError, "Component identities"):
            extract_spectra(meta, header + rows.replace("X,1", "X,0"), cat)
        with self.assertRaisesRegex(ValueError, "Unordered"):
            extract_spectra(meta, header + rows.replace("500,600,650","500,700,650"), cat)
        meta["columns"][0]["unit"] = "GHz"
        with self.assertRaisesRegex(ValueError, "units"):
            extract_spectra(meta, header + rows, cat)
        with self.assertRaisesRegex(ValueError, "different release"):
            validate(dict(result, version="old"), cat)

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
