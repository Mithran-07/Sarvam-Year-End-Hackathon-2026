import { useEffect, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import type { AppRoute, LanguagesResponse, LiveCapabilitiesResponse } from "../types/v2";
import { ArrowRightIcon, ArrowUpRightIcon, ProvenanceBadge } from "../components/Primitives";

export function LanguagesScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const copy = getUiCopy(uiLocale);
  const t = copy.languages;
  const [data, setData] = useState<LanguagesResponse | null>(null);
  const [liveCaps, setLiveCaps] = useState<LiveCapabilitiesResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [active, setActive] = useState<string>(uiLocale || "ta-IN");

  useEffect(() => {
    setActive(uiLocale || "ta-IN");
  }, [uiLocale]);

  const loadLanguages = () => {
    setErrorMsg(null);
    v2Api
      .languages()
      .then(setData)
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : "Could not load languages."));
  };

  useEffect(() => {
    loadLanguages();
    v2Api
      .liveCapabilities()
      .then(setLiveCaps)
      .catch(() => setLiveCaps(null));
  }, []);

  const current = data?.core_languages.find((l) => l.code === active);

  return (
    <main className="container page-shell">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 className="page-title">{copy.nav.languages}</h1>
          <p className="page-subtitle">{t.subtitle}</p>
        </div>
        <ProvenanceBadge tag="SYNTHETIC_DEMONSTRATION" label={t.illustrativeBadge} />
      </div>

      <div className="lab-tabs" role="tablist" aria-label="Language selection">
        {(data?.core_languages ?? []).map((lang) => (
          <button
            key={lang.code}
            type="button"
            role="tab"
            aria-selected={active === lang.code}
            className={`chip-btn${active === lang.code ? " active" : ""}`}
            onClick={() => setActive(lang.code)}
          >
            <span>{lang.native_name}</span>
            <span style={{ opacity: 0.78 }}>{lang.name}</span>
          </button>
        ))}
        <button
          type="button"
          role="tab"
          aria-selected={active === "all"}
          className={`chip-btn${active === "all" ? " active" : ""}`}
          onClick={() => setActive("all")}
        >
          {t.compareAll}
        </button>
      </div>

      {errorMsg && (
        <div className="card" style={{ borderColor: "var(--escalate-border)", marginBottom: 18 }} role="alert">
          <strong style={{ color: "var(--escalate)" }}>Languages unavailable</strong>
          <p style={{ margin: "6px 0 12px", fontSize: 14 }}>{errorMsg}</p>
          <button type="button" className="btn btn-outline btn-sm" onClick={loadLanguages}>
            Retry
          </button>
        </div>
      )}

      {active !== "all" && current && (
        <div className="two-col">
          <div className="stage-card" style={{ padding: 36 }}>
            <p style={{ margin: "0 0 18px", color: "#83ebd1", fontSize: 18, fontWeight: 600 }}>{current.greeting}</p>
            <span style={{ fontSize: 11.5, letterSpacing: "0.08em", color: "#b6c7cf", fontWeight: 600 }}>
              CUSTOMER / MISSING TRANSFER · {current.code}
            </span>
            <p style={{ margin: "10px 0 8px", fontSize: "clamp(26px, 3vw, 34px)", fontWeight: 600, lineHeight: 1.28 }}>
              {current.request}
            </p>
            <p style={{ margin: "0 0 28px", color: "#b6c7cf", fontSize: 14.5 }}>{current.gloss}</p>

            <div style={{ borderTop: "1px solid var(--stage-rule)", paddingTop: 22 }}>
              <span style={{ fontSize: 11.5, letterSpacing: "0.08em", color: "#b6c7cf", fontWeight: 600 }}>VIVEKA / CLARIFY</span>
              <p style={{ margin: "8px 0 18px", color: "#83ebd1", fontSize: 22, fontWeight: 600 }}>{current.clarify_prompt}</p>
              <button type="button" className="btn btn-primary" onClick={() => onNavigate("/lab")}>
                {t.comparePolicies} <ArrowRightIcon />
              </button>
            </div>
          </div>

          <div className="card" style={{ display: "grid", gap: 16 }}>
            <img
              src="/assets/images/story-transfer-s1.png"
              alt="The ₹10,000 Misunderstanding preview illustration"
              style={{ width: "100%", borderRadius: 12, aspectRatio: "16/10", objectFit: "cover" }}
            />
            <button type="button" className="btn btn-ghost" style={{ justifyContent: "space-between", paddingInline: 4 }} onClick={() => onNavigate("/stories/transfer")}>
              <strong>The ₹10,000 Misunderstanding</strong>
              <ArrowUpRightIcon />
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              style={{ justifyContent: "space-between", paddingInline: 4, color: "var(--accept)" }}
              onClick={() => {
                try {
                  window.sessionStorage.setItem("viveka_voice_locale", current.code);
                } catch {
                  // ignore storage errors
                }
                onNavigate("/voice");
              }}
            >
              <strong>{t.voicePreviewIn} {current.name}</strong>
              <ArrowUpRightIcon />
            </button>
            <div style={{ fontSize: 13.5, color: "var(--secondary)", display: "grid", gap: 4 }}>
              <div><strong>{t.reviewStatus}:</strong> {current.script_review_status}</div>
              <div><strong>{t.voiceTrack}:</strong> {t.notConnectedOffline}</div>
              <div>{current.note}</div>
            </div>
          </div>
        </div>
      )}

      {active === "all" && data && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 16 }}>
          {data.core_languages.map((lang) => (
            <div key={lang.code} className="card" style={{ display: "grid", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong style={{ fontSize: 18 }}>{lang.native_name}</strong>
                <span style={{ fontSize: 12.5, color: "var(--secondary)" }}>{lang.code}</span>
              </div>
              <p style={{ margin: 0, fontSize: 17, fontWeight: 600 }}>{lang.request}</p>
              <p style={{ margin: 0, fontSize: 13.5, color: "var(--accept)" }}>{lang.clarify_prompt}</p>
              <small style={{ color: "var(--secondary)" }}>{lang.script_review_status}</small>
            </div>
          ))}
        </div>
      )}

      {data && (
        <p style={{ marginTop: 22, fontSize: 13.5, color: "var(--secondary)" }}>{data.note}</p>
      )}

      {liveCaps && liveCaps.language_matrix.length > 0 && (
        <section style={{ marginTop: 36 }}>
          <h2 style={{ margin: "0 0 6px", fontSize: 24, letterSpacing: "-0.02em" }}>
            {t.matrixHeading} ({liveCaps.language_matrix.length})
          </h2>
          <p style={{ margin: "0 0 14px", fontSize: 14, color: "var(--secondary)" }}>
            {t.matrixSub}
          </p>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--panel)", border: "1px solid var(--rule)", fontSize: 13.5 }}>
              <thead>
                <tr style={{ background: "var(--surface-alt)", textAlign: "left" }}>
                  <th style={{ padding: 10 }}>{t.cols.language}</th>
                  <th style={{ padding: 10 }}>{t.cols.code}</th>
                  <th style={{ padding: 10 }}>{t.cols.uiLocalized}</th>
                  <th style={{ padding: 10 }}>{t.cols.prism}</th>
                  <th style={{ padding: 10 }}>{t.cols.saaras}</th>
                  <th style={{ padding: 10 }}>{t.cols.bulbul}</th>
                  <th style={{ padding: 10 }}>{t.cols.tier}</th>
                </tr>
              </thead>
              <tbody>
                {liveCaps.language_matrix.map((row) => (
                  <tr key={row.code} style={{ borderTop: "1px solid var(--rule)" }}>
                    <td style={{ padding: 10, fontWeight: 600 }}>{row.native_name} · {row.name}</td>
                    <td style={{ padding: 10 }}><code>{row.code}</code></td>
                    <td style={{ padding: 10 }}>{row.is_ui_language ? t.yes : t.inputOnly}</td>
                    <td style={{ padding: 10 }}>{row.prism_supported ? t.yes : t.no}</td>
                    <td style={{ padding: 10 }}>{row.saaras_stt_supported ? `${t.yes} (${row.saaras_api_code})` : t.no}</td>
                    <td style={{ padding: 10 }}>{row.bulbul_tts_supported ? `${t.yes} (${row.bulbul_api_code})` : t.no}</td>
                    <td style={{ padding: 10 }}>{row.certification_eligible ? t.primaryUncertified : t.exploratory}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </main>
  );
}
