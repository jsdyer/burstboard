"""Produce dated, citable timelines from event-level CHIME data."""

from collections import Counter
from datetime import datetime
from html import escape
from statistics import median
from urllib.parse import quote, urlencode


def esc(value):
    return escape(str(value), quote=True)


def official(name):
    return "https://chime-frb.ca/catalogs/catalog2/" + quote(name, safe="")


def links(pages, prefix):
    return (
        '<div class="cards">'
        + "".join(
            f'<a href="{prefix}{p["slug"]}/">{esc(p["name"])}<small>{p["count"]} detections</small></a>'
            for p in pages
        )
        + "</div>"
    )


def directory(pages):
    return (
        links(pages, "./")
        + '<p><a href="../">Search all sources and individual bursts</a></p>'
    )


def measured(events):
    return sorted((e for e in events if e["utc"]), key=lambda e: (e["utc"], e["id"]))


def gap_days(a, b):
    return (
        datetime.fromisoformat(b["utc"]) - datetime.fromisoformat(a["utc"])
    ).total_seconds() / 86400


def gap_text(days):
    return (
        f"{days:.2f} days"
        if days >= 1
        else (f"{days*24:.2f} hours" if days * 24 >= 1 else f"{days*1440:.2f} minutes")
    )


def render_rows(events):
    result = []
    for event in events:
        metrics = []
        for key, label in [("up", "Upper transit"), ("low", "Lower transit")]:
            val = event[key]
            if val is not None:
                metrics.append(f"{label} {val:,.1f} h")
        exposure = " · ".join(metrics) or "Unreported"
        if event["exposure_note"]:
            exposure += f'<details><summary>Exposure note</summary><p>{esc(event["exposure_note"])}</p></details>'
        result.append(
            f'<tr><td><a href="{esc(official(event["id"]))}">{esc(event["id"])}</a></td><td>{esc(event["utc"] or "Unreported")}</td><td>{event["components"]}</td><td>{exposure}</td></tr>'
        )
    return "".join(result)


def homepage(s, c, pages):
    initial = next(p for p in pages if p["name"] == c["default_source"])
    recent = measured([e for e in s["events"] if e["source"] == initial["name"]])[-4:][
        ::-1
    ]
    return f"""<p class="context">CHIME/FRB Catalogue 2 · released {esc(s["published"])} · {s["counts"]["bursts"]:,} distinct bursts · {s["counts"]["repeating_sources"]} sources identified as repeaters.</p>
<form id="search"><label>Source<select id="source"><option>{esc(initial['name'])}</option></select></label>
<label>Burst or source name<input type="search" id="q" placeholder="e.g. FRB20181222A"></label>
<label>From (UTC)<input type="date" id="from"></label><label>Through (UTC)<input type="date" id="through"></label>
<button type="submit">Search catalogue</button><button type="button" id="all">Show all bursts</button></form>
<p id="status" role="status">{initial['count']} recorded detections of {esc(initial['name'])}.</p><p id="interval"></p><div id="timeline"></div>
<div class="scroll"><table><thead><tr><th>Burst and CHIME plots</th><th>Earliest arrival at 400.195 MHz (UTC)</th><th>Components</th><th>Reported source exposure</th></tr></thead><tbody id="matches">{render_rows(recent)}</tbody></table></div>
<div class="toolbar"><button id="prev" type="button" disabled>Previous</button><button id="next" type="button" disabled>Next</button></div>
<p class="context">One row represents one named burst. Upper and lower transit values describe telescope exposure for the source position; overlapping exposure can recur across records. The gap between detections includes periods when CHIME was not observing. Searches stay in your browser.</p>
<p><a href="spectra/">Find component spectra by frequency in MHz</a>.</p>
<section><h2>Repeating-source profiles</h2>{links(pages,'results/')}</section>"""


def make_pages(s, c):
    for name in c["featured"]:
        events = [e for e in s["events"] if e["source"] == name]
        timed = measured(events)
        if not timed:
            raise ValueError("Missing configured source " + name)
        first, last = timed[0]["utc"][:10], timed[-1]["utc"][:10]
        intro = f"CHIME records {len(events)} distinct bursts associated with {name} in Catalogue 2. Dated detections run from {first} to {last} UTC."
        gaps = [gap_days(a, b) for a, b in zip(timed, timed[1:])]
        paragraph = (
            f"The median gap between successive detections is {gap_text(median(gaps))} across {len(gaps)} measured intervals. The longest recorded gap is {gap_text(max(gaps))}."
            if gaps
            else "Only one arrival is timed in this edition."
        )
        seasons = Counter(e["utc"][:4] for e in timed)
        annual = "".join(
            f"<tr><td>{year}</td><td>{count}</td></tr>"
            for year, count in sorted(seasons.items())
        )
        body = f"""<p class="context">Catalogue 2 · version {esc(s["version"])} · released {esc(s["published"])}</p>
<section class="panel"><h2>Intervals between detections</h2><p>{paragraph}</p><p>Intervals use the earliest timed component of each burst at 400.195 MHz. Telescope exposure varies. These observed gaps do not measure an intrinsic emission period.</p></section>
<section><h2>Detections by UTC year</h2><table><thead><tr><th>Calendar year</th><th>Distinct bursts with arrival times</th></tr></thead><tbody>{annual}</tbody></table></section>
<section><h2>Latest recorded detections</h2><div class="scroll"><table><thead><tr><th>CHIME record</th><th>First component (UTC)</th><th>Components</th><th>Source exposure</th></tr></thead><tbody>{render_rows(timed[-8:][::-1])}</tbody></table></div>
<p><a href="../../?{esc(urlencode({'source':name}))}">Explore all {len(events)} detections and their exposure notes</a></p></section>"""
        yield dict(
            slug=name.lower(),
            name=name,
            count=len(events),
            title=name + " fast radio burst timeline",
            description=intro,
            html=body,
        )


def schema(snapshot, base):
    # CHIME asks for attribution and citation, and does not give these records a CC licence.
    return ()
