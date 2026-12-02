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

import { coversFrequency, frequencyLabel, searchSpectra } from "../web/spectrum-model.mjs";
test("frequency search compares unrounded inclusive component fits and preserves missing values", () => {
  const bursts = [
    {id:"FRBA",source:"ONE",bands:[[0,400,450,500.01],[1,600,650,750]]},
    {id:"FRBB",source:null,bands:[[0,null,450,500]]},
  ];
  assert.equal(coversFrequency(bursts[0].bands[0],500.01),true);
  assert.equal(coversFrequency(bursts[0].bands[0],500.014),false);
  assert.equal(frequencyLabel(null),"Unreported");
  assert.equal(searchSpectra(bursts,{mhz:550}).length,0);
  assert.equal(searchSpectra(bursts,{mhz:600,source:"ONE",shape:"multiple",query:"FRB A"}).length,1);
  assert.equal(searchSpectra(bursts,{mhz:450,source:"unassigned"}).length,0);
  assert.equal(searchSpectra(bursts,{shape:"single",source:"unassigned"}).length,1);
});
