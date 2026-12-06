import { coversFrequency, frequencyLabel, searchSpectra } from "./spectrum-model.mjs";

const get = (id) => document.getElementById(id);
function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function anchor(text, href) {
  const link = el("a", text);
  link.href = href;
  return link;
}
function bandChart(bands, mhz) {
  const measured = bands.filter(([, low, , high]) => low != null && high != null);
  if (measured.length < 2) return null;
  const lo = Math.floor(Math.min(...measured.map((b) => b[1])));
  const hi = Math.max(lo + 1, Math.ceil(Math.max(...measured.map((b) => b[3]))));
  const percent = (value) => 100 * (value - lo) / (hi - lo);
  const figure = el("figure");
  figure.className = "band-chart";
  figure.setAttribute("aria-hidden", "true");
  const guide = mhz !== null && mhz >= lo && mhz <= hi;
  figure.append(el("figcaption", lo + " to " + hi + " MHz · line = fitted band, dot = peak" +
    (guide ? ", vertical mark = " + mhz + " MHz" : "")));
  for (const [index, low, peak, high] of measured) {
    const row = el("div"), track = el("div"), line = el("i");
    row.className = "band-row";
    line.style.left = percent(low) + "%";
    line.style.width = (percent(high) - percent(low)) + "%";
    track.append(line);
    if (peak !== null) {
      const dot = el("b");
      dot.style.left = percent(peak) + "%";
      track.append(dot);
    }
    if (guide) {
      const marker = el("span");
      marker.style.left = percent(mhz) + "%";
      track.append(marker);
    }
    row.append(el("small", "#" + index), track);
    figure.append(row);
  }
  return figure;
}
function bandDetails(event, mhz, open) {
  const item = el("details");
  item.open = open;
  const matches = event.bands.filter((band) => mhz === null || coversFrequency(band, mhz));
  const count = event.bands.length;
  const label = mhz === null ? `${count} component${count === 1 ? "" : "s"}` :
    `${matches.length} of ${count} component${count === 1 ? "" : "s"} at ${mhz} MHz`;
  item.append(el("summary", event.id + " · " + label));
  const note = event.source ? "Repeating source " + event.source : "No repeater association in this release.";
  item.append(el("p", note));
  const chart = bandChart(event.bands, mhz);
  if (chart) item.append(chart);
  const scroll = el("div");
  scroll.className = "scroll";
  const table = el("table");
  table.append(el("caption", "Component fits for " + event.id + " in MHz"));
  const head = el("tr");
  for (const title of ["Component", "Low", "Peak", "High", ...(mhz === null ? [] : [mhz + " MHz"])]) {
    const th = el("th", title);
    th.scope = "col";
    head.append(th);
  }
  const thead = el("thead"), tbody = el("tbody");
  thead.append(head);
  for (const band of event.bands) {
    const tr = el("tr"), th = el("th", "#" + band[0]);
    th.scope = "row";
    tr.append(th, ...band.slice(1).map((n) => el("td", frequencyLabel(n))));
    if (mhz !== null) {
      const match = coversFrequency(band, mhz);
      const text = band[1] === null || band[3] === null ? "Unreported" : match ? "Inside fit" : "Outside fit";
      tr.append(el("td", text));
      if (match) tr.className = "fit-match";
    }
    tbody.append(tr);
  }
  table.append(thead, tbody);
  scroll.append(table);
  item.append(scroll);
  const links = el("p");
  links.append(anchor("CHIME record and plots", "https://chime-frb.ca/catalogs/catalog2/" + encodeURIComponent(event.id)),
    " · ", anchor("Arrival time and exposure", "../?" + new URLSearchParams({source:"",q:event.id})));
  item.append(links);
  return item;
}

async function start() {
  const [data, config] = await Promise.all(["../data/spectra.json","../config.json"].map(async (url) => {
    const response = await fetch(url);
    if (!response.ok) throw Error("Spectrum data unavailable");
    return response.json();
  }));
  if (data.version !== get("band-search").dataset.version) throw Error("Edition mismatch");
  const sources = [...new Set(data.events.map((event) => event.source).filter(Boolean))].sort();
  for (const name of sources) get("band-source").add(new Option(name, name));
  const params = new URLSearchParams(location.search);
  const source = get("band-source"), shape = get("band-shape"), query = get("band-q"), freq = get("band-freq");
  if (sources.includes(params.get("source")) || params.get("source") === "unassigned") source.value = params.get("source");
  if (["multiple","single"].includes(params.get("shape"))) shape.value = params.get("shape");
  query.value = params.get("q") || "";
  const raw = params.get("mhz");
  if (raw !== null && raw.trim() && Number.isFinite(Number(raw)) && Number(raw) > 0) freq.value = String(Number(raw));
  let results = [], page = 0, mhz = null, exact = "";
  function paint() {
    const start = page * config.page_size, end = Math.min(results.length, start + config.page_size);
    const count = results.length.toLocaleString("en-CA");
    get("band-status").textContent = results.length ? `${count} named burst${results.length === 1 ? "" : "s"}. Showing ${start + 1}–${end}.` : "No matching bursts.";
    get("band-matches").replaceChildren(...results.slice(start,end).map(event => bandDetails(event, mhz, event.id.toUpperCase() === exact)));
    get("band-prev").disabled = page === 0;
    get("band-next").disabled = end >= results.length;
  }
  function apply() {
    if (!freq.validity.valid || (freq.value !== "" && !(freq.valueAsNumber > 0))) {
      get("band-matches").replaceChildren();
      get("band-prev").disabled = get("band-next").disabled = true;
      get("band-share").removeAttribute("href");
      get("band-status").textContent = "Enter a positive frequency in MHz.";
      return;
    }
    mhz = freq.value === "" ? null : freq.valueAsNumber;
    exact = query.value.trim().toUpperCase().replace(/\s+/g, "");
    results = searchSpectra(data.events, {source:source.value, query:query.value, mhz, shape:shape.value});
    page = 0;
    const link = new URL(location.href);
    link.search = "";
    for (const [key, value] of [["q",query.value.trim()],["source",source.value],["shape",shape.value],["mhz",freq.value]]) {
      if (value) link.searchParams.set(key,value);
    }
    // Use an explicit share link. Typing a burst name alone stays local.
    get("band-share").href = link.href;
    paint();
  }
  get("band-search").addEventListener("submit", (event) => {event.preventDefault(); apply();});
  get("band-clear").onclick = () => {get("band-search").reset(); apply();};
  get("band-prev").onclick = () => {page--; paint();};
  get("band-next").onclick = () => {page++; paint();};
  apply();
  for(const control of get("band-search").elements)control.disabled=false;
}
start().catch(() => {get("band-status").textContent = "The frequency data could not load. The worked spectra above open as published pages.";});
