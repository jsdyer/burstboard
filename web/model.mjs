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
