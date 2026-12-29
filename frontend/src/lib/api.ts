import type {
  AnalysisSelector,
  CapabilitiesResponse,
  ConformalResponse,
  DecisionOutcome,
  HistoryRestoreResponse,
  LanguagesResponse,
  LiveCapabilitiesResponse,
  LiveDocumentExtractResponse,
  LivePlaygroundAnalyzeResponse,
  LiveVoiceSynthesizeResponse,
  LiveVoiceTranscribeResponse,
  MondrianResponse,
  PlaygroundAnalyzeResponse,
  PlaygroundClarifyResponse,
  PolicyCompareResponse,
  ReceiptEnvelope,
  ReceiptVerifyResponse,
  ResearchEvidenceResponse,
  RiskCoverageResponse,
  ScenariosResponse,
  StoryState,
  TemperatureResponse,
  ThresholdResponse,
  VoiceRespondResponse,
  VoiceTranscribeResponse,
} from "../types/v2";

import { resolveRequestTimeoutMs } from "./timeouts";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export { resolveRequestTimeoutMs };

async function requestJson<T>(
  path: string,
  options: { method?: "GET" | "POST"; body?: unknown; signal?: AbortSignal; accessToken?: string; timeoutMs?: number } = {},
): Promise<T> {
  const controller = new AbortController();
  const timeoutMs = options.timeoutMs ?? resolveRequestTimeoutMs(path, API_BASE);
  const timeout = window.setTimeout(() => controller.abort(new DOMException("Request timed out", "TimeoutError")), timeoutMs);
  const onOuterAbort = () => controller.abort(options.signal?.reason);
  if (options.signal) {
    if (options.signal.aborted) {
      window.clearTimeout(timeout);
      throw new DOMException("Aborted", "AbortError");
    }
    options.signal.addEventListener("abort", onOuterAbort, { once: true });
  }
  try {
    const headers: Record<string, string> = {};
    if (options.accessToken && options.accessToken.trim()) {
      headers["Authorization"] = `Bearer ${options.accessToken.trim()}`;
    }
    let serialized: string | undefined;
    if (options.method === "POST") {
      headers["Content-Type"] = "application/json";
      serialized = JSON.stringify(options.body ?? {});
    }
    const res = await fetch(`${API_BASE}${path}`, {
      method: options.method ?? "GET",
      headers,
      body: serialized,
      signal: controller.signal,
    });
    let data: (T & { message?: string; error_code?: string }) | null = null;
    try {
      data = (await res.json()) as T & { message?: string; error_code?: string };
    } catch {
      if (!res.ok) {
        throw new Error(`The server returned an unexpected response (HTTP ${res.status}). Please refresh and try again.`);
      }
      throw new Error("The server returned an unreadable response. Please refresh and try again.");
    }
    if (!res.ok) {
      const rawMessage = data?.message ?? "";
      if (/^unknown v2 (get|post) endpoint\.?$/i.test(rawMessage) || rawMessage === "Unknown live endpoint.") {
        throw new Error(
          "This feature is unavailable on the server currently serving this page. Please refresh or switch to the latest preview server.",
        );
      }
      throw new Error(rawMessage || `Request could not be completed (HTTP ${res.status}).`);
    }
    return data;
  } finally {
    window.clearTimeout(timeout);
    if (options.signal) {
      options.signal.removeEventListener("abort", onOuterAbort);
    }
  }
}

export const v2Api = {
  capabilities: (signal?: AbortSignal) =>
    requestJson<CapabilitiesResponse>("/api/v2/capabilities", { signal }),
  scenarios: (signal?: AbortSignal) =>
    requestJson<ScenariosResponse>("/api/v2/scenarios", { signal }),
  analyze: (
    payload: { scenario_id?: string; fixture_id?: string; text?: string; locale: string },
    signal?: AbortSignal,
  ) =>
    requestJson<PlaygroundAnalyzeResponse>("/api/v2/playground/analyze", {
      method: "POST",
      body: payload,
      signal,
    }),
  clarify: (
    payload: AnalysisSelector & {
      analysis_sha256: string;
      choice_id: string;
      confirmed: boolean;
    },
    signal?: AbortSignal,
  ) =>
    requestJson<PlaygroundClarifyResponse>("/api/v2/playground/clarify", {
      method: "POST",
      body: payload,
      signal,
    }),
  verifyReceipt: (receipt: ReceiptEnvelope, signal?: AbortSignal) =>
    requestJson<ReceiptVerifyResponse>("/api/v2/receipt/verify", {
      method: "POST",
      body: { receipt },
      signal,
    }),
  restoreHistory: (receipts: ReceiptEnvelope[], signal?: AbortSignal) =>
    requestJson<HistoryRestoreResponse>("/api/v2/history/restore", {
      method: "POST",
      body: { receipts },
      signal,
    }),
  voiceTranscribe: (
    payload: { locale: string; sample_id?: string; audio_base64?: string },
    signal?: AbortSignal,
  ) =>
    requestJson<VoiceTranscribeResponse>("/api/v2/voice/transcribe", {
      method: "POST",
      body: payload,
      signal,
    }),
  voiceRespond: (
    payload: {
      locale: string;
      sample_id: string;
      transcript_sha256: string;
      choice_id: string;
      confirmed: boolean;
    },
    signal?: AbortSignal,
  ) =>
    requestJson<VoiceRespondResponse>("/api/v2/voice/respond", {
      method: "POST",
      body: payload,
      signal,
    }),
  storyStart: (signal?: AbortSignal) =>
    requestJson<StoryState>("/api/v2/stories/transfer", { signal }),
  storyStep: (
    payload: {
      state: StoryState;
      action: "next" | "back" | "reset" | "choose";
      choice?: DecisionOutcome;
    },
    signal?: AbortSignal,
  ) =>
    requestJson<StoryState>("/api/v2/stories/transfer/step", {
      method: "POST",
      body: payload,
      signal,
    }),
  threshold: (locale: string, threshold: number, signal?: AbortSignal) =>
    requestJson<ThresholdResponse>("/api/v2/lab/threshold", {
      method: "POST",
      body: { locale, threshold },
      signal,
    }),
  temperature: (temperature: number, signal?: AbortSignal) =>
    requestJson<TemperatureResponse>("/api/v2/lab/temperature", {
      method: "POST",
      body: { temperature },
      signal,
    }),
  conformal: (target_coverage: number, signal?: AbortSignal) =>
    requestJson<ConformalResponse>("/api/v2/lab/conformal", {
      method: "POST",
      body: { target_coverage },
      signal,
    }),
  mondrian: (signal?: AbortSignal) =>
    requestJson<MondrianResponse>("/api/v2/lab/mondrian", { signal }),
  riskCoverage: (locale: string, signal?: AbortSignal) =>
    requestJson<RiskCoverageResponse>("/api/v2/lab/risk-coverage", {
      method: "POST",
      body: { locale },
      signal,
    }),
  policies: (scenario_key: string, locale?: string, signal?: AbortSignal) =>
    requestJson<PolicyCompareResponse>("/api/v2/lab/policies", {
      method: "POST",
      body: { scenario_key, locale },
      signal,
    }),
  languages: (signal?: AbortSignal) =>
    requestJson<LanguagesResponse>("/api/v2/languages", { signal }),
  research: (signal?: AbortSignal) =>
    requestJson<ResearchEvidenceResponse>("/api/v2/research/evidence", { signal }),
  liveCapabilities: (signal?: AbortSignal) =>
    requestJson<LiveCapabilitiesResponse>("/api/v2/live/capabilities", { signal }),
  liveAnalyze: (
    payload: {
      text: string;
      locale: string;
      taxonomy_id?: string;
      request_advisory?: boolean;
      consent_live_api: boolean;
    },
    signal?: AbortSignal,
    accessToken?: string,
  ) =>
    requestJson<LivePlaygroundAnalyzeResponse>("/api/v2/live/playground/analyze", {
      method: "POST",
      body: payload,
      signal,
      accessToken,
    }),
  liveClarify: (
    payload: {
      choice_id: string;
      confirmed: boolean;
      analysis_sha256: string;
      locale: string;
      backend_decision: string;
    },
    signal?: AbortSignal,
    accessToken?: string,
  ) =>
    requestJson<{ status: string; note: string; receipt: ReceiptEnvelope }>("/api/v2/live/playground/clarify", {
      method: "POST",
      body: payload,
      signal,
      accessToken,
    }),
  liveVoiceTranscribe: (
    payload: {
      audio_base64: string;
      filename: string;
      content_type: string;
      language_code: string;
      consent_live_api: boolean;
      consent_audio_processing: boolean;
    },
    signal?: AbortSignal,
    accessToken?: string,
  ) =>
    requestJson<LiveVoiceTranscribeResponse>("/api/v2/live/voice/transcribe", {
      method: "POST",
      body: payload,
      signal,
      accessToken,
    }),
  liveVoiceSynthesize: (
    payload: {
      language_code: string;
      outcome: string;
      reason_code?: string;
      top_label?: string | null;
      top_probability?: number | null;
      approved_text?: string;
      consent_live_api: boolean;
    },
    signal?: AbortSignal,
    accessToken?: string,
  ) =>
    requestJson<LiveVoiceSynthesizeResponse>("/api/v2/live/voice/synthesize", {
      method: "POST",
      body: payload,
      signal,
      accessToken,
    }),
  liveDocumentExtract: (
    payload: {
      file_base64: string;
      filename: string;
      content_type: string;
      language: string;
      consent_live_api: boolean;
      consent_document_processing: boolean;
    },
    signal?: AbortSignal,
    accessToken?: string,
  ) =>
    requestJson<LiveDocumentExtractResponse>("/api/v2/live/document/extract", {
      method: "POST",
      body: payload,
      signal,
      accessToken,
    }),
};
