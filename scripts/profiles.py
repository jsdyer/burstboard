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


def gap_label(ms):
    if ms < 1000:
        return f"{ms} milliseconds"
    if ms < 60000:
        return f"{ms/1000:g} seconds"
    return gap_text(ms/86400000)


def trails(s, c):
    """Choose real pairs and days from the current edition, including UTC ties."""
    groups = {}
    for e in measured(s["events"]):
        if e["source"]:
            groups.setdefault(e["source"], []).append(e)
    cards = []
    if groups:
        name, timed = max(groups.items(), key=lambda item: len(item[1]))
        if len(timed) > 1:
            a, b = min(zip(timed, timed[1:]), key=lambda pair: gap_days(*pair))
            gap = gap_label(round(gap_days(a, b)*86400000))
            url = esc(urlencode(dict(source=name, pair=a["id"])))
            cards.append(f'<a href="?{url}#compare">{gap} apart<small>Compare two flashes from the source with the most timed bursts here.</small></a>')
        counts = Counter((name, e["utc"][:10]) for name, events in groups.items() for e in events)
        (name, day), count = counts.most_common(1)[0]
        url = esc(urlencode({"source":name,"from":day,"through":day}))
        cards.append(f'<a href="?{url}#compare">{count} in one day<small>Step through the most detections from one source on a UTC day, {day}.</small></a>')
    if c.get("spectrum_examples"):
        name = c["spectrum_examples"][0]["burst"]
        parts = next(e["components"] for e in s["events"] if e["id"] == name)
        cards.append(f'<a href="spectra/{esc(name.lower())}/">One burst, {parts} parts<small>See which radio frequencies each part covered.</small></a>')
    return '<nav class="cards trails" aria-label="Try a real observation">' + "".join(cards) + '</nav>'


def homepage(s, c, pages):
    initial = next(p for p in pages if p["name"] == c["default_source"])
    timed = measured([e for e in s["events"] if e["source"] == initial["name"]])
    recent = timed[-4:][::-1]
    dates = measured(s["events"])
    linked = sum(bool(e["source"]) for e in s["events"])
    return f"""<p class="context">The British Columbia telescope CHIME caught {s["counts"]["bursts"]:,} bursts in this catalogue. Astronomers linked {linked:,} of them to {s["counts"]["repeating_sources"]} sources seen to flash more than once. These are saved observations from {dates[0]["utc"][:10]} to {dates[-1]["utc"][:10]} UTC.</p>
{trails(s,c)}
<section class="panel" id="compare" tabindex="-1" aria-labelledby="compare-title">
<p class="kicker">Follow one repeating source</p><h2 id="compare-title">How long until CHIME saw another flash?</h2>
<noscript><p>The interactive timeline and its example links need JavaScript. The default source summary and saved profiles are available below.</p></noscript>
<p id="overview">{esc(initial['name'])} has {initial['count']} recorded bursts. <a href="results/{esc(initial['slug'])}/">Read the source profile</a>.</p>
<div id="pair-controls" hidden>
<div id="strip" aria-hidden="true"></div><div class="ends"><small id="first"></small><small id="last"></small></div>
<p class="context">Each tick marks one arrival. Close arrivals can overlap. Gold marks show the selected pair. Tap the timeline or step through the pairs below.</p>
<div id="pair-detail" aria-live="polite" aria-atomic="true"></div>
<label for="position" id="pair-number">Choose a pair</label><input id="position" type="range" min="0" value="0" step="1">
<div class="toolbar pairs"><button type="button" id="earlier">← Earlier pair</button><button type="button" id="later">Later pair →</button><button type="button" id="shortest">Shortest gap</button><button type="button" id="longest">Longest gap</button></div>
<p id="interval"></p>
<p>CHIME only watches a given direction for part of the day and can miss faint bursts. A long gap leaves room for unseen flashes. The next flash could arrive much sooner or later.</p>
</div>
<p class="toolbar"><a href="#filters">Change source or dates</a> <a href="#records">See individual bursts</a> <a id="share" hidden>Link to this view</a></p>
</section>
<section id="filters"><h2>Choose what to explore</h2>
<p>Pick a repeater to compare its arrivals. To look up an individual burst by name, select “All catalogue bursts” first. A source can have many different burst names. In a burst name such as FRB20221116F, the digits give the UTC date (16 November 2022) and the letter distinguishes bursts on that date. Use the timestamps to establish the order.</p>
<form id="search"><label>Source<select disabled id="source"><option>{esc(initial['name'])}</option></select></label>
<label>Burst or source name<input disabled type="search" id="q" placeholder="e.g. FRB20181222A"></label>
<label>From (UTC)<input disabled type="date" id="from"></label><label>Through (UTC)<input disabled type="date" id="through"></label>
<button disabled type="submit">Search catalogue</button><button disabled type="button" id="all">Show all bursts</button></form>
<p id="status" role="status">Loading the catalogue for interactive searches…</p><button type="button" id="broaden" hidden>Search all sources with these filters</button><p><a id="back-up" href="#compare">See the time between these bursts ↑</a></p>
<div id="timeline"></div></section>
<section id="records"><h2>Read one row as one flash</h2>
<p>Open a burst name for CHIME’s original plots. Select the number of parts to see their radio frequencies. A flash can have several peaks that astronomers measure separately. These parts are called components.</p>
<details class="gloss"><summary>Why are there hours beside a split-second flash?</summary>
<p>Exposure is the accumulated time CHIME could observe that patch of sky during the survey. Several bursts can share the same exposure, so adding those hours would double-count observing time.</p>
<p>As Earth turns, a source can pass through the telescope’s view. Upper and lower transit describe passages on opposite sides of the celestial pole. Some northern sources are visible on both passes. A zero means zero reported exposure for that pass. “Unreported” means the catalogue gives no value.</p>
<p>Different radio frequencies reach Earth at slightly different times after travelling through space. For consistency the clock here uses the earliest measured component at the same reference frequency, 400.195 MHz. All dates use UTC.</p></details>
<noscript><p>The latest timed examples for {esc(initial['name'])} appear below. Enable JavaScript to change sources and step through pairs, or browse the saved profiles.</p></noscript>
<div class="scroll" tabindex="0" role="region" aria-label="Recorded bursts"><table><thead><tr><th>Burst and CHIME plots</th><th>Arrival (UTC)</th><th>Parts</th><th>Time observing this sky position</th></tr></thead><tbody id="matches">{render_rows(recent)}</tbody></table></div>
<div class="toolbar"><button id="prev" type="button" disabled>Previous</button><button id="next" type="button" disabled>Next</button></div>
<p class="context">CHIME/FRB Catalogue 2 · released {esc(s["published"])}. Searches stay in your browser. Opening or sharing a view link includes its filters in the address.</p>
<p><a href="spectra/">Compare the radio frequencies within a flash</a> · <a href="#filters">Change search</a></p></section>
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
            f"The median gap is {gap_text(median(gaps))} across {len(gaps)} measured intervals. Half the gaps are at least this long. The longest recorded gap is {gap_text(max(gaps))}."
            if gaps
            else "Only one arrival is timed in this edition."
        )
        seasons = Counter(e["utc"][:4] for e in timed)
        annual = "".join(
            f"<tr><td>{year}</td><td>{count}</td></tr>"
            for year, count in sorted(seasons.items())
        )
        body = f"""<p class="context">Catalogue 2 · version {esc(s["version"])} · released {esc(s["published"])}</p>
<p><a href="../../?{esc(urlencode({'source':name}))}#compare">Step through pairs of flashes from this source →</a></p>
<section class="panel"><h2>Intervals between detections</h2><p>{paragraph}</p><p>Intervals use the earliest timed component of each burst at 400.195 MHz. CHIME only watches this part of the sky for part of the day. Other flashes could have gone unseen. The gap does not predict the next arrival.</p></section>
<section><h2>Detections by UTC year</h2><table><thead><tr><th>Calendar year</th><th>Distinct bursts with arrival times</th></tr></thead><tbody>{annual}</tbody></table></section>
<section><h2>Latest recorded detections</h2><p>Each row is one flash. A flash can contain several measured parts, called components. Exposure counts observing hours for that sky position and can repeat across rows. A flash itself usually lasts only milliseconds.</p><div class="scroll"><table><thead><tr><th>CHIME record</th><th>First component (UTC)</th><th>Components</th><th>Source exposure</th></tr></thead><tbody>{render_rows(timed[-8:][::-1])}</tbody></table></div>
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
