"""Render the catalogue-wide frequency search and two examples from the published fits."""
from math import ceil, floor
from urllib.parse import urlencode

from profiles import esc, official


def covers(band, frequency):
    return band[1] is not None and band[3] is not None and band[1] <= frequency <= band[3]


def number(value):
    return "Unreported" if value is None else f"{value:,.1f}"


METHOD = ('CHIME reports the low and high frequencies where its fitted spectrum exceeds 10% of the component’s '
          'model peak, clipped at the observing-band edges. The peak column gives the frequency of maximum fitted '
          'intensity. Values outside those bounds can still have emission. The search uses unrounded, inclusive '
          'bounds in MHz. Displayed frequencies are rounded to one decimal place. Component numbers follow the CSV sub_num column, starting at zero. CHIME’s public plot tabs start at one.')


def validate(spectra, catalogue):
    if (spectra["version"], spectra["published"]) != (catalogue["version"], catalogue["published"]):
        raise ValueError("Spectrum snapshot is from a different release")
    counts = {event["id"]: (event["components"],event["source"]) for event in catalogue["events"]}
    found = {event["id"]: (len(event["bands"]),event["source"]) for event in spectra["events"]}
    if len(spectra["events"]) != len(found) or counts != found:
        raise ValueError("Spectrum snapshot does not cover catalogue bursts")


def work_example(event, mhz, edition):
    name, bands = event["id"], event["bands"]
    hits = [b for b in bands if covers(b, mhz)]
    known = [n for b in bands for n in b[1:] if n is not None]
    lo = floor(min(known)) if known else 0
    hi = max(lo + 1, ceil(max(known))) if known else 1
    def position(value):
        return 100 * (value - lo) / (hi - lo)

    guide = lo <= mhz <= hi
    marker = f'<span style="left:{position(mhz):.4f}%"></span>' if guide else ""
    chart = []
    rows = []
    for index, low, peak, high in bands:
        inside = covers([index, low, peak, high], mhz)
        membership = "Unreported" if low is None or high is None else ("Inside fit" if inside else "Outside fit")
        rows.append(f'<tr><th scope="row">#{index}</th><td>{number(low)}</td><td>{number(peak)}</td><td>{number(high)}</td><td>{membership}</td></tr>')
        if low is not None and high is not None:
            width = position(high) - position(low)
            line = f'<i style="left:{position(low):.4f}%;width:{width:.4f}%"></i>'
            dot = '' if peak is None else f'<b style="left:{position(peak):.4f}%"></b>'
            chart.append(f'<div class="band-row"><small>#{index}</small><div>{line}{dot}{marker}</div></div>')
    figure = (f'<figure class="band-chart" aria-hidden="true"><figcaption>{lo:g} to {hi:g} MHz · line = fitted band, dot = peak{f", vertical mark = {mhz:g} MHz" if guide else ""}</figcaption>{"".join(chart)}</figure>'
              if chart else "")
    matched = ", ".join(f"#{b[0]}" for b in hits)
    source = (f'CHIME associates the burst with repeating source {esc(event["source"])}.' if event["source"] else
              'CHIME lists this burst without a repeater association in this edition.')
    count_text = (f'{len(hits)} of the {len(bands)} published components {"includes" if len(hits) == 1 else "include"} {mhz:g} MHz' +
                  (f' ({matched}).' if hits else '.'))
    query = esc(urlencode({"q": name, "mhz": mhz}))
    content = (f'<p class="context">CHIME/FRB Catalogue 2 · release {esc(edition)}. {source}</p>'
               f'<section><h2>Where does {mhz:g} MHz fall?</h2><p>{count_text} Each row is one part of the same flash. Imagine checking a narrow slice of radio frequencies. Where the vertical mark crosses a coloured line, that slice falls inside the fitted range for that part.</p>'
               f'{figure}<div class="scroll" tabindex="0" role="region" aria-label="Component frequencies"><table>'
               f'<caption>Fitted frequency range and peak in MHz</caption><thead><tr><th scope="col">Component</th><th scope="col">Low</th>'
               f'<th scope="col">Peak</th><th scope="col">High</th><th scope="col">{mhz:g} MHz</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
               f'<p><a href="../?{query}">Change the frequency for {esc(name)}</a> · <a href="{esc(official(name))}">Open CHIME’s burst plots</a></p></section>'
               f'<section><h2>What the fitted band means</h2><p>{METHOD}</p><p><a href="../">Search all burst spectra</a> · '
               f'<a href="../../?{esc(urlencode({"source":"","q":name}))}">Find its arrival time and exposure</a></p></section>')
    return {"name": name, "slug": name.lower(), "count":len(bands), "title":f"{name} component spectrum",
            "description":f"One flash can have several parts that stand out at different radio frequencies. Compare the {len(bands)} parts of {name} in CHIME/FRB Catalogue 2. {count_text}", "html":content}


def spectrum_pages(spectra, catalogue, config):
    if spectra is None:
        return "This capture predates the component-frequency files. <a href='../'>Explore the burst timelines</a>.", []
    validate(spectra, catalogue)
    events = spectra["events"]
    by_name = {event["id"]:event for event in events}
    examples = [work_example(by_name[item["burst"]],item["mhz"],spectra["published"]) for item in config["spectrum_examples"]]
    bands = [b for e in events for b in e["bands"]]
    bounded = sum(b[1] is not None and b[3] is not None for b in bands)
    stats = []
    for mhz in (450, 600, 750):
        counts = [sum(covers(b, mhz) for b in e["bands"]) for e in events]
        stats.append(f'<tr><th scope="row"><a href="?mhz={mhz}">{mhz} MHz</a></th><td>{sum(n != 0 for n in counts):,}</td><td>{sum(counts):,}</td></tr>')
    cards = "".join(f'<a href="{p["slug"]}/">{esc(p["name"])}<small>{p["count"]} components</small></a>' for p in examples)
    home = f'''<p class="context">CHIME/FRB Catalogue 2 · released {esc(spectra["published"])}. Of {len(bands):,} catalogue components, {bounded:,} have both frequency bounds and {len(bands)-bounded:,} lack a complete range.</p>
<p>Imagine moving a radio dial across a single flash. Different parts can stand out at different settings. Here a “component” means one part of a flash and a “spectrum” shows how its strength varies with frequency. The catalogue gives fitted ranges in megahertz (MHz).</p>
<p>Try a worked burst below, then change the frequency to see which coloured ranges include it. Clear the name to search across all bursts.</p>
<div class="cards">{cards}</div>
<form id="band-search" data-version="{esc(spectra["version"])}"><label>Burst or repeater name<input disabled type="search" id="band-q" placeholder="e.g. FRB20181222A"></label>
<label>Frequency in MHz<input disabled id="band-freq" type="number" step="any" min="0" placeholder="e.g. 600"></label>
<label>Source<select disabled id="band-source"><option value="">All sources</option><option value="unassigned">No repeater association</option></select></label>
<label>Burst structure<select disabled id="band-shape"><option value="">Any component count</option><option value="multiple">Multiple components</option><option value="single">One component</option></select></label>
<button disabled type="submit">Find spectra</button><button disabled id="band-clear" type="button">Clear search</button></form>
<p id="band-status" role="status">Loading the frequency search…</p><div id="band-matches"></div>
<div class="toolbar"><button id="band-prev" disabled type="button" disabled>Previous</button><button id="band-next" disabled type="button" disabled>Next</button><a id="band-share" href="./">Link to this search</a></div>

<section><h2>How many fitted bands contain a frequency?</h2><div class="scroll"><table><caption>Full catalogue · one burst may contain multiple components</caption><thead><tr><th scope="col">Frequency</th><th scope="col">Distinct bursts</th><th scope="col">Component bands</th></tr></thead><tbody>{"".join(stats)}</tbody></table></div>
<p>{METHOD}</p><p>Selected bands describe the catalogue fits. CHIME’s sensitivity, its observing band and missing fits affect these counts. Open a burst’s CHIME record for the measured waterfall plot and fit notes.</p></section>'''
    return home, examples
