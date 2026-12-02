export function coversFrequency([, low, , high], mhz) {
  return low != null && high != null && low <= mhz && mhz <= high;
}

export function searchSpectra(events, { source = "", query = "", mhz = null, shape = "" } = {}) {
  const needle = query.trim().toUpperCase().replace(/\s+/g, "");
  return events.filter((event) => {
    if (source === "unassigned" ? event.source : source && event.source !== source) return false;
    if (shape === "multiple" && event.bands.length < 2) return false;
    if (shape === "single" && event.bands.length !== 1) return false;
    if (needle && !event.id.toUpperCase().includes(needle) && !(event.source || "").toUpperCase().includes(needle)) return false;
    return mhz === null || event.bands.some((band) => coversFrequency(band, mhz));
  });
}

const display = new Intl.NumberFormat("en-CA", {minimumFractionDigits: 1, maximumFractionDigits: 1});
export function frequencyLabel(value) {
  return value == null ? "Unreported" : display.format(value);
}
