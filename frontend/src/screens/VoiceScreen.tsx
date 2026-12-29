import { availability, canUse } from "../lib/liveAvailability";
import { useEffect, useRef, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import type {
  AppRoute,
  LiveCapabilitiesResponse,
  LivePlaygroundAnalyzeResponse,
  LiveVoiceSynthesizeResponse,
  LiveVoiceTranscribeResponse,
  VoiceRespondResponse,
  VoiceTranscribeResponse,
} from "../types/v2";
import { ArrowRightIcon, ProvenanceBadge } from "../components/Primitives";

const UI_VOICE_LOCALES = [
  { code: "ta-IN", label: "தமிழ் · Tamil" },
  { code: "hi-IN", label: "हिन्दी · Hindi" },
  { code: "kn-IN", label: "ಕನ್ನಡ · Kannada" },
  { code: "en-US", label: "English" },
];

export function VoiceScreen({
  uiLocale = "en-US",
  onNavigate,
  liveAccessToken: sharedAccessToken,
  onChangeLiveAccessToken,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
  liveAccessToken?: string;
  onChangeLiveAccessToken?: (value: string) => void;
}) {
  const t = getUiCopy(uiLocale).voice;
  const [voiceMode, setVoiceMode] = useState<"offline" | "live">("offline");
  const [locale, setLocale] = useState(() => {
    try {
      const requested = window.sessionStorage.getItem("viveka_voice_locale");
      if (requested && ["ta-IN", "hi-IN", "kn-IN", "en-US"].includes(requested)) {
        window.sessionStorage.removeItem("viveka_voice_locale");
        return requested;
      }
    } catch {
      // ignore storage errors
    }
    return ["ta-IN", "hi-IN", "kn-IN", "en-US"].includes(uiLocale) ? uiLocale : "ta-IN";
  });
  const [liveCaps, setLiveCaps] = useState<LiveCapabilitiesResponse | null>(null);
  const [liveCapsState, setLiveCapsState] = useState<"loading" | "ready" | "error">("loading");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Offline voice preview state
  const [preview, setPreview] = useState<VoiceTranscribeResponse | null>(null);
  const [selectedChoice, setSelectedChoice] = useState<string | null>(null);
  const [response, setResponse] = useState<VoiceRespondResponse | null>(null);

  // Live voice pipeline state
  const [consentAudio, setConsentAudio] = useState(false);
  const [localAccessToken, setLocalAccessToken] = useState("");
  const liveAccessToken = sharedAccessToken ?? localAccessToken;
  const setLiveAccessToken = onChangeLiveAccessToken ?? setLocalAccessToken;
  const [recording, setRecording] = useState(false);
  const [recordSec, setRecordSec] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [liveStt, setLiveStt] = useState<LiveVoiceTranscribeResponse | null>(null);
  const [confirmedTranscript, setConfirmedTranscript] = useState("");
  const [liveIntent, setLiveIntent] = useState<LivePlaygroundAnalyzeResponse | null>(null);
  const [liveAudio, setLiveAudio] = useState<LiveVoiceSynthesizeResponse | null>(null);

  const genRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);
  const mediaRecRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    v2Api
      .liveCapabilities()
      .then((caps) => {
        setLiveCaps(caps);
        setLiveCapsState("ready");
      })
      .catch(() => {
        setLiveCaps(null);
        setLiveCapsState("error");
      });
    return () => {
      abortRef.current?.abort();
      if (timerRef.current) window.clearInterval(timerRef.current);
      mediaRecRef.current?.stream.getTracks().forEach((tr) => tr.stop());
    };
  }, []);

  useEffect(() => {
    genRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (mediaRecRef.current && mediaRecRef.current.state !== "inactive") {
      mediaRecRef.current.stop();
    }
    mediaRecRef.current?.stream.getTracks().forEach((tr) => tr.stop());
    setRecording(false);
    setLoading(false);
    setPreview(null);
    setSelectedChoice(null);
    setResponse(null);
    setAudioBlob(null);
    setLiveStt(null);
    setLiveIntent(null);
    setLiveAudio(null);
    setConfirmedTranscript("");
    setErrorMsg(null);
  }, [locale, voiceMode]);

  const saarasRemaining = liveCaps?.calls_remaining?.saaras ?? 0;
  const prismRemaining = liveCaps?.calls_remaining?.prism ?? 0;
  const bulbulRemaining = liveCaps?.calls_remaining?.bulbul ?? 0;
  const liveVoiceReady = canUse(liveCaps, "saaras");
  const liveAnalyzeReady = canUse(liveCaps, "prism");
  const liveTtsReady = canUse(liveCaps, "bulbul");
  const voiceStatus = availability(liveCaps, "saaras", liveCapsState);

  const blobToBase64 = (blob: Blob): Promise<string> =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const res = String(reader.result || "");
        const comma = res.indexOf(",");
        resolve(comma >= 0 ? res.slice(comma + 1) : res);
      };
      reader.onerror = () => reject(new Error("Could not encode recorded audio."));
      reader.readAsDataURL(blob);
    });

  const startRecording = async () => {
    setErrorMsg(null);
    setAudioBlob(null);
    setLiveStt(null);
    setLiveIntent(null);
    setLiveAudio(null);
    if (!window.isSecureContext) {
      setErrorMsg("Microphone capture requires HTTPS (or localhost). Open this page over HTTPS or use the text Playground.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setErrorMsg("Browser microphone recording is unavailable in this environment.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const preferredMime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((m) =>
        typeof MediaRecorder.isTypeSupported === "function" ? MediaRecorder.isTypeSupported(m) : false,
      );
      const rec = preferredMime ? new MediaRecorder(stream, { mimeType: preferredMime }) : new MediaRecorder(stream);
      chunksRef.current = [];
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      rec.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        if (timerRef.current) window.clearInterval(timerRef.current);
        setRecording(false);
        const blob = new Blob(chunksRef.current, { type: rec.mimeType || preferredMime || "audio/webm" });
        if (blob.size > 0) setAudioBlob(blob);
      };
      mediaRecRef.current = rec;
      rec.start();
      setRecording(true);
      setRecordSec(0);
      timerRef.current = window.setInterval(() => {
        setRecordSec((s) => {
          if (s >= 29) {
            rec.stop();
            return 30;
          }
          return s + 1;
        });
      }, 1000);
    } catch {
      setErrorMsg("Microphone permission denied or unavailable. Switch to text Playground anytime.");
    }
  };

  const stopRecording = () => {
    if (mediaRecRef.current && mediaRecRef.current.state !== "inactive") {
      mediaRecRef.current.stop();
    }
  };

  const runLiveTranscribe = async () => {
    if (!audioBlob) return;
    const myGen = ++genRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setErrorMsg(null);
    setLiveStt(null);
    setLiveIntent(null);
    setLiveAudio(null);
    try {
      const b64 = await blobToBase64(audioBlob);
      const mime = audioBlob.type || "audio/webm";
      const ext = mime.includes("mp4") ? "mp4" : mime.includes("wav") ? "wav" : "webm";
      const res = await v2Api.liveVoiceTranscribe(
        {
          audio_base64: b64,
          filename: `recording.${ext}`,
          content_type: mime.split(";", 1)[0],
          language_code: locale,
          consent_live_api: consentAudio,
          consent_audio_processing: consentAudio,
        },
        controller.signal,
        liveCaps?.auth_required ? liveAccessToken : undefined,
      );
      if (genRef.current !== myGen) return;
      setLiveStt(res);
      setConfirmedTranscript(res.transcript ?? "");
    } catch (err) {
      if ((err as Error).name === "AbortError" || genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Live Saaras transcription failed.");
    } finally {
      void v2Api.liveCapabilities().then(setLiveCaps).catch(() => setLiveCaps(null));
      if (genRef.current === myGen) setLoading(false);
    }
  };

  const runLiveAnalyze = async () => {
    if (!confirmedTranscript.trim()) return;
    const myGen = ++genRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setErrorMsg(null);
    setLiveIntent(null);
    setLiveAudio(null);
    try {
      const res = await v2Api.liveAnalyze(
        {
          text: confirmedTranscript.trim(),
          locale,
          request_advisory: canUse(liveCaps, "sarvam_105b"),
          consent_live_api: consentAudio,
        },
        controller.signal,
        liveCaps?.auth_required ? liveAccessToken : undefined,
      );
      if (genRef.current !== myGen) return;
      setLiveIntent(res);
    } catch (err) {
      if ((err as Error).name === "AbortError" || genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Live Prism intent analysis failed.");
    } finally {
      void v2Api.liveCapabilities().then(setLiveCaps).catch(() => setLiveCaps(null));
      if (genRef.current === myGen) setLoading(false);
    }
  };

  const runLiveSynthesize = async () => {
    if (!liveIntent) return;
    const myGen = ++genRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    setErrorMsg(null);
    setLiveAudio(null);
    try {
      const res = await v2Api.liveVoiceSynthesize(
        {
          language_code: locale,
          outcome: liveIntent.backend_decision ?? "REVIEW",
          reason_code: liveIntent.reason_codes?.[0]?.code,
          top_label: liveIntent.top_intent_id ?? null,
          top_probability: liveIntent.raw_top_probability,
          consent_live_api: consentAudio,
        },
        controller.signal,
        liveCaps?.auth_required ? liveAccessToken : undefined,
      );
      if (genRef.current !== myGen) return;
      setLiveAudio(res);
    } catch (err) {
      if ((err as Error).name === "AbortError" || genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Live Bulbul speech synthesis failed.");
    } finally {
      void v2Api.liveCapabilities().then(setLiveCaps).catch(() => setLiveCaps(null));
      if (genRef.current === myGen) setLoading(false);
    }
  };

  // Offline voice preview handlers
  const loadSample = async () => {
    const myGen = ++genRef.current;
    setLoading(true);
    setErrorMsg(null);
    setSelectedChoice(null);
    setResponse(null);
    try {
      const res = await v2Api.voiceTranscribe({ locale, sample_id: "transfer" });
      if (genRef.current !== myGen) return;
      setPreview(res);
    } catch (err) {
      if (genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Could not load voice sample preview.");
    } finally {
      if (genRef.current === myGen) setLoading(false);
    }
  };

  const testRawAudioRejected = async () => {
    const myGen = ++genRef.current;
    setLoading(true);
    setErrorMsg(null);
    setSelectedChoice(null);
    setResponse(null);
    try {
      const res = await v2Api.voiceTranscribe({ locale, audio_base64: "c2FtcGxl" });
      if (genRef.current !== myGen) return;
      setPreview(res);
    } catch (err) {
      if (genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Audio check failed.");
    } finally {
      if (genRef.current === myGen) setLoading(false);
    }
  };

  const confirmChoice = async () => {
    if (!preview?.transcript_sha256 || !selectedChoice) return;
    const myGen = ++genRef.current;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await v2Api.voiceRespond({
        locale,
        sample_id: preview.sample_id ?? "transfer",
        transcript_sha256: preview.transcript_sha256,
        choice_id: selectedChoice,
        confirmed: true,
      });
      if (genRef.current !== myGen) return;
      setResponse(res);
    } catch (err) {
      if (genRef.current !== myGen) return;
      setErrorMsg(err instanceof Error ? err.message : "Could not confirm scripted response.");
    } finally {
      if (genRef.current === myGen) setLoading(false);
    }
  };

  const resetAll = () => {
    genRef.current += 1;
    abortRef.current?.abort();
    abortRef.current = null;
    setPreview(null);
    setSelectedChoice(null);
    setResponse(null);
    setAudioBlob(null);
    setLiveStt(null);
    setLiveIntent(null);
    setLiveAudio(null);
    setConfirmedTranscript("");
    setErrorMsg(null);
  };

  return (
    <main className="container page-shell">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 18 }}>
        <div>
          <h1 className="page-title" style={{ margin: 0 }}>{t.heading}</h1>
          <p className="page-subtitle">
            {voiceMode === "offline" ? t.subtitleOffline : t.subtitleLive}
          </p>
        </div>
        <select aria-label="Voice sample language" className="icon-btn" value={locale} onChange={(e) => setLocale(e.target.value)}>
          <optgroup label="Primary (UI + Speech)">
            {UI_VOICE_LOCALES.map((l) => (
              <option key={l.code} value={l.code}>{l.label}</option>
            ))}
          </optgroup>
          {voiceMode === "live" && liveCaps && (
            <optgroup label="Exploratory Indian languages (live API)">
              {liveCaps.language_matrix
                .filter((l) => !l.is_ui_language && l.saaras_stt_supported && l.bulbul_tts_supported)
                .map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.native_name} · {l.name}
                  </option>
                ))}
            </optgroup>
          )}
        </select>
      </div>

      {/* Mode Switch */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 18 }}>
        <button type="button" className={`chip-btn${voiceMode === "offline" ? " active" : ""}`} onClick={() => setVoiceMode("offline")}>
          {t.modeOffline}
        </button>
        <button type="button" className={`chip-btn${voiceMode === "live" ? " active" : ""}`} onClick={() => setVoiceMode("live")}>
          {t.modeLive} {liveVoiceReady ? `· ${t.modeLiveReady}` : `· ${voiceStatus}`}
        </button>
      </div>

      <div className="two-col">
        {voiceMode === "offline" ? (
          <div className="stage-card" style={{ paddingBlock: 40 }}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "center", marginBottom: 14 }}>
              <ProvenanceBadge tag="SYNTHETIC_DEMONSTRATION" label="Scripted sample · No mic capture" />
              <ProvenanceBadge tag="UNAVAILABLE" label={t.disabledBadge} />
            </div>

            {!preview && (
              <div style={{ textAlign: "center", paddingBlock: 24 }}>
                <h2 style={{ margin: "0 0 12px", fontSize: 28 }}>{t.previewHeading}</h2>
                <p style={{ margin: "0 auto 24px", maxWidth: 460, color: "#c9d7de", fontSize: 15 }}>
                  {t.previewBody}
                </p>
                <div style={{ display: "flex", justifyContent: "center", gap: 10, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-primary" disabled={loading} onClick={loadSample}>
                    {loading ? "Loading…" : t.startPreview}
                  </button>
                  <button type="button" className="showcase-ctrl-btn" disabled={loading} onClick={testRawAudioRejected}>
                    {t.verifyAudioBlocked}
                  </button>
                </div>
              </div>
            )}

            {preview && preview.status === "UNAVAILABLE" && (
              <div style={{ textAlign: "center", paddingBlock: 20 }}>
                <span className="eyebrow" style={{ color: "#f08f86", justifyContent: "center" }}>AUDIO DISABLED</span>
                <h2 style={{ margin: "10px 0 10px", fontSize: 26 }}>Live audio transcription unavailable</h2>
                <p style={{ margin: "0 auto 22px", maxWidth: 460, color: "#d7e3e8", fontSize: 15 }}>{preview.message}</p>
                <div style={{ display: "flex", justifyContent: "center", gap: 10, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-primary" onClick={loadSample}>{t.useScriptedSample}</button>
                  <button type="button" className="btn btn-dark" onClick={() => onNavigate("/playground")}>
                    {t.switchToText} <ArrowRightIcon size={14} />
                  </button>
                </div>
              </div>
            )}

            {preview && preview.status === "TRANSCRIPT_READY" && (
              <div style={{ display: "grid", gap: 18 }}>
                <div>
                  <span className="eyebrow" style={{ color: "#83ebd1" }}>SCRIPTED TRANSCRIPT · No audio captured</span>
                  <p style={{ margin: "8px 0 4px", fontSize: 26, fontWeight: 600 }}>{preview.transcript}</p>
                  <small style={{ color: "#8ca0ae", fontFamily: "var(--font-mono)" }}>Verification digest: {preview.transcript_sha256?.slice(0, 20)}…</small>
                </div>
                <div style={{ borderTop: "1px solid var(--stage-rule)", paddingTop: 16 }}>
                  <strong style={{ display: "block", fontSize: 17, color: "#f2be6b", marginBottom: 12 }}>
                    {preview.clarification_question}
                  </strong>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {(preview.clarification_options ?? []).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        className={`btn btn-sm ${selectedChoice === opt.id ? "btn-primary" : "btn-dark"}`}
                        onClick={() => { setSelectedChoice(opt.id); setResponse(null); }}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                  {selectedChoice && !response && (
                    <button type="button" className="btn btn-white btn-sm" style={{ marginTop: 14 }} disabled={loading} onClick={confirmChoice}>
                      {loading ? "Submitting…" : t.confirmChoicePreview} <ArrowRightIcon size={14} />
                    </button>
                  )}
                </div>
                {response && (
                  <div style={{ padding: 16, borderRadius: 12, background: "rgba(73,191,163,0.14)", border: "1px solid rgba(131,235,209,0.38)" }}>
                    <span className="eyebrow" style={{ color: "#83ebd1" }}>SCRIPTED RESPONSE · Pending native language review</span>
                    <p style={{ margin: "8px 0 6px", fontSize: 20, fontWeight: 600, color: "#fff" }}>{response.response_text}</p>
                    <small style={{ color: "#b6c7cf" }}>{t.audioPlaybackUnavailable}</small>
                  </div>
                )}
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-dark btn-sm" onClick={resetAll}>{t.cancel}</button>
                  <button type="button" className="btn btn-ghost btn-sm" style={{ color: "#83ebd1" }} onClick={() => onNavigate("/playground")}>
                    {t.openPlaygroundFallback} <ArrowRightIcon size={14} />
                  </button>
                </div>
              </div>
            )}

            {errorMsg && (
              <div style={{ marginTop: 16, padding: 12, borderRadius: 10, background: "rgba(189,81,70,0.22)", border: "1px solid #f08f86", fontSize: 13.5 }} role="alert">
                {errorMsg}
              </div>
            )}
          </div>
        ) : (
          /* Live Voice Workflow */
          <div className="stage-card" style={{ display: "grid", gap: 18 }}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <span className="prov-tag synthetic">{liveVoiceReady ? "LIVE SERVER READY" : "LIVE VOICE UNAVAILABLE"}</span>
              <span className="prov-tag theory">Max 30s · Zero retries</span>
              {liveCaps?.live_mode_enabled && (
                <span className="prov-tag theory">Calls left · Saaras {saarasRemaining} · Prism {prismRemaining} · Bulbul {bulbulRemaining}</span>
              )}
            </div>

            {!liveVoiceReady && (
              <div style={{ padding: 14, borderRadius: 12, background: "rgba(242,190,107,0.12)", border: "1px solid rgba(242,190,107,0.42)", fontSize: 13.5, color: "#f5e3be", display: "grid", gap: 8 }}>
                <strong>
                  {voiceStatus}
                </strong>
                <span>
                  {liveCaps?.live_mode_enabled
                    ? "New transcriptions are paused. Check the live allowance or use Offline preview."
                    : "Microphone recording and speech processing require an authorized live backend."}
                </span>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setVoiceMode("offline")}>
                    Try offline preview
                  </button>
                  <button type="button" className="btn btn-dark btn-sm" onClick={() => onNavigate("/playground")}>
                    {t.switchToText} <ArrowRightIcon size={14} />
                  </button>
                </div>
              </div>
            )}

            {liveCaps?.auth_required && (
              <label style={{ display: "grid", gap: 4, maxWidth: 320, fontSize: 13.5, color: "#d7e3e8" }}>
                <span>Access code (required for live calls)</span>
                <input
                  type="password"
                  autoComplete="off"
                  value={liveAccessToken}
                  onChange={(e) => setLiveAccessToken(e.target.value)}
                  placeholder="Enter access code"
                  style={{
                    padding: "7px 10px",
                    borderRadius: 8,
                    border: "1px solid rgba(182,199,207,0.28)",
                    background: "#0e1a26",
                    color: "#fff",
                    fontSize: 13,
                  }}
                />
              </label>
            )}

            <label style={{ display: "inline-flex", alignItems: "flex-start", gap: 8, fontSize: 13.5, color: "#d7e3e8", cursor: liveVoiceReady ? "pointer" : "not-allowed", opacity: liveVoiceReady ? 1 : 0.72 }}>
              <input
                type="checkbox"
                checked={consentAudio}
                disabled={!liveVoiceReady && !liveStt}
                onChange={(e) => setConsentAudio(e.target.checked)}
                style={{ marginTop: 3 }}
              />
              <span>I consent to record and send up to 30s of audio to Sarvam Saaras, text to Prism/105B, and an approved advisory script to Bulbul.</span>
            </label>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
              {!recording ? (
                <button type="button" className="btn btn-primary" disabled={loading || !consentAudio || !liveVoiceReady} onClick={startRecording}>
                  Start microphone recording
                </button>
              ) : (
                <button type="button" className="btn btn-white" onClick={stopRecording}>
                  Stop recording (00:{String(recordSec).padStart(2, "0")} / 00:30)
                </button>
              )}
              {audioBlob && !recording && (
                <button
                  type="button"
                  className="btn btn-primary"
                  disabled={loading || !consentAudio || !liveVoiceReady || (Boolean(liveCaps?.auth_required) && !liveAccessToken.trim())}
                  onClick={runLiveTranscribe}
                >
                  {loading ? "Transcribing…" : "1. Transcribe with Saaras"}
                </button>
              )}
              {(audioBlob || liveStt) && (
                <button type="button" className="btn btn-dark btn-sm" onClick={resetAll}>{t.cancel}</button>
              )}
            </div>

            {liveStt && liveStt.status === "TRANSCRIPT_READY" && (
              <div style={{ borderTop: "1px solid var(--stage-rule)", paddingTop: 14, display: "grid", gap: 10 }}>
                <span className="eyebrow" style={{ color: "#83ebd1" }}>2. CONFIRM TRANSCRIPT (Saaras {liveStt.model})</span>
                <textarea
                  value={confirmedTranscript}
                  onChange={(e) => setConfirmedTranscript(e.target.value)}
                  style={{ width: "100%", minHeight: 74, borderRadius: 10, padding: 10, background: "#0e1a26", color: "#fff", border: "1px solid rgba(182,199,207,0.28)" }}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={loading || !consentAudio || !liveAnalyzeReady || !confirmedTranscript.trim() || (Boolean(liveCaps?.auth_required) && !liveAccessToken.trim())}
                  onClick={runLiveAnalyze}
                >
                  {loading ? "Analyzing…" : "3. Analyze intent with Prism + 105B"}
                </button>
              </div>
            )}

            {liveIntent && liveIntent.status === "READY" && (
              <div style={{ borderTop: "1px solid var(--stage-rule)", paddingTop: 14, display: "grid", gap: 10 }}>
                <span className="eyebrow" style={{ color: "#83ebd1" }}>
                  4. RESULT · {liveIntent.backend_decision} ({liveIntent.top_intent} · {liveIntent.raw_top_probability !== null ? `${(liveIntent.raw_top_probability * 100).toFixed(1)}%` : "Unavailable"})
                </span>
                {liveIntent.advisory_explanation && (
                  <p style={{ margin: 0, fontSize: 14, color: "#e5eef0" }}>{liveIntent.advisory_explanation.text}</p>
                )}
                <button
                  type="button"
                  className="btn btn-white btn-sm"
                  disabled={loading || !consentAudio || !liveTtsReady || (Boolean(liveCaps?.auth_required) && !liveAccessToken.trim())}
                  onClick={runLiveSynthesize}
                >
                  {loading ? "Synthesizing…" : "5. Speak advisory reply with Bulbul"}
                </button>
              </div>
            )}

            {liveAudio && liveAudio.status === "AUDIO_READY" && liveAudio.audio_base64 && (
              <div style={{ borderTop: "1px solid var(--stage-rule)", paddingTop: 14, display: "grid", gap: 8 }}>
                <span className="eyebrow" style={{ color: "#83ebd1" }}>BULBUL PLAYBACK ({liveAudio.model} · {liveAudio.speaker})</span>
                <audio controls src={`data:${liveAudio.mime_type || "audio/wav"};base64,${liveAudio.audio_base64}`} style={{ width: "100%" }} />
                <small style={{ color: "#b6c7cf" }}>
                  {liveAudio.char_count} chars · est. ₹{liveAudio.estimated_inr?.toFixed(4)} · sha256 {liveAudio.audio_sha256?.slice(0, 14)}…
                </small>
              </div>
            )}

            {errorMsg && (
              <div style={{ padding: 12, borderRadius: 10, background: "rgba(189,81,70,0.22)", border: "1px solid #f08f86", fontSize: 13.5 }} role="alert">
                {errorMsg}
              </div>
            )}
          </div>
        )}

        <div className="card" style={{ display: "grid", gap: 14 }}>
          <span className="eyebrow" style={{ fontSize: 11 }}>{t.safeguardsEyebrow}</span>
          <h3 style={{ margin: 0, fontSize: 20 }}>{t.safeguardsHeading}</h3>
          <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 8, fontSize: 14, color: "var(--secondary)" }}>
            {t.safeguards.map((item) => (
              <li key={item.label}>
                <strong>{item.label}:</strong> {item.body}
              </li>
            ))}
          </ul>
          <button type="button" className="btn btn-outline btn-sm" onClick={() => onNavigate("/playground")}>
            {t.switchToText} <ArrowRightIcon size={14} />
          </button>
        </div>
      </div>
    </main>
  );
}
