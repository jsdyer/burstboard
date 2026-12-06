export function filterEvents(
  events,
  { source = "", query = "", start = "", end = "" } = {},
) {
  const needle = query.trim().toUpperCase().replace(/\s+/g, "");
  return events
    .filter((e) => {
      const day = (e.utc || "").slice(0, 10);
      return (
        (!source ||
          (source === "unassigned" ? !e.source : e.source === source)) &&
        (!start || (day && day >= start)) &&
        (!end || (day && day <= end)) &&
        (!needle ||
          e.id.toUpperCase().includes(needle) ||
          (e.source || "").toUpperCase().includes(needle))
      );
    })
    .sort(
      (a, b) =>
        (b.utc || "").localeCompare(a.utc || "") || a.id.localeCompare(b.id),
    );
}
export function intervals(events) {
  const times = events
    .filter((e) => e.utc)
    .map((e) => Date.parse(e.utc))
    .sort((a, b) => a - b);
  return times.slice(1).map((time, i) => (time - times[i]) / 86400000);
}
export function gapLabel(days) {
  if (days >= 1) return days.toFixed(2) + " days";
  if (days * 24 >= 1) return (days * 24).toFixed(2) + " hours";
  return (days * 1440).toFixed(2) + " minutes";
}

// Compare consecutive timed arrivals within one association and the active filters.
// Work in integer milliseconds to preserve the precision of closely spaced pairs.
export function arrivalPairs(events) {
  const timed = events.filter(e => Number.isFinite(Date.parse(e.utc)))
    .sort((a,b) => Date.parse(a.utc)-Date.parse(b.utc) || a.id.localeCompare(b.id));
  if (!timed[0]?.source || timed.some(e => e.source !== timed[0].source)) return null;
  const times = timed.map(e => Date.parse(e.utc));
  const gaps = times.slice(1).map((t,i) => t-times[i]);
  if (!gaps.length) return null;
  const ordered = [...gaps].sort((a,b)=>a-b);
  const mid = Math.floor(gaps.length/2);
  const median = gaps.length%2 ? ordered[mid] : (ordered[mid-1]+ordered[mid])/2;
  const span = times.at(-1)-times[0];
  return {
    timed, gaps, median,
    shortest:gaps.indexOf(ordered[0]), longest:gaps.indexOf(ordered.at(-1)),
    positions:times.map(t => span ? (t-times[0])/span : .5),
  };
}

export function elapsed(ms) {
  if (ms===0) return "same recorded millisecond";
  if (ms<1000) return ms+" ms";
  if (ms<60000) return (ms/1000)+(ms===1000?" second":" seconds");
  if (ms<3600000) return Math.floor(ms/60000)+" min "+(ms%60000)/1000+" sec";
  if (ms<86400000) return Math.floor(ms/3600000)+" h "+Math.floor(ms%3600000/60000)+" min";
  return gapLabel(ms/86400000);
}
