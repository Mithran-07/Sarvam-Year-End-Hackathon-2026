import assert from "node:assert/strict";
import test from "node:test";
import { computeSelectiveRisk, formatPct, softmaxTemperatureLogits } from "./labMath.ts";

test("formatPct renders missing or non-finite values as Unavailable, never zero", () => {
  assert.equal(formatPct(null), "Unavailable");
  assert.equal(formatPct(undefined), "Unavailable");
  assert.equal(formatPct(Number.NaN), "Unavailable");
  assert.equal(formatPct(0.91), "91%");
  assert.equal(formatPct(0.2246, 1), "22.5%");
});

test("computeSelectiveRisk returns null when zero predictions are accepted", () => {
  assert.equal(computeSelectiveRisk(0, 0), null);
  assert.equal(computeSelectiveRisk(3, 0), null);
  assert.equal(computeSelectiveRisk(2, 10), 0.2);
});

test("softmaxTemperatureLogits preserves ranking and rejects non-positive T", () => {
  const base = softmaxTemperatureLogits([3.0, 1.0, 0.2], 1.0);
  const hot = softmaxTemperatureLogits([3.0, 1.0, 0.2], 2.0);
  const cold = softmaxTemperatureLogits([3.0, 1.0, 0.2], 0.5);
  assert.ok(Math.abs(base.reduce((a, b) => a + b, 0) - 1) < 1e-12);
  assert.ok(cold[0] > base[0] && base[0] > hot[0]);
  assert.throws(() => softmaxTemperatureLogits([1, 2], 0));
  assert.throws(() => softmaxTemperatureLogits([1, 2], -1));
});
