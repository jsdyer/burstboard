import { filterEvents, arrivalPairs, elapsed } from "./model.mjs?v=2";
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
  const totals = new Map();
  for(const e of data.events) if(e.source) totals.set(e.source,(totals.get(e.source)||0)+1);
  for (const source of sources) options.add(new Option(source+" ("+totals.get(source)+")", source));
  const url = new URLSearchParams(location.search);
  const named = url.get("source");
  options.value =
    named === null
      ? config.default_source
      : sources.includes(named) || named === "unassigned"
        ? named
        : "";
  $("q").value = url.get("q") || "";
  $("from").value=url.get("from")||"";
  $("through").value=url.get("through")||"";
  let pairs, applied;
  function share(pair) {
    const params = new URLSearchParams(applied);
    if (pair) params.set("pair",pair.id);
    $("share").href="?"+params+"#compare";
    $("share").hidden=false;
  }
  function arrival(event, label) {
    const card=node("div");
    const link=node("a",event.id+" ↗");
    link.href="https://chime-frb.ca/catalogs/catalog2/"+encodeURIComponent(event.id);
    card.append(node("small",label+" · "+event.utc.slice(0,10)+" UTC"),
      node("strong",event.utc.slice(11,-1)),link);
    return card;
  }
  function selectPair(index) {
    if (!pairs) return;
    const {timed,gaps}=pairs;
    const i=Math.max(0,Math.min(index,gaps.length-1));
    const first=timed[i],second=timed[i+1];
    $("position").value=i;
    $("position").setAttribute("aria-valuetext",first.id+" to "+second.id+", "+elapsed(gaps[i]));
    $("pair-number").textContent="Pair "+(i+1)+" of "+gaps.length;
    $("earlier").disabled=i===0;
    $("later").disabled=i===gaps.length-1;
    for(const [j,tick] of [...$("strip").children].entries())
      tick.classList.toggle("selected",j===i||j===i+1);
    const gap=node("div");
    gap.className="duration";
    gap.append(node("small","Time between arrivals"),node("strong",elapsed(gaps[i])));
    if(gaps[i]>0 && gaps[i]<1000)gap.append(node("small",gaps[i]+" thousandth"+(gaps[i]===1?"":"s")+" of a second"));
    $("pair-detail").replaceChildren(arrival(first,"First flash"),gap,arrival(second,"Next match"));
    share(first);
  }
  $("position").addEventListener("input",e=>selectPair(Number(e.target.value)));
  $("earlier").onclick=()=>selectPair(Number($("position").value)-1);
  $("later").onclick=()=>selectPair(Number($("position").value)+1);
  $("shortest").onclick=()=>selectPair(pairs.shortest);
  $("longest").onclick=()=>selectPair(pairs.longest);
  $("strip").onclick=e=>{
    if(!pairs)return;
    const box=$("strip").getBoundingClientRect();
    const target=(e.clientX-box.left)/box.width;
    let closest=0;
    pairs.positions.forEach((p,i)=>{
      if(Math.abs(p-target)<Math.abs(pairs.positions[closest]-target))closest=i;
    });
    selectPair(closest);
  };
  function compare(sameSource, requested) {
    applied = new URLSearchParams({source:options.value});
    for(const key of ["q","from","through"])if($(key).value)applied.set(key,$(key).value);
    share();
    pairs=sameSource ? arrivalPairs(result) : null;
    $("pair-controls").hidden=!pairs;
    $("overview").replaceChildren();
    if (!pairs) {
      $("compare-title").textContent=result.length?"What did CHIME detect?":"No matching bursts";
      $("overview").textContent=!result.length
        ? "Try a wider date range or search the name across all sources."
        : sameSource ? "Comparing arrival times needs two timed bursts. Widen the dates or remove the name filter."
        : "These records can come from different places in the sky. Choose one repeating source to compare the time between its flashes. A burst without an association could still repeat beyond these observations.";
      return;
    }
    const {timed,gaps,median,positions}=pairs;
    $("compare-title").textContent="How long until CHIME saw another flash?";
    $("overview").append(node("strong",options.value)," · "+timed.length+" timed bursts in this selection. Compare two consecutive matches.");
    $("strip").replaceChildren(...positions.map(fraction=>{
      const mark=node("i");
      mark.style.left=(fraction*100)+"%";
      return mark;
    }));
    const oneDay=timed[0].utc.slice(0,10)===timed.at(-1).utc.slice(0,10);
    const stamp=e=>oneDay?e.utc.slice(11,-1):e.utc.slice(0,10);
    $("first").textContent=stamp(timed[0]);
    $("last").textContent=stamp(timed.at(-1));
    $("position").max=gaps.length-1;
    $("position").disabled=gaps.length===1;
    $("interval").textContent=gaps.length===1 ? "Only one gap in this selection." :
      "The middle gap (median) is "+elapsed(median)+" across "+gaps.length+" intervals. Half are at least this long.";
    const i=timed.findIndex(e=>e.id===requested);
    selectPair(i>=0&&i<gaps.length?i:pairs.shortest);
  }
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
      if(!options.value && e.source){
        const sourceLink=node("a","Follow "+e.source);
        sourceLink.href="?"+new URLSearchParams({source:e.source})+"#compare";
        td.append(node("br"),sourceLink);
      }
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
  function apply(requested) {
    if (
      $("from").value &&
      $("through").value &&
      $("from").value > $("through").value
    ) {
      $("status").textContent = "Choose an end date on or after the start date. The previous selection is still shown.";
      return false;
    }
    result = filterEvents(data.events, {
      source: options.value,
      query: $("q").value,
      start: $("from").value,
      end: $("through").value,
    });
    page = 0;
    const sameSource = options.value && options.value !== "unassigned";
    compare(sameSource,requested);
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
    $("broaden").hidden=!!result.length||!options.value;
    $("back-up").hidden=!pairs;
    return true;
  }
  $("broaden").onclick=()=>{options.value="";apply();};
  $("search").addEventListener("submit", (e) => {
    e.preventDefault();
    if(apply() && pairs) { $("compare").focus(); $("compare").scrollIntoView(); }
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
  apply(url.get("pair"));
  for(const control of $("search").elements)control.disabled=false;
  if(location.hash==="#compare")$("compare").scrollIntoView();
  if(location.hash==="#filters")$("filters").scrollIntoView();
}
main().catch(() => {
  $("status").textContent =
    "The search could not load. The saved source timelines are available below.";
});
