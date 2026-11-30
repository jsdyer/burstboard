import test from "node:test";
import assert from "node:assert/strict";
import { filterEvents, intervals, gapLabel } from "../web/model.mjs";
const events = [
  { id: "BurstA", source: "EXTRA", utc: "2022-01-01T00:00:00.000Z" },
  { id: "BurstB", source: "EXTRA", utc: "2022-01-02T12:00:00.000Z" },
  { id: "BurstC", source: null, utc: null },
];
test("arbitrary extra source, inclusive date bounds and missing associations", () => {
  assert.deepEqual(
    filterEvents(events, {
      source: "EXTRA",
      start: "2022-01-02",
      end: "2022-01-02",
    }).map((e) => e.id),
    ["BurstB"],
  );
  assert.equal(filterEvents(events, { query: "burst c" }).length, 1);
  assert.equal(filterEvents(events, { source: "unassigned" })[0].id, "BurstC");
  assert.equal(filterEvents(events, { end: "2022-01-02" }).length, 2);
  assert.deepEqual(intervals(events), [1.5]);
  assert.equal(gapLabel(1.5), "1.50 days");
});
