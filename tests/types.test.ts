import assert from "node:assert/strict";
import test from "node:test";
import { normalizeCounty, normalizeRegion } from "../src/types.js";
import { parseCountyInput } from "../src/tools/countyForecast.js";
import { validateCoordinates } from "../src/tools/forecast.js";

test("normalizeCounty accepts valid values case-insensitively", () => {
  assert.equal(normalizeCounty("dublin"), "DUBLIN");
  assert.equal(normalizeCounty(" westmeath "), "WESTMEATH");
});

test("normalizeCounty rejects unknown county", () => {
  assert.equal(normalizeCounty("LONDON"), null);
});

test("normalizeRegion accepts expected regions", () => {
  assert.equal(normalizeRegion("leinster"), "LEINSTER");
  assert.equal(normalizeRegion("Connaught"), "CONNAUGHT");
});

test("parseCountyInput splits valid and invalid counties", () => {
  const parsed = parseCountyInput(["Dublin", "Fake County", "Cork"]);
  assert.deepEqual(parsed.valid, ["DUBLIN", "CORK"]);
  assert.deepEqual(parsed.invalid, ["Fake County"]);
});

test("validateCoordinates guards invalid ranges", () => {
  assert.ok(validateCoordinates(100, 5));
  assert.ok(validateCoordinates(50, 200));
  assert.equal(validateCoordinates(53.3, -6.2), null);
});
