import assert from "node:assert/strict";
import test from "node:test";
import {
  DOC_AI_TIMEOUT_MS,
  LOCAL_OFFLINE_TIMEOUT_MS,
  OTHER_LIVE_TIMEOUT_MS,
  PLAYGROUND_LIVE_TIMEOUT_MS,
  REMOTE_OFFLINE_TIMEOUT_MS,
  resolveRequestTimeoutMs,
} from "./timeouts.ts";

test("live timeouts strictly exceed worst-case backend provider + Upstash Redis budgets", () => {
  // DocAI: 45s submit + 6 * (2s sleep + 45s status) + 45s results + 5s Redis = 377s
  const docAiBackendWorstMs = (45 + 6 * (2 + 45) + 45 + 5) * 1000;
  assert.equal(resolveRequestTimeoutMs("/api/v2/live/document/extract"), DOC_AI_TIMEOUT_MS);
  assert.ok(DOC_AI_TIMEOUT_MS > docAiBackendWorstMs);

  // Playground analyze + optional 105B advisory: 60s Prism (DEFAULT_TIMEOUT_SECONDS) + 45s 105B + 2 * 5s Redis = 115s
  const analyzeBackendWorstMs = (60 + 45 + 10) * 1000;
  assert.equal(resolveRequestTimeoutMs("/api/v2/live/playground/analyze"), PLAYGROUND_LIVE_TIMEOUT_MS);
  assert.ok(PLAYGROUND_LIVE_TIMEOUT_MS > analyzeBackendWorstMs);

  // Voice STT/TTS: 45s provider + 5s Redis = 50s
  const voiceBackendWorstMs = (45 + 5) * 1000;
  assert.equal(resolveRequestTimeoutMs("/api/v2/live/voice/transcribe"), OTHER_LIVE_TIMEOUT_MS);
  assert.equal(resolveRequestTimeoutMs("/api/v2/live/voice/synthesize"), OTHER_LIVE_TIMEOUT_MS);
  assert.equal(resolveRequestTimeoutMs("/api/v2/live/capabilities"), OTHER_LIVE_TIMEOUT_MS);
  assert.ok(OTHER_LIVE_TIMEOUT_MS > voiceBackendWorstMs);
});

test("offline timeouts stay fast locally and tolerate Render Free cold starts remotely", () => {
  assert.equal(resolveRequestTimeoutMs("/api/v2/capabilities", ""), LOCAL_OFFLINE_TIMEOUT_MS);
  assert.equal(resolveRequestTimeoutMs("/api/v2/playground/analyze", "   "), LOCAL_OFFLINE_TIMEOUT_MS);
  assert.equal(
    resolveRequestTimeoutMs("/api/v2/capabilities", "https://viveka-ai-v2.onrender.com"),
    REMOTE_OFFLINE_TIMEOUT_MS,
  );
  assert.ok(REMOTE_OFFLINE_TIMEOUT_MS >= 60_000);
});
