import { filterEvents, intervals, gapLabel } from "./model.mjs";
const $ = (id) => document.getElementById(id);
const node = (tag, text = "") => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
async function main() {
  const [data, config] = await Promise.all(
    ["data/catalogue.json", "config.json"].map(async (path) => {
      const response = await fetch(path);
      if (!response.ok) throw Error("Source unavailable");
      return response.json();
    }),
  );
  const sources = [
    ...new Set(data.events.map((e) => e.source).filter(Boolean)),
  ].sort();
  const options = $("source");
  options.replaceChildren(
    new Option("All catalogue bursts", ""),
    new Option("No repeater association", "unassigned"),
  );
  for (const source of sources) options.add(new Option(source, source));
  const url = new URLSearchParams(location.search);
  const named = url.get("source");
  options.value =
    named === null
      ? config.default_source
      : sources.includes(named) || named === "unassigned"
        ? named
        : "";
  $("q").value = url.get("q") || "";
  let page = 0;
  let result = [];
  function drawTable() {
    $("matches").replaceChildren();
    const take = config.page_size,
      begin = page * take,
      part = result.slice(begin, begin + take);
    for (const e of part) {
      const tr = node("tr"),
        td = node("td"),
        a = node("a", e.id);
      a.href =
        "https://chime-frb.ca/catalogs/catalog2/" + encodeURIComponent(e.id);
      td.append(a);
      const componentCell = node("td");
      const spectrumLink = node("a", String(e.components));
      spectrumLink.href = "spectra/?" + new URLSearchParams({q:e.id});
      spectrumLink.setAttribute("aria-label", e.components + " component spectra for " + e.id);
      componentCell.append(spectrumLink);
      tr.append(
        td,
        node("td", e.utc || "Unreported"),
        componentCell,
      );
      const measurements = [];
      if (e.up !== null)
        measurements.push("Upper transit " + e.up.toFixed(1) + " h");
      if (e.low !== null)
        measurements.push("Lower transit " + e.low.toFixed(1) + " h");
      const exposure = node("td", measurements.join(" · ") || "Unreported");
      if (e.exposure_note) {
        const details = node("details");
        details.append(
          node("summary", "Exposure note"),
          node("p", e.exposure_note),
        );
        exposure.append(details);
      }
      tr.append(exposure);
      $("matches").append(tr);
    }
    $("status").textContent = result.length
      ? `${result.length.toLocaleString("en-CA")} distinct bursts. Showing ${begin + 1}–${begin + part.length}.`
      : "No matching bursts.";
    $("prev").disabled = page === 0;
    $("next").disabled = begin + part.length >= result.length;
  }
  function apply() {
    if (
      $("from").value &&
      $("through").value &&
      $("from").value > $("through").value
    ) {
      $("status").textContent = "The start date must come before the end date.";
      return;
    }
    result = filterEvents(data.events, {
      source: options.value,
      query: $("q").value,
      start: $("from").value,
      end: $("through").value,
    });
    page = 0;
    const sameSource = options.value && options.value !== "unassigned";
    const gaps = sameSource ? intervals(result).sort((a, b) => a - b) : [];
    const mid = Math.floor(gaps.length / 2);
    $("interval").textContent = gaps.length
      ? "Median interval between the selected detections of " +
        options.value +
        " is " +
        gapLabel(
          gaps.length % 2 ? gaps[mid] : (gaps[mid - 1] + gaps[mid]) / 2,
        ) +
        "."
      : "";
    $("timeline").replaceChildren();
    if (sameSource && result.length) {
      const years = new Map();
      for (const e of result)
        if (e.utc) {
          const y = e.utc.slice(0, 4);
          years.set(y, (years.get(y) || 0) + 1);
        }
      const figure = node("figure"),
        caption = node("figcaption", "Detected bursts per year (UTC)");
      figure.append(caption);
      const max = Math.max(...years.values());
      for (const [year, count] of [...years].sort()) {
        const line = node("div"),
          bar = node("span");
        bar.className = "bar";
        bar.setAttribute("aria-hidden", "true");
        bar.style.setProperty("--size", (count / max) * 55 + "%");
        line.append(node("small", year + " · " + count + "  "), bar);
        figure.append(line);
      }
      $("timeline").append(figure);
    }
    drawTable();
  }
  $("search").addEventListener("submit", (e) => {
    e.preventDefault();
    apply();
  });
  options.addEventListener("change", () => apply());
  $("all").addEventListener("click", () => {
    $("search").reset();
    options.value = "";
    apply();
  });
  $("prev").addEventListener("click", () => {
    page--;
    drawTable();
  });
  $("next").addEventListener("click", () => {
    page++;
    drawTable();
  });
  apply();
}
main().catch(() => {
  $("status").textContent =
    "The search could not load. The saved source timelines are available below.";
});
