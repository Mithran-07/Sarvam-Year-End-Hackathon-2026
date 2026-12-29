import { availability, canUse } from "../lib/liveAvailability";
import { useCallback, useEffect, useRef, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import { formatPct } from "../lib/labMath";
import { resolvePlaygroundDefaultForLocale } from "../lib/scientificHelpers";
import type {
  AppRoute,
  HistoryEntry,
  LiveCapabilitiesResponse,
  LiveDocumentExtractResponse,
  LivePlaygroundAnalyzeResponse,
  PlaygroundAnalyzeResponse,
  PlaygroundClarifyResponse,
  ReceiptEnvelope,
  ReceiptVerifyResponse,
  ScenariosResponse,
} from "../types/v2";
import { ArrowRightIcon, DecisionPill, ProvenanceBadge, VivekaMark } from "../components/Primitives";

const HISTORY_STORAGE_KEY = "viveka_cp38_receipts_v1";

function loadStoredReceipts(): ReceiptEnvelope[] {
  try {
    const raw = window.sessionStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.slice(0, 20) : [];
  } catch {
    return [];
  }
}

function saveStoredReceipts(receipts: ReceiptEnvelope[]) {
  try {
    window.sessionStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(receipts.slice(0, 20)));
  } catch {
    // ignore storage errors
  }
}

function upsertReceipt(existing: ReceiptEnvelope[], next: ReceiptEnvelope): ReceiptEnvelope[] {
  const key = next.body.original_receipt_sha256 ?? next.sha256;
  const filtered = existing.filter((r) => (r.body.original_receipt_sha256 ?? r.sha256) !== key);
  return [next, ...filtered].slice(0, 20);
}

export function PlaygroundScreen({
  uiLocale,
  onNavigate,
  liveAccessToken: sharedAccessToken,
  onChangeLiveAccessToken,
}: {
  uiLocale: string;
  onNavigate: (r: AppRoute) => void;
  liveAccessToken?: string;
  onChangeLiveAccessToken?: (value: string) => void;
}) {
  const initialDefault = resolvePlaygroundDefaultForLocale(uiLocale);
  const [catalog, setCatalog] = useState<ScenariosResponse | null>(null);
  const [mode, setMode] = useState<"synthetic" | "fixture" | "custom">("synthetic");
  const [selectedScenarioId, setSelectedScenarioId] = useState(initialDefault.scenarioId);
  const [selectedFixtureId, setSelectedFixtureId] = useState("");
  const [inputText, setInputText] = useState(initialDefault.text);
  const [locale, setLocale] = useState<string>(initialDefault.locale);
  const [inputLockedByUser, setInputLockedByUser] = useState(false);

  const [loading, setLoading] = useState(false);
  const [clarifying, setClarifying] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<PlaygroundAnalyzeResponse | null>(null);
  const [clarifyResult, setClarifyResult] = useState<PlaygroundClarifyResponse | null>(null);
  const [selectedChoiceId, setSelectedChoiceId] = useState<string | null>(null);
  const [verifyResult, setVerifyResult] = useState<ReceiptVerifyResponse | null>(null);
  const [historyEntries, setHistoryEntries] = useState<HistoryEntry[]>([]);
  const [showTechDetail, setShowTechDetail] = useState(false);
  const [backendLive, setBackendLive] = useState<"checking" | "online" | "error">("checking");
  const [liveCaps, setLiveCaps] = useState<LiveCapabilitiesResponse | null>(null);
  const [liveCapsState, setLiveCapsState] = useState<"loading" | "ready" | "error">("loading");
  const [engineMode, setEngineMode] = useState<"offline" | "live">("offline");
  const [lastOfflineMode, setLastOfflineMode] = useState<"synthetic" | "fixture" | "custom">("synthetic");
  const [liveConsent, setLiveConsent] = useState(false);
  const [localAccessToken, setLocalAccessToken] = useState("");
  const liveAccessToken = sharedAccessToken ?? localAccessToken;
  const setLiveAccessToken = onChangeLiveAccessToken ?? setLocalAccessToken;
  const [requestAdvisory, setRequestAdvisory] = useState(true);
  const [liveResult, setLiveResult] = useState<LivePlaygroundAnalyzeResponse | null>(null);
  const [liveClarifyNote, setLiveClarifyNote] = useState<string | null>(null);
  const [docPanelOpen, setDocPanelOpen] = useState(false);
  const [docFile, setDocFile] = useState<File | null>(null);
  const [docConsent, setDocConsent] = useState(false);
  const [docExtracting, setDocExtracting] = useState(false);
  const [docResult, setDocResult] = useState<LiveDocumentExtractResponse | null>(null);
  const [docEditedText, setDocEditedText] = useState("");
  const userToggledEngineRef = useRef(false);

  // Monotonic generation + per-request AbortController
  const genRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const copy = getUiCopy(uiLocale);
  const t = copy.playground;

  const invalidateCurrent = useCallback(() => {
    genRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;
    setLoading(false);
    setClarifying(false);
    setVerifying(false);
    setResult(null);
    setClarifyResult(null);
    setSelectedChoiceId(null);
    setVerifyResult(null);
    setLiveResult(null);
    setLiveClarifyNote(null);
    setErrorMsg(null);
  }, []);

  const refreshHistoryFromServer = useCallback(async (receipts: ReceiptEnvelope[]) => {
    if (receipts.length === 0) {
      setHistoryEntries([]);
      return;
    }
    try {
      const restored = await v2Api.restoreHistory(receipts);
      setHistoryEntries(restored.entries);
    } catch {
      // Invalid history fails cleanly as a unit — never keep corrupt entries
      saveStoredReceipts([]);
      setHistoryEntries([]);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    v2Api
      .scenarios(controller.signal)
      .then((res) => {
        setCatalog(res);
        setBackendLive("online");
        if (res.backend_fixtures.length > 0 && !selectedFixtureId) {
          setSelectedFixtureId(res.backend_fixtures[0].fixture_id);
        }
      })
      .catch((err) => {
        if ((err as Error).name === "AbortError") return;
        setBackendLive("error");
        setErrorMsg(err instanceof Error ? err.message : "Could not load offline scenarios.");
      });

    const stored = loadStoredReceipts();
    if (stored.length > 0) void refreshHistoryFromServer(stored);

    v2Api
      .liveCapabilities(controller.signal)
      .then((caps) => {
        setLiveCaps(caps);
        setLiveCapsState("ready");
        if (!userToggledEngineRef.current && canUse(caps, "prism")) {
          setEngineMode("live");
          setMode("custom");
        }
      })
      .catch((err) => {
        if ((err as Error).name === "AbortError") return;
        setLiveCaps(null);
        setLiveCapsState("error");
      });

    return () => controller.abort();
  }, [refreshHistoryFromServer]);

  const activeReceipt = clarifyResult?.receipt ?? result?.receipt ?? null;

  const prismRemaining = liveCaps?.calls_remaining?.prism ?? 0;
  const liveAnalyzeReady = canUse(liveCaps, "prism");
  const liveAdvisoryReady = liveAnalyzeReady && canUse(liveCaps, "sarvam_105b");
  const docReady = canUse(liveCaps, "doc_ai");
  const prismStatus = availability(liveCaps, "prism", liveCapsState);

  const pickScenario = (id: string, userInitiated = true) => {
    const s = catalog?.synthetic_scenarios.find((x) => x.id === id);
    if (!s) return;
    invalidateCurrent();
    if (userInitiated) setInputLockedByUser(true);
    setMode("synthetic");
    setEngineMode("offline");
    userToggledEngineRef.current = true;
    setLastOfflineMode("synthetic");
    setSelectedScenarioId(s.id);
    setInputText(s.native_text);
    setLocale(s.locale);
  };

  const pickFixture = (fid: string) => {
    const f = catalog?.backend_fixtures.find((x) => x.fixture_id === fid);
    if (!f) return;
    invalidateCurrent();
    setInputLockedByUser(true);
    setEngineMode("offline");
    userToggledEngineRef.current = true;
    setMode("fixture");
    setLastOfflineMode("fixture");
    setSelectedFixtureId(f.fixture_id);
    setInputText(f.input_text);
    setLocale(f.language_code);
  };

  const syncInputToUiLocale = useCallback(() => {
    const matched = resolvePlaygroundDefaultForLocale(uiLocale);
    invalidateCurrent();
    setInputLockedByUser(false);
    setMode("synthetic");
    setLastOfflineMode("synthetic");
    setSelectedScenarioId(matched.scenarioId);
    setInputText(matched.text);
    setLocale(matched.locale);
  }, [uiLocale, invalidateCurrent]);

  // If the user switches UI language before picking custom/specific input, keep default text aligned.
  useEffect(() => {
    if (inputLockedByUser) return;
    const matched = resolvePlaygroundDefaultForLocale(uiLocale);
    if (matched.locale !== locale || matched.scenarioId !== selectedScenarioId) {
      setMode("synthetic");
      setLastOfflineMode("synthetic");
      setSelectedScenarioId(matched.scenarioId);
      setInputText(matched.text);
      setLocale(matched.locale);
      setResult(null);
      setClarifyResult(null);
    }
  }, [uiLocale, inputLockedByUser, locale, selectedScenarioId]);

  const handleLocaleChange = (nextLocale: string) => {
    invalidateCurrent();
    setInputLockedByUser(true);
    setLocale(nextLocale);
    // Avoid sending a scenario/fixture paired with a mismatched locale (returns 409)
    if (mode === "synthetic") {
      const matchingScenario = catalog?.synthetic_scenarios.find((s) => s.locale === nextLocale);
      if (matchingScenario) {
        setSelectedScenarioId(matchingScenario.id);
        setInputText(matchingScenario.native_text);
      } else {
        const fallback = resolvePlaygroundDefaultForLocale(nextLocale);
        if (fallback.locale === nextLocale) {
          setSelectedScenarioId(fallback.scenarioId);
          setInputText(fallback.text);
        } else {
          setMode("custom");
        }
      }
    } else if (mode === "fixture") {
      const matchingFixture = catalog?.backend_fixtures.find((f) => f.language_code === nextLocale);
      if (matchingFixture) {
        setSelectedFixtureId(matchingFixture.fixture_id);
        setInputText(matchingFixture.input_text);
      } else {
        setMode("custom");
      }
    }
  };

  const runAnalyze = async () => {
    const myGen = genRef.current + 1;
    genRef.current = myGen;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setLiveResult(null);
    setErrorMsg(null);
    setClarifyResult(null);
    setSelectedChoiceId(null);
    setVerifyResult(null);
    try {
      if (engineMode === "live") {
        try {
          const lres = await v2Api.liveAnalyze(
            {
              text: inputText,
              locale,
              request_advisory: requestAdvisory && liveAdvisoryReady,
              consent_live_api: liveConsent,
            },
            controller.signal,
            liveCaps?.auth_required ? liveAccessToken : undefined,
          );
          if (genRef.current !== myGen) return;
          setLiveResult(lres);
          setResult(null);
        } finally {
          void v2Api.liveCapabilities().then(setLiveCaps).catch(() => setLiveCaps(null));
        }
        return;
      }
      const payload =
        mode === "synthetic"
          ? { scenario_id: selectedScenarioId, locale }
          : mode === "fixture"
            ? { fixture_id: selectedFixtureId, locale }
            : { text: inputText, locale };
      const res = await v2Api.analyze(payload, controller.signal);
      if (genRef.current !== myGen) return;
      setResult(res);
      setBackendLive("online");
      if (res.status === "READY" && res.receipt) {
        const nextReceipts = upsertReceipt(loadStoredReceipts(), res.receipt);
        saveStoredReceipts(nextReceipts);
        void refreshHistoryFromServer(nextReceipts);
      }
    } catch (err) {
      if ((err as Error).name === "AbortError" || genRef.current !== myGen) return;
      setResult(null);
      setErrorMsg(err instanceof Error ? err.message : "Unable to reach the offline backend adapter.");
    } finally {
      if (genRef.current === myGen) {
        setLoading(false);
      }
    }
  };

  const confirmClarification = async (choiceId: string) => {
    if (!result || !result.selector || !result.receipt) return;
    const myGen = genRef.current + 1;
    genRef.current = myGen;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setClarifying(true);
    setErrorMsg(null);
    setVerifyResult(null);
    try {
      const res = await v2Api.clarify(
        {
          ...result.selector,
          analysis_sha256: result.receipt.sha256,
          choice_id: choiceId,
          confirmed: true,
        },
        controller.signal,
      );
      if (genRef.current !== myGen) return;
      setClarifyResult(res);
      setSelectedChoiceId(choiceId);
      if (res.receipt) {
        const nextReceipts = upsertReceipt(loadStoredReceipts(), res.receipt);
        saveStoredReceipts(nextReceipts);
        void refreshHistoryFromServer(nextReceipts);
      }
    } catch (err) {
      if ((err as Error).name === "AbortError" || genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Could not confirm clarification choice.");
    } finally {
      if (genRef.current === myGen) {
        setClarifying(false);
      }
    }
  };

  const handleVerifyReceipt = async (receipt: ReceiptEnvelope) => {
    const myGen = genRef.current;
    setVerifying(true);
    setErrorMsg(null);
    try {
      const res = await v2Api.verifyReceipt(receipt);
      if (genRef.current !== myGen) return;
      setVerifyResult(res);
    } catch (err) {
      if (genRef.current !== myGen) return;
      setVerifyResult(null);
      setErrorMsg(err instanceof Error ? err.message : "Receipt verification failed.");
    } finally {
      if (genRef.current === myGen) setVerifying(false);
    }
  };

  const downloadReceipt = (receipt: ReceiptEnvelope) => {
    const blob = new Blob([JSON.stringify(receipt, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `viveka-receipt-${receipt.sha256.slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const clearHistory = () => {
    saveStoredReceipts([]);
    setHistoryEntries([]);
    setVerifyResult(null);
  };

  const reset = () => {
    invalidateCurrent();
    setShowTechDetail(false);
  };

  return (
    <main className="container page-shell">
      <div style={{ textAlign: "center", maxWidth: 680, margin: "0 auto" }}>
        <VivekaMark size={40} animated />
        <h1 className="page-title" style={{ marginTop: 12 }}>
          {t.heading}
        </h1>
        <p className="page-subtitle" style={{ margin: "0 auto" }}>
          {t.subtitle}
        </p>
        <div
          style={{
            marginTop: 12,
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            padding: "5px 12px",
            borderRadius: 999,
            border: "1px solid var(--rule)",
            background: "var(--panel)",
            fontSize: 12.5,
            color: backendLive === "error" ? "var(--escalate)" : "var(--accept)",
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 99,
              background: backendLive === "error" ? "var(--escalate)" : backendLive === "online" ? "var(--accept)" : "#c27a1a",
            }}
          />
          <span>{engineMode === "live"
            ? "Live Sarvam · No external actions"
            : backendLive === "error" ? t.backendError : t.offlineBanner}</span>
        </div>
      </div>

      {/* Composer */}
      <div className="composer-card">
        {/* Compact Offline / Live Sarvam mode switch */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, paddingBottom: 12, marginBottom: 12, borderBottom: "1px solid var(--rule)" }}>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`chip-btn${engineMode === "offline" ? " active" : ""}`}
              onClick={() => {
                userToggledEngineRef.current = true;
                invalidateCurrent();
                setEngineMode("offline");
                setMode(lastOfflineMode);
              }}
            >
              {t.engineOffline}
            </button>
            <button
              type="button"
              className={`chip-btn${engineMode === "live" ? " active" : ""}`}
              onClick={() => {
                userToggledEngineRef.current = true;
                invalidateCurrent();
                if (engineMode === "offline") setLastOfflineMode(mode);
                setEngineMode("live");
                setMode("custom");
              }}
            >
              {t.engineLive} {liveAnalyzeReady ? `· ${t.engineLiveReady}` : `· ${prismStatus}`}
            </button>
          </div>
          {engineMode === "live" && (
            <span style={{ fontSize: 12.5, color: liveAnalyzeReady ? "var(--accept)" : "var(--clarify)" }}>
              {liveAnalyzeReady
                ? `Calls left: Prism ${prismRemaining} · 105B ${liveCaps?.calls_remaining?.sarvam_105b ?? 0}`
                : prismStatus}
            </span>
          )}
        </div>

        {engineMode === "live" && !liveAnalyzeReady && (
          <div style={{ padding: 14, marginBottom: 14, borderRadius: 12, background: "var(--clarify-bg)", border: "1px solid var(--clarify-border)", fontSize: 13.5, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <strong style={{ display: "block", marginBottom: 2 }}>
                {prismStatus}
              </strong>
              <span style={{ color: "var(--secondary)" }}>
                {liveCaps?.live_mode_enabled
                  ? "Live analysis is paused. Check the allowance or use Offline preview."
                  : "Live requests require an authorized live backend. You can continue using Offline preview."}
              </span>
            </div>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => {
                invalidateCurrent();
                setEngineMode("offline");
                setMode(lastOfflineMode);
              }}
            >
              {t.switchToOffline}
            </button>
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            <button
              type="button"
              className={`chip-btn${mode === "synthetic" ? " active" : ""}`}
              onClick={() => pickScenario(selectedScenarioId)}
            >
              {t.modeSynthetic}
            </button>
            <button
              type="button"
              className={`chip-btn${mode === "fixture" ? " active" : ""}`}
              onClick={() => selectedFixtureId && pickFixture(selectedFixtureId)}
            >
              {t.modeFixture}
            </button>
            <button type="button" className="chip-btn" onClick={() => onNavigate("/voice")}>
              {t.modeVoice}
            </button>
            <button
              type="button"
              className={`chip-btn${docPanelOpen ? " active" : ""}`}
              onClick={() => setDocPanelOpen((v) => !v)}
            >
              Document (PDF / Image)
            </button>
          </div>

          <select
            aria-label={t.inputLanguageLabel}
            className="icon-btn"
            style={{ flexShrink: 0, minHeight: 38, fontSize: 13 }}
            value={locale}
            onChange={(e) => handleLocaleChange(e.target.value)}
          >
            <optgroup label={t.primaryGroupLabel}>
              <option value="ta-IN">தமிழ் · Tamil</option>
              <option value="hi-IN">हिन्दी · Hindi</option>
              <option value="kn-IN">ಕನ್ನಡ · Kannada</option>
              <option value="en-US">English</option>
            </optgroup>
            {engineMode === "live" && liveCaps && liveCaps.exploratory_input_languages.length > 0 && (
              <optgroup label={t.exploratoryGroupLabel}>
                {liveCaps.language_matrix
                  .filter((l) => !l.is_ui_language)
                  .map((l) => (
                    <option key={l.code} value={l.code}>
                      {l.native_name} · {l.name}
                    </option>
                  ))}
              </optgroup>
            )}
          </select>
        </div>

        {docPanelOpen && (
          <div style={{ padding: 14, marginBottom: 14, borderRadius: 12, background: "var(--surface-alt)", border: "1px solid var(--rule)", display: "grid", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <strong style={{ fontSize: 14 }}>Document AI Extraction (PDF up to 2 pages, PNG, JPEG, WebP · max 10 MB)</strong>
              <span className="prov-tag theory">
                {docReady
                  ? `sarvam-vision-v1 · ${liveCaps?.calls_remaining?.doc_ai} left`
                  : availability(liveCaps, "doc_ai", liveCapsState)}
              </span>
            </div>
            {liveCaps?.auth_required && (
              <label>Access code for Document AI
                <input type="password" autoComplete="off" value={liveAccessToken}
                  onChange={(e) => setLiveAccessToken(e.target.value)} />
              </label>
            )}
            <input
              type="file"
              aria-label="Upload PDF or image document"
              accept="application/pdf,image/png,image/jpeg,image/webp"
              disabled={!docReady || docExtracting}
              onChange={(e) => {
                const f = e.target.files?.[0] ?? null;
                setDocConsent(false);
                setDocFile(f);
                setDocResult(null);
                setDocEditedText("");
                setErrorMsg(null);
              }}
            />
            <label style={{ display: "inline-flex", alignItems: "flex-start", gap: 8, fontSize: 12.5, color: "var(--secondary)" }}>
              <input
                type="checkbox"
                checked={docConsent}
                disabled={!docReady}
                onChange={(e) => setDocConsent(e.target.checked)}
              />
              <span>I consent to send this non-sensitive document to Sarvam Document AI (processed in memory only, zero server retention).</span>
            </label>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={
                  !docReady ||
                  (liveCaps?.auth_required && !liveAccessToken.trim()) ||
                  !docFile ||
                  !docConsent ||
                  docExtracting
                }
                onClick={async () => {
                  if (!docFile) return;
                  if (docFile.size > 10 * 1024 * 1024) {
                    setErrorMsg("Document exceeds the 10 MB limit.");
                    return;
                  }
                  setDocExtracting(true);
                  setErrorMsg(null);
                  setDocResult(null);
                  try {
                    const b64 = await new Promise<string>((resolve, reject) => {
                      const reader = new FileReader();
                      reader.onloadend = () => {
                        const s = String(reader.result || "");
                        resolve(s.includes(",") ? s.slice(s.indexOf(",") + 1) : s);
                      };
                      reader.onerror = () => reject(new Error("Could not read selected file."));
                      reader.readAsDataURL(docFile);
                    });
                    const res = await v2Api.liveDocumentExtract(
                      {
                        file_base64: b64,
                        filename: docFile.name,
                        content_type: docFile.type || "application/pdf",
                        language: locale,
                        consent_live_api: docConsent,
                        consent_document_processing: docConsent,
                      },
                      undefined,
                      liveAccessToken.trim() || undefined,
                    );
                    setDocResult(res);
                    setDocEditedText(res.sanitized_text ?? "");
                  } catch (err) {
                    setErrorMsg(err instanceof Error ? err.message : "Document AI extraction failed.");
                  } finally {
                    setDocExtracting(false);
                    v2Api.liveCapabilities().then(setLiveCaps).catch(() => setLiveCaps(null));
                  }
                }}
              >
                {docExtracting ? "Extracting…" : "Extract with Document AI"}
              </button>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setDocPanelOpen(false)}>
                Close
              </button>
            </div>
            {docResult && docResult.status === "EXTRACTED" && (
              <div style={{ display: "grid", gap: 8, paddingTop: 8, borderTop: "1px solid var(--rule)" }}>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center", fontSize: 12.5 }}>
                  <span className="prov-tag synthetic">UNTRUSTED EXTRACT · Review required</span>
                  <span>{docResult.pages_processed} page(s) · est. ₹{docResult.estimated_inr?.toFixed(2)}</span>
                  {docResult.injection_flags && docResult.injection_flags.length > 0 && (
                    <span className="prov-tag unavailable">
                      Injection flags: {docResult.injection_flags.join(", ")}
                    </span>
                  )}
                </div>
                <textarea
                  aria-label="Extracted document text for review"
                  value={docEditedText}
                  onChange={(e) => setDocEditedText(e.target.value)}
                  style={{ width: "100%", minHeight: 90, borderRadius: 10, padding: 10, border: "1px solid var(--rule)", background: "var(--panel)" }}
                />
                {Array.from(docEditedText).length > 2000 && <span>Reduce the text to 2,000 characters before analysis.</span>}
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  style={{ justifySelf: "start" }}
                  disabled={!docEditedText.trim() || Array.from(docEditedText).length > 2000}
                  onClick={() => {
                    invalidateCurrent();
                    setEngineMode("live");
                    setMode("custom");
                    setInputLockedByUser(true);
                    setInputText(docEditedText);
                    setDocPanelOpen(false);
                  }}
                >
                  Load confirmed text into Playground →
                </button>
              </div>
            )}
          </div>
        )}

        <label htmlFor="playground-input" className="sr-only">
          Request text to analyze
        </label>
        <textarea
          id="playground-input"
          className="composer-textarea"
          value={inputText}
          onChange={(e) => {
            invalidateCurrent();
            setInputLockedByUser(true);
            setInputText(e.target.value);
            setMode("custom");
          }}
          placeholder={t.placeholder}
        />

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginTop: 14 }}>
          {engineMode === "live" ? (
            <div style={{ display: "grid", gap: 6, fontSize: 13, color: "var(--secondary)" }}>
              {liveCaps?.auth_required && !docPanelOpen && (
                <label style={{ display: "grid", gap: 4, maxWidth: 320 }}>
                  <span>Access code (required for live calls)</span>
                  <input
                    type="password"
                    autoComplete="off"
                    value={liveAccessToken}
                    onChange={(e) => setLiveAccessToken(e.target.value)}
                    placeholder="Enter access code"
                    style={{
                      padding: "6px 10px",
                      borderRadius: 8,
                      border: "1px solid var(--rule)",
                      background: "var(--panel)",
                      color: "var(--ink)",
                      fontSize: 13,
                    }}
                  />
                </label>
              )}
              <label style={{ display: "inline-flex", alignItems: "center", gap: 8, cursor: liveAnalyzeReady ? "pointer" : "not-allowed", opacity: liveAnalyzeReady ? 1 : 0.7 }}>
                <input
                  type="checkbox"
                  checked={liveConsent}
                  disabled={!liveAnalyzeReady}
                  onChange={(e) => setLiveConsent(e.target.checked)}
                />
                <span>{t.liveConsentText}</span>
              </label>
              <label style={{ display: "inline-flex", alignItems: "center", gap: 8, cursor: liveAdvisoryReady ? "pointer" : "not-allowed", opacity: liveAdvisoryReady ? 1 : 0.7 }}>
                <input
                  type="checkbox"
                  checked={requestAdvisory && liveAdvisoryReady}
                  disabled={!liveAdvisoryReady}
                  onChange={(e) => setRequestAdvisory(e.target.checked)}
                />
                <span>{t.liveAdvisoryText}</span>
              </label>
            </div>
          ) : (
            <span style={{ fontSize: 13, color: "var(--secondary)", display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <span>
                {mode === "synthetic" && t.helperSynthetic}
                {mode === "fixture" && t.helperFixture}
                {mode === "custom" && t.helperCustom}
              </span>
              {locale !== uiLocale && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ color: "var(--accept)", minHeight: 28, padding: "0 8px", fontSize: 12.5 }}
                  onClick={syncInputToUiLocale}
                >
                  {t.syncInputToUi}
                </button>
              )}
            </span>
          )}
          <div style={{ display: "flex", gap: 8 }}>
            {(result || clarifyResult || liveResult) && (
              <button type="button" className="btn btn-outline btn-sm" onClick={reset}>
                {t.reset}
              </button>
            )}
            <button
              type="button"
              className="btn btn-primary"
              disabled={
                loading ||
                clarifying ||
                !inputText.trim() ||
                (engineMode === "live" &&
                  (!liveAnalyzeReady || !liveConsent || (Boolean(liveCaps?.auth_required) && !liveAccessToken.trim())))
              }
              onClick={runAnalyze}
            >
              {loading ? t.analyzing : engineMode === "live" ? t.analyzeLive : t.analyze} <ArrowRightIcon size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Curated scenarios */}
      <div style={{ textAlign: "center", marginTop: 28 }}>
        <p className="eyebrow" style={{ justifyContent: "center", color: "var(--secondary)" }}>
          {t.tryAnother}
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8, marginTop: 12 }}>
          {(catalog?.synthetic_scenarios ?? []).map((s) => (
            <button
              key={s.id}
              type="button"
              className={`chip-btn${mode === "synthetic" && selectedScenarioId === s.id ? " active" : ""}`}
              onClick={() => pickScenario(s.id)}
            >
              {s.title}
            </button>
          ))}
        </div>

        {(catalog?.backend_fixtures.length ?? 0) > 0 && (
          <div style={{ marginTop: 16 }}>
            <p style={{ fontSize: 12.5, color: "var(--secondary)", margin: "0 0 8px" }}>
              {t.fixturesHeading} ({catalog!.backend_fixtures.length})
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8 }}>
              {catalog!.backend_fixtures.slice(0, 6).map((f) => (
                <button
                  key={f.fixture_id}
                  type="button"
                  className={`chip-btn${mode === "fixture" && selectedFixtureId === f.fixture_id ? " active" : ""}`}
                  onClick={() => pickFixture(f.fixture_id)}
                >
                  [{f.language_code}] {f.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Error state */}
      {errorMsg && (
        <div className="card" style={{ maxWidth: 820, margin: "24px auto 0", borderColor: "var(--escalate-border)", background: "var(--escalate-bg)" }} role="alert">
          <strong style={{ color: "var(--escalate)" }}>{t.backendError}</strong>
          <p style={{ margin: "6px 0 12px", fontSize: 14.5 }}>{errorMsg}</p>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button type="button" className="btn btn-outline btn-sm" onClick={runAnalyze}>
              {t.retry}
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={syncInputToUiLocale}>
              {t.resetToSynthetic}
            </button>
          </div>
        </div>
      )}

      {/* Unavailable custom text */}
      {liveResult && liveResult.status === "READY" && (
        <div style={{ maxWidth: 1080, margin: "32px auto 0", display: "grid", gap: 20 }}>
          <div className="card">
            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              <span className="prov-tag synthetic">
                {liveResult.is_live ? "LIVE SARVAM API · Uncertified" : "Mock live transport (test)"}
              </span>
              {liveResult.primary_decision && <DecisionPill outcome={liveResult.primary_decision} label={copy.decisions[liveResult.primary_decision]} />}
              {liveResult.backend_decision && <span className="prov-tag fixture">Decision: {liveResult.backend_decision}</span>}
              <span className="prov-tag theory">No silent fallback</span>
            </div>
            <h2 style={{ margin: "12px 0 4px", fontSize: 26 }}>
              Top candidate: {liveResult.top_intent} ({formatPct(liveResult.raw_top_probability)})
            </h2>
            <p style={{ margin: 0, color: "var(--secondary)", fontSize: 13.5 }}>
              Model: <code>{liveResult.model_revision}</code> · Latency: {liveResult.latency_s ?? "—"}s · Calibrated: Unavailable
            </p>
            <div style={{ marginTop: 18, display: "grid", gap: 10 }}>
              {liveResult.candidates.map((c, idx) => (
                <div key={c.id}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14, marginBottom: 4 }}>
                    <strong>{c.label}</strong>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{formatPct(c.probability, 1)}</span>
                  </div>
                  <div className="prob-bar-track">
                    <div className="prob-bar-fill" style={{ width: `${Math.max(2, c.probability * 100)}%`, background: idx === 0 ? "var(--palette-emerald)" : "var(--palette-slate)" }} />
                  </div>
                </div>
              ))}
            </div>
            {liveResult.advisory_explanation && (
              <div style={{ marginTop: 18, padding: 14, borderRadius: 12, background: "var(--surface-alt)", fontSize: 14 }}>
                <strong>Sarvam 105B advisory explanation (never overrides verdict)</strong>
                <p style={{ margin: "6px 0 4px" }}>{liveResult.advisory_explanation.text}</p>
                <small style={{ color: "var(--secondary)" }}>
                  est. ₹{liveResult.advisory_explanation.estimated_inr.toFixed(5)} · bound outcome: {liveResult.advisory_explanation.bound_outcome}
                </small>
              </div>
            )}
            {liveResult.advisory_error && (
              <p style={{ margin: "12px 0 0", fontSize: 13, color: "var(--clarify)" }}>{liveResult.advisory_error}</p>
            )}
          </div>

          {liveResult.clarification_question && liveResult.clarification_options && liveResult.receipt && (
            <div className="card">
              <strong style={{ display: "block", fontSize: 17, marginBottom: 10 }}>{liveResult.clarification_question}</strong>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {liveResult.clarification_options.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    className={`chip-btn${selectedChoiceId === opt.id ? " active" : ""}`}
                    onClick={() => setSelectedChoiceId(opt.id)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              {selectedChoiceId && !liveClarifyNote && (
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  style={{ marginTop: 12 }}
                  disabled={clarifying}
                  onClick={async () => {
                    if (!liveResult.receipt) return;
                    setClarifying(true);
                    setErrorMsg(null);
                    try {
                      const res = await v2Api.liveClarify(
                        {
                          choice_id: selectedChoiceId,
                          confirmed: true,
                          analysis_sha256: liveResult.receipt.sha256,
                          locale: liveResult.locale,
                          backend_decision: liveResult.backend_decision ?? "REVIEW",
                        },
                        undefined,
                        liveCaps?.auth_required ? liveAccessToken : undefined,
                      );
                      setLiveClarifyNote(res.note);
                    } catch (err) {
                      setErrorMsg(err instanceof Error ? err.message : "Could not confirm clarification choice.");
                    } finally {
                      setClarifying(false);
                    }
                  }}
                >
                  {clarifying ? "Confirming…" : "Confirm choice"} <ArrowRightIcon size={14} />
                </button>
              )}
              {liveClarifyNote && (
                <p style={{ margin: "12px 0 0", fontSize: 13.5, color: "var(--accept)" }}>{liveClarifyNote}</p>
              )}
            </div>
          )}
        </div>
      )}

      {result && result.status === "UNAVAILABLE" && (
        <div className="card" style={{ maxWidth: 820, margin: "24px auto 0", borderColor: "var(--clarify-border)" }} role="status">
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <ProvenanceBadge tag="UNAVAILABLE" />
            <strong>{t.unavailableTitle}</strong>
          </div>
          <p style={{ margin: "10px 0 14px", color: "var(--secondary)", fontSize: 14.5 }}>{result.message}</p>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => pickScenario("transfer-ta")}>
              Load synthetic ₹10,000 example
            </button>
            {catalog?.backend_fixtures[0] && (
              <button type="button" className="btn btn-outline btn-sm" onClick={() => pickFixture(catalog.backend_fixtures[0].fixture_id)}>
                Load offline backend fixture
              </button>
            )}
          </div>
        </div>
      )}

      {/* Analysis Result */}
      {result && result.status === "READY" && (
        <div style={{ maxWidth: 1080, margin: "32px auto 0", display: "grid", gap: 20 }}>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
              <div>
                <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                  <ProvenanceBadge tag={result.provenance} />
                  {result.primary_decision && <DecisionPill outcome={result.primary_decision} label={copy.decisions[result.primary_decision]} />}
                  {result.backend_decision && (
                    <span className="prov-tag fixture">Backend decision: {result.backend_decision}</span>
                  )}
                </div>
                <h2 style={{ margin: "12px 0 4px", fontSize: 26, letterSpacing: "-0.025em" }}>
                  {t.topCandidate}: {result.top_intent} ({formatPct(result.raw_top_probability)})
                </h2>
                <p style={{ margin: 0, color: "var(--secondary)", fontSize: 14.5 }}>{result.context_note}</p>
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                aria-expanded={showTechDetail}
                onClick={() => setShowTechDetail((v) => !v)}
              >
                {showTechDetail ? t.hideDetail : t.techDetail}
              </button>
            </div>

            <div style={{ marginTop: 22, display: "grid", gap: 12 }}>
              {result.candidates.map((c, idx) => (
                <div key={c.id}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14, marginBottom: 4 }}>
                    <strong>{c.label}</strong>
                    <span style={{ fontFamily: "var(--font-mono)" }}>{formatPct(c.probability, 1)}</span>
                  </div>
                  <div className="prob-bar-track">
                    <div
                      className="prob-bar-fill"
                      style={{
                        width: `${Math.max(2, c.probability * 100)}%`,
                        background: idx === 0 ? "var(--palette-emerald)" : "var(--palette-slate)",
                      }}
                    />
                  </div>
                  <small style={{ color: "var(--secondary)", fontSize: 12.5 }}>{c.description}</small>
                </div>
              ))}
            </div>

            {showTechDetail && (
              <div style={{ marginTop: 20, padding: 16, borderRadius: "var(--radius-card)", background: "var(--surface-alt)", fontSize: 13.5 }}>
                <strong>Technical metadata</strong>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 10, marginTop: 10 }}>
                  <div><small style={{ color: "var(--secondary)" }}>Model / source</small><div>{result.model_revision}</div></div>
                  <div><small style={{ color: "var(--secondary)" }}>Prediction ID</small><div style={{ fontFamily: "var(--font-mono)" }}>{result.prediction_id}</div></div>
                  <div><small style={{ color: "var(--secondary)" }}>Calibrated scores</small><div>{result.calibrated_available ? "Available" : "Unavailable"}</div></div>
                  <div><small style={{ color: "var(--secondary)" }}>External action taken</small><div>{result.external_action_taken ? "Yes" : "No (blocked)"}</div></div>
                </div>
                {result.reason_codes && result.reason_codes.length > 0 && (
                  <ul style={{ margin: "12px 0 0", paddingLeft: 18, display: "grid", gap: 4 }}>
                    {result.reason_codes.map((rc) => (
                      <li key={rc.code}><code>{rc.code}</code> — {rc.explanation}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>

          {/* Clarification turn wired to POST /api/v2/playground/clarify */}
          {result.clarification_question && result.clarification_options && (
            <div className="card">
              <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <DecisionPill outcome="Clarify" label={copy.decisions.Clarify} />
                <strong>{t.clarificationHeading}</strong>
              </div>
              <p style={{ margin: "10px 0 14px", fontSize: 18, fontWeight: 600 }}>{result.clarification_question}</p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
                {result.clarification_options.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={clarifying}
                    className={`chip-btn${selectedChoiceId === opt.id ? " active" : ""}`}
                    onClick={() => setSelectedChoiceId(opt.id)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              {selectedChoiceId && !clarifyResult && (
                <div style={{ marginTop: 14, display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={clarifying}
                    onClick={() => confirmClarification(selectedChoiceId)}
                  >
                    {clarifying ? t.confirming : t.confirmChoice} <ArrowRightIcon size={14} />
                  </button>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSelectedChoiceId(null)}>
                    {t.changeSelection}
                  </button>
                </div>
              )}
              {clarifyResult && clarifyResult.status === "RESOLVED" && (
                <div style={{ marginTop: 14, padding: 14, borderRadius: 12, background: "var(--accept-bg)", border: "1px solid var(--accept-border)", fontSize: 14 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                    <strong>Resolved via backend: {clarifyResult.choice?.label}</strong>
                    <span className="prov-tag fixture">
                      Preserved decision: {clarifyResult.backend_decision ?? clarifyResult.primary_decision ?? "Unavailable"}
                    </span>
                  </div>
                  <p style={{ margin: "6px 0 0", color: "var(--secondary)" }}>
                    {clarifyResult.choice?.outcome_hint} Clarifying records meaning only — it never promotes REVIEW to ACCEPT or contacts an external service.
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Unsigned Offline Receipt & Verify Card */}
          {activeReceipt && (
            <div className="card" style={{ display: "grid", gap: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
                <div>
                  <strong style={{ fontSize: 16 }}>{t.receiptHeading} (<code>{activeReceipt.body.schema}</code>)</strong>
                  <div style={{ fontSize: 12.5, fontFamily: "var(--font-mono)", color: "var(--secondary)", marginTop: 4 }}>
                    SHA-256: {activeReceipt.sha256.slice(0, 24)}… · stage: {activeReceipt.body.stage} · {activeReceipt.trust}
                  </div>
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={verifying}
                    onClick={() => handleVerifyReceipt(activeReceipt)}
                  >
                    {verifying ? t.verifying : t.verifyReceipt}
                  </button>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => downloadReceipt(activeReceipt)}>
                    {t.downloadJson}
                  </button>
                </div>
              </div>
              {verifyResult && (
                <div style={{ padding: 10, borderRadius: 10, background: "var(--surface-alt)", fontSize: 13.5, display: "flex", gap: 12, flexWrap: "wrap" }}>
                  <strong style={{ color: verifyResult.valid ? "var(--accept)" : "var(--escalate)" }}>
                    {verifyResult.valid ? "Canonical replay verified" : "Invalid receipt"}
                  </strong>
                  <span>trust: <code>{verifyResult.trust}</code></span>
                  <span>provider_authenticated: <code>{String(verifyResult.provider_authenticated)}</code></span>
                </div>
              )}
            </div>
          )}

          {/* Independent 3-policy panel */}
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10, flexWrap: "wrap" }}>
              <h3 style={{ margin: 0, fontSize: 20 }}>{t.policyHeading}</h3>
              <span style={{ fontSize: 13, color: "var(--secondary)" }}>{t.policyIndependentNote}</span>
            </div>
            <div className="policy-grid">
              {result.policies.map((p) => (
                <div key={p.policy_id} className="card" style={{ padding: 18 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                    <strong style={{ fontSize: 15 }}>{p.name}</strong>
                    <DecisionPill outcome={p.outcome} label={copy.decisions[p.outcome]} />
                  </div>
                  <p style={{ margin: "10px 0 8px", fontSize: 13.5, color: "var(--secondary)" }}>{p.reason}</p>
                  <small style={{ color: "var(--secondary)", fontSize: 12 }}>{p.applicability}</small>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Session Receipt History (/api/v2/history/restore — sessionStorage only) */}
      {historyEntries.length > 0 && (
        <section className="card" style={{ maxWidth: 1080, margin: "28px auto 0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 }}>
            <div>
              <strong style={{ fontSize: 16 }}>{t.historyHeading} ({historyEntries.length})</strong>
              <p style={{ margin: "2px 0 0", fontSize: 12.5, color: "var(--secondary)" }}>
                {t.historySub}
              </p>
            </div>
            <button type="button" className="btn btn-outline btn-sm" onClick={clearHistory}>
              {t.clearHistory}
            </button>
          </div>
          <div style={{ display: "grid", gap: 8 }}>
            {historyEntries.map((entry) => (
              <div
                key={entry.receipt.sha256}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 10,
                  padding: "10px 14px",
                  borderRadius: 10,
                  background: "var(--surface-alt)",
                  fontSize: 13.5,
                }}
              >
                <div>
                  <strong>{entry.receipt.body.top_intent ?? "Analysis"}</strong>
                  {" · "}
                  <span style={{ color: "var(--secondary)" }}>
                    {entry.selector.scenario_id ?? entry.selector.fixture_id} ({entry.selector.locale})
                  </span>
                  {entry.receipt.body.choice_label && (
                    <span style={{ color: "var(--accept)", marginLeft: 8 }}>→ {entry.receipt.body.choice_label}</span>
                  )}
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span className="prov-tag fixture">{entry.stage}</span>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => handleVerifyReceipt(entry.receipt)}>
                    {t.verify}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
