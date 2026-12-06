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

import {arrivalPairs, elapsed} from "../web/model.mjs";
test("pairs keep millisecond gaps, ignore untimed events and measure actual elapsed spacing",()=>{
  const timed=[35,0,15].map((ms,i)=>({id:String(i),source:"X",utc:new Date(ms).toISOString()}));
  const pair=arrivalPairs([...timed,{source:"X",utc:null}]);
  assert.deepEqual(pair.gaps,[15,20]);
  assert.deepEqual(pair.positions,[0,15/35,1]);
  assert.deepEqual([pair.shortest,pair.longest,pair.median],[0,1,17.5]);
  assert.equal(elapsed(15),"15 ms");
  assert.equal(elapsed(36336),"36.336 seconds");
  assert.equal(arrivalPairs(timed.slice(0,1)),null);
  assert.equal(arrivalPairs([...timed,{...timed[0],source:"Y"}]),null);
  const tie=arrivalPairs([timed[0],{...timed[0],id:"B"}]);
  assert.deepEqual(tie.positions,[.5,.5]);
  assert.equal(elapsed(tie.gaps[0]),"same recorded millisecond");
});
