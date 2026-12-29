import assert from "node:assert/strict";
import test from "node:test";
import { UI_COPY } from "./i18n.ts";
import {
  FLAGSHIP_TRANSFER_CALIBRATION_PROBS,
  STORY_SCENE_DURATIONS_SEC,
  STORY_SCENE_OFFSETS_SEC,
  STORY_TOTAL_DURATION_SEC,
  SUPPORTED_UI_LOCALES,
  UI_LOCALE_STORAGE_KEY,
  computeScaledTransferProbs,
  describeConformalTarget,
  describeTemperatureShift,
  formatMmSs,
  formatTemperatureValue,
  getSceneEndSec,
  getSceneStartSec,
  loadStoredLocale,
  resolvePlaygroundDefaultForLocale,
  saveStoredLocale,
} from "./scientificHelpers.ts";

test("D01: Playground defaults pair every UI locale strictly with matching input language and script", () => {
  const kn = resolvePlaygroundDefaultForLocale("kn-IN");
  assert.equal(kn.locale, "kn-IN");
  assert.equal(kn.scenarioId, "services-kn");
  assert.match(kn.text, /[\u0C80-\u0CFF]/, "Kannada default text must contain Kannada script");
  assert.doesNotMatch(kn.text, /[\u0B80-\u0BFF]/, "Kannada default text must not contain Tamil script");

  const ta = resolvePlaygroundDefaultForLocale("ta-IN");
  assert.equal(ta.locale, "ta-IN");
  assert.equal(ta.scenarioId, "transfer-ta");
  assert.match(ta.text, /[\u0B80-\u0BFF]/);

  const hi = resolvePlaygroundDefaultForLocale("hi-IN");
  assert.equal(hi.locale, "hi-IN");
  assert.equal(hi.scenarioId, "travel-hi");
  assert.match(hi.text, /[\u0900-\u097F]/);

  const en = resolvePlaygroundDefaultForLocale("en-US");
  assert.equal(en.locale, "en-US");
  assert.equal(en.scenarioId, "support-en");
  assert.match(en.text, /[A-Za-z]/);
});

test("D02: UI locale persistence stores valid locales, rejects unknown values, and survives storage errors", () => {
  const map = new Map<string, string>();
  const mockStorage = {
    getItem: (k: string) => map.get(k) ?? null,
    setItem: (k: string, v: string) => {
      map.set(k, v);
    },
  };

  assert.equal(loadStoredLocale(mockStorage), "en-US");
  saveStoredLocale("kn-IN", mockStorage);
  assert.equal(mockStorage.getItem(UI_LOCALE_STORAGE_KEY), "kn-IN");
  assert.equal(loadStoredLocale(mockStorage), "kn-IN");

  mockStorage.setItem(UI_LOCALE_STORAGE_KEY, "xx-INVALID");
  assert.equal(loadStoredLocale(mockStorage), "en-US");

  const throwingStorage = {
    getItem: () => {
      throw new Error("SecurityError");
    },
    setItem: () => {
      throw new Error("QuotaExceededError");
    },
  };
  assert.equal(loadStoredLocale(throwingStorage), "en-US");
  assert.equal(saveStoredLocale("ta-IN", throwingStorage), "ta-IN");
});

test("D03: All four UI locales (EN, TA, HI, KN) provide complete non-empty top-level translation groups", () => {
  const enKeys = Object.keys(UI_COPY["en-US"]);
  for (const loc of SUPPORTED_UI_LOCALES) {
    assert.deepEqual(Object.keys(UI_COPY[loc]), enKeys, `Locale ${loc} missing top-level keys`);
    assert.equal(UI_COPY[loc].showcase.tabs.length, 5);
    assert.equal(UI_COPY[loc].showcase.stages.length, 5);
    assert.equal(UI_COPY[loc].stories.chapters.length, 6);
    assert.equal(UI_COPY[loc].research.navSections.length, 5);
    assert.equal(UI_COPY[loc].demo.ctas.length, 7);
    assert.ok(UI_COPY[loc].translationReviewNote.length > 0);
  }
  assert.match(UI_COPY["kn-IN"].translationReviewNote, /pending native-speaker review/i);
  assert.match(UI_COPY["ta-IN"].translationReviewNote, /pending native-speaker review/i);
  assert.match(UI_COPY["hi-IN"].translationReviewNote, /pending native-speaker review/i);
});

test("D04: Story timeline durations and offsets sum cleanly to 02:30 (150s) with exact MM:SS formatting", () => {
  assert.equal(STORY_SCENE_DURATIONS_SEC.length, 6);
  assert.equal(STORY_TOTAL_DURATION_SEC, 150);
  assert.equal(formatMmSs(STORY_TOTAL_DURATION_SEC), "02:30");
  assert.equal(formatMmSs(9), "00:09");
  assert.equal(formatMmSs(50), "00:50");
  assert.deepEqual(STORY_SCENE_OFFSETS_SEC, [0, 22, 46, 72, 100, 125]);
  assert.equal(getSceneStartSec(0), 0);
  assert.equal(getSceneEndSec(0), 22);
  assert.equal(getSceneStartSec(4), 100);
  assert.equal(getSceneEndSec(5), 150);
  assert.equal(formatMmSs(Number.NaN), "00:00");
});

test("D05: Temperature descriptions are direction-aware and never claim unverified calibration improvement", () => {
  const cold = describeTemperatureShift(0.5);
  assert.equal(cold.direction, "sharper");
  assert.match(cold.title, /sharper/i);
  assert.doesNotMatch(cold.title, /softer/i);
  assert.match(cold.calibrationCaveat, /does NOT establish better calibration/i);

  const unit = describeTemperatureShift(1.0);
  assert.equal(unit.direction, "unchanged");
  assert.match(unit.title, /unchanged/i);

  const hot = describeTemperatureShift(2.0);
  assert.equal(hot.direction, "softer");
  assert.match(hot.title, /softer/i);
  assert.match(hot.calibrationCaveat, /does NOT establish better calibration/i);
});

test("D06: Conformal descriptions bind strictly to selected target coverage (no stale 90% copy)", () => {
  const c95 = describeConformalTarget(0.95);
  assert.equal(c95.targetPct, 95);
  assert.equal(c95.alpha, "0.05");
  assert.match(c95.summary, /95%/);
  assert.doesNotMatch(c95.summary, /90%/);
  assert.doesNotMatch(c95.caveat, /90%/);
  assert.match(c95.caveat, /Unavailable/);

  const c80 = describeConformalTarget(0.8);
  assert.equal(c80.targetPct, 80);
  assert.equal(c80.alpha, "0.20");
  assert.match(c80.summary, /80%/);
  assert.doesNotMatch(c80.summary, /90%/);

  const c90 = describeConformalTarget(0.9);
  assert.equal(c90.targetPct, 90);
  assert.equal(c90.alpha, "0.10");
});

test("D07: Showcase flagship distribution sums to 1.0 and matches backend temperature base probs", () => {
  const total = FLAGSHIP_TRANSFER_CALIBRATION_PROBS.reduce((acc, p) => acc + p.probability, 0);
  assert.ok(Math.abs(total - 1.0) < 1e-12);
  assert.deepEqual(
    FLAGSHIP_TRANSFER_CALIBRATION_PROBS.map((p) => p.pct),
    [91, 6, 2, 1],
  );
  const t05 = computeScaledTransferProbs(0.5);
  const t10 = computeScaledTransferProbs(1.0);
  const t20 = computeScaledTransferProbs(2.0);
  assert.ok(Math.abs(t05[0] - 0.9951) < 1e-3, `Expected T=0.5 top ~0.9951, got ${t05[0]}`);
  assert.ok(Math.abs(t10[0] - 0.91) < 1e-3);
  assert.ok(Math.abs(t20[0] - 0.6623) < 1e-3, `Expected T=2.0 top ~0.6623, got ${t20[0]}`);
});

test("D05/D06 review regressions: precise T formatting, localized descriptions, and clean public copy", () => {
  assert.equal(formatTemperatureValue(0.95), "0.95");
  assert.equal(formatTemperatureValue(1.05), "1.05");
  assert.equal(formatTemperatureValue(0.01), "0.01");
  assert.equal(formatTemperatureValue(0.5), "0.5");
  assert.equal(formatTemperatureValue(1.0), "1.0");

  const nearOneCold = describeTemperatureShift(0.95);
  assert.equal(nearOneCold.direction, "sharper");
  assert.match(nearOneCold.subtitle, /T = 0\.95/);
  assert.doesNotMatch(nearOneCold.subtitle, /T = 1\.0\b/);

  for (const loc of ["ta-IN", "hi-IN", "kn-IN"] as const) {
    const tCold = describeTemperatureShift(0.5, loc);
    assert.equal(tCold.direction, "sharper");
    assert.notEqual(tCold.title, describeTemperatureShift(0.5, "en-US").title);
    const c95 = describeConformalTarget(0.95, loc);
    assert.equal(c95.targetPct, 95);
    assert.match(c95.summary, /95%/);
    assert.doesNotMatch(c95.summary, /90%/);
    assert.equal(UI_COPY[loc].voice.safeguards.length, 5);
  }
  assert.doesNotMatch(UI_COPY["en-US"].playground.fixturesHeading, /app_service\.run_workbench/);
});
