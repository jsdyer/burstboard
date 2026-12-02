"""Read the published component-level fit frequencies from the Catalogue 2 CSV."""
import csv
from io import StringIO
from math import isfinite

FIELDS = ("low_freq", "peak_freq", "high_freq")


def parse_frequency(text):
    if text.strip().lower() in ("", "nan", "none", "null"):
        return None
    value = float(text)
    if not isfinite(value) or value <= 0:
        raise ValueError("Invalid spectral frequency")
    return value


def extract_spectra(meta, csv_text, catalogue):
    units = {field["key"]: field["unit"] for field in meta["columns"]}
    if any(units.get(key) != "MHz" for key in FIELDS):
        raise ValueError("Review CHIME frequency field names and units")
    source = csv.DictReader(StringIO(csv_text))
    if not set((*FIELDS, "tns_name", "sub_num")).issubset(source.fieldnames or []):
        raise ValueError("Missing CHIME component spectrum fields")
    bursts = {e["id"]: {"id": e["id"], "source": e["source"], "bands": []} for e in catalogue["events"]}
    for row in source:
        index = int(row["sub_num"])
        if index < 0:
            raise ValueError("Invalid CHIME component number")
        frequencies = [parse_frequency(row[key]) for key in FIELDS]
        measured = [n for n in frequencies if n is not None]
        if measured != sorted(measured):
            raise ValueError("Unordered CHIME component frequencies")
        bursts[row["tns_name"]]["bands"].append([index, *frequencies])
    for event in catalogue["events"]:
        bands = bursts[event["id"]]["bands"]
        bands.sort(key=lambda row: row[0])
        if len({row[0] for row in bands}) != len(bands) or len(bands) != event["components"]:
            raise ValueError("Component identities disagree with catalogue")
    return {"version": meta["version"], "published": meta["published_at"],
            "fields": ["sub_num", *FIELDS], "unit": "MHz", "events": list(bursts.values())}
