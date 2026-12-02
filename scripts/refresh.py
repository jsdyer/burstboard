"""Convert the official Catalogue 2 CSV to one record per named burst."""

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from math import isfinite
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from spectrum_data import extract_spectra

ROOT = Path(__file__).resolve().parents[1]
META = "https://chime-frb.ca/api/v1/catalogs/catalog2"
EPOCH = datetime(1858, 11, 17, tzinfo=timezone.utc)


def download(url):
    with urlopen(
        Request(
            url,
            headers={
                "User-Agent": "CoolCode open catalogue reader (https://coolcode.ca/)"
            },
        ),
        timeout=90,
    ) as response:
        return response.read()


def optional_number(value):
    if value is None or value.strip().lower() in ("", "nan", "none", "null"):
        return None
    number = float(value)
    if not isfinite(number):
        raise ValueError("Invalid measurement")
    return number


def extract(meta, csv_text):
    if meta["id"] != "catalog2" or not meta["version"] or not meta["published_at"]:
        raise ValueError("Unexpected catalogue metadata")
    bursts = defaultdict(list)
    csv_rows = csv.DictReader(StringIO(csv_text))
    required = {
        "tns_name",
        "repeater_name",
        "event_id",
        "sub_num",
        "mjd_400",
        "exp_up",
        "exp_low",
        "exp_notes",
    }
    if not required.issubset(csv_rows.fieldnames or []):
        raise ValueError("Missing Catalogue 2 fields")
    for row in csv_rows:
        if not row["tns_name"].strip() or not row["event_id"]:
            raise ValueError("Missing burst identity")
        bursts[row["tns_name"]].append(row)
    events = []
    for name, parts in bursts.items():
        if (
            len({p["event_id"] for p in parts}) != 1
            or len({p["repeater_name"] for p in parts}) != 1
        ):
            raise ValueError(f"Conflicting catalogue identity for {name}")
        if len({p["sub_num"] for p in parts}) != len(parts):
            raise ValueError(f"Duplicate sub-burst in {name}")
        # Catalogue times are per component. Use the earliest measured arrival at 400.195 MHz.
        timed = [(optional_number(p["mjd_400"]), p) for p in parts]
        measured = [(mjd, p) for mjd, p in timed if mjd is not None]
        first, record = (
            min(measured, key=lambda pair: pair[0]) if measured else (None, parts[0])
        )
        utc = (
            (EPOCH + timedelta(days=first))
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
            if first is not None
            else None
        )
        events.append(
            {
                "id": name,
                "source": record["repeater_name"] or None,
                "utc": utc,
                "components": len(parts),
                "up": optional_number(record["exp_up"]),
                "low": optional_number(record["exp_low"]),
                "exposure_note": record["exp_notes"] or None,
            }
        )
    counts = meta["counts"]
    if (
        not events
        or len(events) != counts["bursts"]
        or sum(e["components"] for e in events) != counts["rows"]
        or len({e["source"] for e in events if e["source"]})
        != counts["repeating_sources"]
    ):
        raise ValueError("Incomplete catalogue; the publication totals disagree")
    return {
        "version": meta["version"],
        "published": meta["published_at"],
        "doi": meta["doi"],
        "counts": counts,
        "events": sorted(
            events, key=lambda e: (e["utc"] is None, e["utc"] or "", e["id"])
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if bool(args.metadata) != bool(args.csv):
        parser.error("Use both --metadata and --csv for a local edition")
    meta = json.loads(args.metadata.read_bytes() if args.metadata else download(META))
    url = next(f["url"] for f in meta["downloads"] if f["format"].upper() == "CSV")
    if urlsplit(url).scheme != "https" or urlsplit(url).hostname not in {
        "chime-frb.ca",
        "assets.chime-frb.ca",
    }:
        raise ValueError("Unexpected catalogue download location")
    text = (args.csv.read_bytes() if args.csv else download(url)).decode("utf-8-sig")
    data = extract(meta, text)
    spectra = extract_spectra(meta, text, data)
    target = ROOT / "web/data/catalogue.json"
    for path, payload in [(target, data), (target.with_name("spectra.json"), spectra)]:
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
        temp.replace(path)
    if not args.metadata:
        status = target.with_name("status.json")
        today = (
            datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )
        old = json.loads(status.read_text()) if status.exists() else {}
        if (
            old.get("source_release") != data["version"]
            or old.get("checked_at", "")[:10] != today[:10]
        ):
            payload = {
                "source_release": data["version"],
                "checked_at": today,
                "bursts": len(data["events"]),
            }
            status_tmp = status.with_suffix(".tmp")
            status_tmp.write_text(json.dumps(payload, indent=2) + "\n")
            status_tmp.replace(status)
    print(
        f"Verified {len(data['events'])} distinct bursts in CHIME edition {data['version']}."
    )
