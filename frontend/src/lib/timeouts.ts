/**
 * Per-route fetch timeout bounds derived from actual backend provider + Upstash Redis timeouts:
 * - DocAI: 45s submit + 6 * (2s sleep + 45s poll) + 45s results + 5s Redis = 377s -> 395s.
 * - Playground analyze (with optional 105B advisory): 60s Prism + 45s 105B + 2 * 5s Redis = 115s -> 130s.
 *   (SarvamPrismClient defaults to 60s and overrides tracked_client timeout on /v2/systemone.)
 * - Voice STT/TTS & live capabilities: 45s provider + 5s Redis (or ~60s Render Free cold start) -> 65s.
 * - Offline remote API (cross-origin Render Free cold start): 60s; same-origin local: 15s.
 */
export const DOC_AI_TIMEOUT_MS = 395_000;
export const PLAYGROUND_LIVE_TIMEOUT_MS = 130_000;
export const OTHER_LIVE_TIMEOUT_MS = 65_000;
export const REMOTE_OFFLINE_TIMEOUT_MS = 60_000;
export const LOCAL_OFFLINE_TIMEOUT_MS = 15_000;

export function resolveRequestTimeoutMs(path: string, apiBase: string = ""): number {
  if (path === "/api/v2/live/document/extract") return DOC_AI_TIMEOUT_MS;
  if (path === "/api/v2/live/playground/analyze") return PLAYGROUND_LIVE_TIMEOUT_MS;
  if (path.startsWith("/api/v2/live/")) return OTHER_LIVE_TIMEOUT_MS;
  return apiBase.trim().length > 0 ? REMOTE_OFFLINE_TIMEOUT_MS : LOCAL_OFFLINE_TIMEOUT_MS;
}
