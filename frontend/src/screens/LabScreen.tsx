import { useEffect, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import { formatPct } from "../lib/labMath";
import { describeConformalTarget, describeTemperatureShift, formatTemperatureValue } from "../lib/scientificHelpers";
import type {
  AppRoute,
  ConformalResponse,
  MondrianResponse,
  PolicyCompareResponse,
  RiskCoverageResponse,
  TemperatureResponse,
  ThresholdResponse,
} from "../types/v2";
import { ArrowUpRightIcon, DecisionPill, ProvenanceBadge } from "../components/Primitives";

type LabTab = "threshold" | "temperature" | "conformal" | "mondrian" | "risk-coverage" | "policies";

const LANGS = [
  { code: "ta-IN", label: "தமிழ் · Tamil" },
  { code: "hi-IN", label: "हिन्दी · Hindi" },
  { code: "kn-IN", label: "ಕನ್ನಡ · Kannada" },
  { code: "en-US", label: "English" },
];

export function LabScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const copy = getUiCopy(uiLocale);
  const t = copy.lab;
  const [tab, setTab] = useState<LabTab>("threshold");
  const [locale, setLocale] = useState(uiLocale);
  const [threshold, setThreshold] = useState(0.8);
  const [temperature, setTemperature] = useState(1.0);
  const [targetCoverage, setTargetCoverage] = useState(0.9);
  const [scenarioKey, setScenarioKey] = useState("transfer");
  const [showMath, setShowMath] = useState(false);

  const [thrData, setThrData] = useState<ThresholdResponse | null>(null);
  const [tempData, setTempData] = useState<TemperatureResponse | null>(null);
  const [confData, setConfData] = useState<ConformalResponse | null>(null);
  const [monData, setMonData] = useState<MondrianResponse | null>(null);
  const [rcData, setRcData] = useState<RiskCoverageResponse | null>(null);
  const [polData, setPolData] = useState<PolicyCompareResponse | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setLocale(uiLocale);
  }, [uiLocale]);

  useEffect(() => {
    const controller = new AbortController();
    setErr(null);
    const onErr = (e: unknown) => {
      if ((e as Error).name !== "AbortError") setErr((e as Error).message);
    };
    if (tab === "threshold") {
      v2Api.threshold(locale, threshold, controller.signal).then(setThrData).catch(onErr);
    } else if (tab === "temperature") {
      v2Api.temperature(temperature, controller.signal).then(setTempData).catch(onErr);
    } else if (tab === "conformal") {
      v2Api.conformal(targetCoverage, controller.signal).then(setConfData).catch(onErr);
    } else if (tab === "mondrian") {
      v2Api.mondrian(controller.signal).then(setMonData).catch(onErr);
    } else if (tab === "risk-coverage") {
      v2Api.riskCoverage(locale, controller.signal).then(setRcData).catch(onErr);
    } else if (tab === "policies") {
      v2Api.policies(scenarioKey, locale, controller.signal).then(setPolData).catch(onErr);
    }
    return () => controller.abort();
  }, [tab, locale, threshold, temperature, targetCoverage, scenarioKey]);

  const maxBin = thrData ? Math.max(...thrData.bins.map((b) => b.count), 1) : 1;
  const midBin = Math.round(maxBin / 2);
  const tempDesc = describeTemperatureShift(temperature, uiLocale);
  const confDesc = describeConformalTarget(targetCoverage, uiLocale);
  const freshTempData =
    tempData && Math.abs(tempData.temperature - temperature) < 1e-3 ? tempData : null;
  const freshConfData =
    confData && Math.abs(confData.target_coverage - targetCoverage) < 1e-3 ? confData : null;

  const labTabs: Array<{ id: LabTab; label: string; index: string }> = [
    { id: "threshold", label: t.tabs.threshold, index: "01" },
    { id: "temperature", label: t.tabs.temperature, index: "02" },
    { id: "conformal", label: t.tabs.conformal, index: "03" },
    { id: "mondrian", label: t.tabs.mondrian, index: "04" },
    { id: "risk-coverage", label: t.tabs.riskCoverage, index: "05" },
    { id: "policies", label: t.tabs.policies, index: "06" },
  ];

  return (
    <main className="container page-shell">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1 className="page-title">{t.heading}</h1>
          <p className="page-subtitle">{t.subtitle}</p>
        </div>
        <span style={{ fontSize: 13.5, color: "var(--secondary)" }}>
          {t.syntheticLabel}
        </span>
      </div>

      <div className="lab-tabs" role="tablist" aria-label={t.heading}>
        {labTabs.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            className={`chip-btn${tab === item.id ? " active" : ""}`}
            onClick={() => setTab(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {err && (
        <div className="card" style={{ borderColor: "var(--escalate-border)", marginBottom: 16 }} role="alert">
          {err}
        </div>
      )}

      {/* 01 — Confidence Threshold */}
      {tab === "threshold" && thrData && (
        <div className="two-col">
          <div className="stage-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2 style={{ margin: 0, fontSize: 26 }}>{t.tabs.threshold}</h2>
              <span style={{ color: "#83ebd1", fontSize: 13, fontWeight: 600 }}>01 / 06</span>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", flexWrap: "wrap", gap: 12, marginTop: 14 }}>
              <strong style={{ fontSize: 32, letterSpacing: "-0.03em" }}>{formatPct(thrData.coverage)} {t.automatedLabel}</strong>
              <span style={{ fontSize: 15 }}>
                <strong style={{ color: "#83ebd1" }}>{thrData.accepted_count} {t.acceptedLabel}</strong>
                {" / "}
                <span style={{ color: "#b6c7cf" }}>{thrData.withheld_count} {t.withheldLabel}</span>
              </span>
            </div>

            <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontSize: 12.5, color: "#d7e3e8", marginTop: 10 }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 12, height: 10, borderRadius: 2, background: "#83ebd1" }} /> {t.acceptedLabel}
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 12, height: 10, borderRadius: 2, background: "#516575" }} /> {t.withheldLabel}
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 12, height: 2, background: "#f2be6b" }} /> {t.cutoffLabel}
              </span>
            </div>

            <svg
              className="hist-chart"
              viewBox="0 0 640 245"
              role="img"
              aria-label={`Confidence histogram for ${thrData.language_label} at ${Math.round(threshold * 100)}% cutoff: ${thrData.accepted_count} accepted, ${thrData.withheld_count} withheld`}
            >
              {/* Y-axis ticks & grid lines */}
              {[
                { val: 0, y: 185 },
                { val: midBin, y: 185 - (midBin / maxBin) * 145 },
                { val: maxBin, y: 40 },
              ].map((tick) => (
                <g key={tick.val}>
                  <line x1={52} x2={612} y1={tick.y} y2={tick.y} stroke="#314659" strokeDasharray={tick.val === 0 ? undefined : "3 4"} />
                  <text x={44} y={tick.y + 4} textAnchor="end" fill="#b6c7cf" fontSize="11">{tick.val}</text>
                </g>
              ))}
              {/* Histogram bars */}
              {thrData.bins.map((b, i) => {
                const h = (b.count / maxBin) * 145;
                const x = 58 + i * 27.6;
                const accCount = typeof b.accepted_count === "number" ? b.accepted_count : b.accepted ? b.count : 0;
                const accH = b.count > 0 ? (accCount / b.count) * h : 0;
                return (
                  <g key={b.bin_start}>
                    <rect x={x} y={185 - h} width={21} height={Math.max(1, h)} rx={3} fill="#516575">
                      <title>{`${Math.round(b.bin_start * 100)}–${Math.round(b.bin_end * 100)}%: ${b.count} items (${accCount} accepted)`}</title>
                    </rect>
                    {accH > 0 && (
                      <rect x={x} y={185 - accH} width={21} height={Math.max(1, accH)} rx={3} fill="#83ebd1" />
                    )}
                  </g>
                );
              })}
              {/* Cutoff line */}
              <line
                x1={58 + threshold * 552}
                x2={58 + threshold * 552}
                y1={28}
                y2={189}
                stroke="#f2be6b"
                strokeWidth={2}
              />
              <text x={Math.min(545, Math.max(60, 58 + threshold * 552 - 28))} y={20} fill="#f2be6b" fontSize="12" fontWeight="600">
                {Math.round(threshold * 100)}%
              </text>
              {/* X-axis ticks */}
              {[0, 0.25, 0.5, 0.75, 1.0].map((v) => (
                <text key={v} x={58 + v * 552} y={205} textAnchor="middle" fill="#b6c7cf" fontSize="11.5">
                  {Math.round(v * 100)}%
                </text>
              ))}
              {/* Axis titles */}
              <text x={334} y={230} textAnchor="middle" fill="#d7e3e8" fontSize="12">{t.confidenceAxisLabel}</text>
              <text x={15} y={115} textAnchor="middle" fill="#d7e3e8" fontSize="12" transform="rotate(-90 15 115)">{t.countAxisLabel}</text>
            </svg>

            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, fontSize: 13, color: "#b6c7cf", marginTop: 8 }}>
              <span>{thrData.language_label} · 5-point synthetic confidence bins</span>
              <span>
                {t.selectiveRiskLabel}:{" "}
                <strong style={{ color: "#fff" }}>
                  {thrData.selective_risk === null ? t.undefinedZeroAccepted : formatPct(thrData.selective_risk, 1)}
                </strong>
              </span>
            </div>

            <details style={{ marginTop: 14, fontSize: 12.5, color: "#d7e3e8" }}>
              <summary style={{ cursor: "pointer", fontWeight: 600 }}>{t.showDataTable}</summary>
              <div style={{ overflowX: "auto", marginTop: 8 }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                  <thead>
                    <tr style={{ textAlign: "left", borderBottom: "1px solid var(--stage-rule)" }}>
                      <th style={{ padding: 6 }}>Range (%)</th>
                      <th style={{ padding: 6 }}>Total</th>
                      <th style={{ padding: 6 }}>Accepted</th>
                      <th style={{ padding: 6 }}>Withheld</th>
                    </tr>
                  </thead>
                  <tbody>
                    {thrData.bins.map((b) => {
                      const acc = typeof b.accepted_count === "number" ? b.accepted_count : b.accepted ? b.count : 0;
                      return (
                        <tr key={b.bin_start} style={{ borderBottom: "1px solid rgba(182,199,207,0.12)" }}>
                          <td style={{ padding: 5 }}>{Math.round(b.bin_start * 100)}–{Math.round(b.bin_end * 100)}%</td>
                          <td style={{ padding: 5 }}>{b.count}</td>
                          <td style={{ padding: 5 }}>{acc}</td>
                          <td style={{ padding: 5 }}>{b.count - acc}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </details>
          </div>

          <div className="card" style={{ display: "grid", gap: 18 }}>
            <div>
              <strong style={{ display: "block", fontSize: 13.5, marginBottom: 8 }}>{t.languageLabel}</strong>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {LANGS.map((l) => (
                  <button
                    key={l.code}
                    type="button"
                    className={`chip-btn${locale === l.code ? " active" : ""}`}
                    onClick={() => setLocale(l.code)}
                  >
                    {l.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <strong style={{ display: "block", fontSize: 13.5, marginBottom: 8 }}>{t.cutoffLabel}</strong>
              <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
                {[0.6, 0.8, 0.9].map((v) => (
                  <button
                    key={v}
                    type="button"
                    className={`btn btn-sm ${Math.abs(threshold - v) < 0.001 ? "btn-primary" : "btn-outline"}`}
                    onClick={() => setThreshold(v)}
                  >
                    {Math.round(v * 100)}%
                  </button>
                ))}
              </div>
              <input
                type="range"
                min={0.5}
                max={1.0}
                step={0.01}
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                aria-label={t.cutoffLabel}
                style={{ width: "100%", accentColor: "var(--accept)" }}
              />
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--secondary)" }}>
                <span>50%</span>
                <span>Current: <strong style={{ color: "var(--ink)" }}>{Math.round(threshold * 100)}%</strong></span>
                <span>100%</span>
              </div>
            </div>

            <div>
              <strong style={{ fontSize: 20 }}>{thrData.accepted_count} / {thrData.total_items} {t.acceptedLabel}</strong>
              <p style={{ margin: "6px 0 0", fontSize: 14, color: "var(--secondary)" }}>{thrData.note}</p>
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <button type="button" className="btn btn-ghost btn-sm" style={{ color: "var(--accept)", paddingLeft: 0 }} onClick={() => onNavigate("/research")}>
                {t.readMethodology} <ArrowUpRightIcon />
              </button>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => { setLocale("ta-IN"); setThreshold(0.8); }}>
                {t.reset}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 02 — Temperature Scaling (D05 direction-aware) */}
      {tab === "temperature" && freshTempData && (
        <div className="two-col">
          <div className="stage-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2 style={{ margin: 0, fontSize: 26 }}>{tempDesc.title}</h2>
              <span style={{ color: "#83ebd1", fontSize: 13, fontWeight: 600 }}>02 / 06</span>
            </div>
            <p style={{ color: "#b6c7cf", fontSize: 14, marginBottom: 8 }}>{tempDesc.subtitle}</p>
            <div style={{ display: "flex", gap: 16, fontSize: 12.5, color: "#d7e3e8", marginBottom: 14 }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 14, height: 6, borderRadius: 9, background: "#5c7385" }} /> Original (T = 1.0)
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 14, height: 6, borderRadius: 9, background: "#83ebd1" }} /> Scaled (T = {formatTemperatureValue(temperature)} · {tempDesc.direction})
              </span>
            </div>
            <div style={{ display: "grid", gap: 14, marginTop: 10 }}>
              {freshTempData.items.map((item) => (
                <div key={item.label}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13.5, marginBottom: 4 }}>
                    <strong>{item.label}</strong>
                    <span style={{ fontFamily: "var(--font-mono)" }}>
                      {formatPct(item.before, 1)} → <strong style={{ color: "#83ebd1" }}>{formatPct(item.after, 1)}</strong>
                    </span>
                  </div>
                  <div style={{ display: "grid", gap: 4 }}>
                    <div className="prob-bar-track" style={{ background: "rgba(255,255,255,0.12)" }}>
                      <div className="prob-bar-fill" style={{ width: `${Math.max(1.5, item.before * 100)}%`, background: "#5c7385" }} />
                    </div>
                    <div className="prob-bar-track" style={{ background: "rgba(255,255,255,0.12)" }}>
                      <div className="prob-bar-fill" style={{ width: `${Math.max(1.5, item.after * 100)}%`, background: "#83ebd1" }} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <p style={{ margin: "16px 0 0", fontSize: 13, color: "#b6c7cf" }}>
              Ranking preserved: <strong style={{ color: "#83ebd1" }}>{freshTempData.ranking_preserved ? "Yes" : "No"}</strong> · Argmax preserved: <strong style={{ color: "#83ebd1" }}>{freshTempData.argmax_preserved ? "Yes" : "No"}</strong>
            </p>
            <details style={{ marginTop: 14, fontSize: 12.5, color: "#d7e3e8" }}>
              <summary style={{ cursor: "pointer", fontWeight: 600 }}>{t.showDataTable}</summary>
              <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 8, fontSize: 12 }}>
                <thead>
                  <tr style={{ textAlign: "left", borderBottom: "1px solid var(--stage-rule)" }}>
                    <th style={{ padding: 6 }}>Class</th>
                    <th style={{ padding: 6 }}>Before (%)</th>
                    <th style={{ padding: 6 }}>After (%)</th>
                    <th style={{ padding: 6 }}>Delta (pp)</th>
                  </tr>
                </thead>
                <tbody>
                  {freshTempData.items.map((item) => (
                    <tr key={item.label} style={{ borderBottom: "1px solid rgba(182,199,207,0.12)" }}>
                      <td style={{ padding: 5 }}>{item.label}</td>
                      <td style={{ padding: 5 }}>{(item.before * 100).toFixed(1)}%</td>
                      <td style={{ padding: 5 }}>{(item.after * 100).toFixed(1)}%</td>
                      <td style={{ padding: 5 }}>{((item.after - item.before) * 100).toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </div>

          <div className="card" style={{ display: "grid", gap: 16 }}>
            <strong style={{ fontSize: 14 }}>{t.temperatureLabel}</strong>
            <div style={{ display: "flex", gap: 8 }}>
              {[0.5, 1.0, 2.0].map((v) => (
                <button
                  key={v}
                  type="button"
                  className={`btn btn-sm ${Math.abs(temperature - v) < 0.01 ? "btn-primary" : "btn-outline"}`}
                  onClick={() => setTemperature(v)}
                >
                  T = {v.toFixed(1)}
                </button>
              ))}
            </div>
            <input
              type="range"
              min={0.2}
              max={4.0}
              step={0.1}
              value={temperature}
              onChange={(e) => setTemperature(Number(e.target.value))}
              aria-label={t.temperatureLabel}
              style={{ width: "100%", accentColor: "var(--accept)" }}
            />
            <p style={{ margin: 0, fontSize: 13.5, color: "var(--secondary)" }}>
              {tempDesc.explanation} <strong>{tempDesc.calibrationCaveat}</strong>
            </p>
            <div style={{ fontSize: 13, display: "grid", gap: 4 }}>
              <div>Single-item NLL (synthetic): <code>{freshTempData.single_item_nll_before}</code> → <code>{freshTempData.single_item_nll_after}</code></div>
              <div>Single-item Brier (synthetic): <code>{freshTempData.single_item_brier_before}</code> → <code>{freshTempData.single_item_brier_after}</code></div>
            </div>
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setShowMath((v) => !v)}>
              {showMath ? t.hideMath : t.showMath}
            </button>
            {showMath && (
              <div style={{ padding: 12, borderRadius: 10, background: "var(--surface-alt)", fontSize: 12.5 }}>
                <code>{freshTempData.formula}</code>
                <p style={{ margin: "6px 0 0", color: "var(--secondary)" }}>
                  Computed in log-probability space by Python <code>science.calibration.scale_probabilities_temperature</code>.
                </p>
              </div>
            )}
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setTemperature(1.0)}>{t.reset} (T = 1.0)</button>
          </div>
        </div>
      )}

      {/* 03 — Conformal Prediction (D06 target-bound + D08 chart & table) */}
      {tab === "conformal" && freshConfData && (
        <div className="two-col">
          <div className="stage-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2 style={{ margin: 0, fontSize: 26 }}>{t.tabs.conformal} (APS)</h2>
              <span style={{ color: "#83ebd1", fontSize: 13, fontWeight: 600 }}>03 / 06</span>
            </div>
            <p style={{ color: "#b6c7cf", fontSize: 14 }}>
              Target coverage: <strong style={{ color: "#83ebd1" }}>{confDesc.targetPct}%</strong> (α = {confDesc.alpha}) · {t.achievedCoverageLabel}: <strong>{t.unavailableLabel}</strong>
            </p>
            <div style={{ display: "flex", gap: 16, fontSize: 12.5, color: "#d7e3e8", marginTop: 8 }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 12, height: 10, borderRadius: 2, background: "#83ebd1" }} /> {t.inSetLabel}
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 12, height: 10, borderRadius: 2, background: "#f08f86" }} /> {t.excludedLabel}
              </span>
              {freshConfData.q_hat_synthetic !== null && (
                <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <span style={{ width: 12, height: 2, background: "#f2be6b" }} /> q̂ = {freshConfData.q_hat_synthetic}
                </span>
              )}
            </div>
            <div style={{ display: "grid", gap: 10, marginTop: 16 }}>
              {freshConfData.candidates.map((c) => (
                <div
                  key={c.label}
                  style={{
                    padding: "12px 14px",
                    borderRadius: 10,
                    background: c.included ? "rgba(131,235,209,0.14)" : "rgba(255,255,255,0.05)",
                    border: `1px solid ${c.included ? "#83ebd1" : "rgba(240,143,134,0.45)"}`,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                    <strong>{c.label}</strong>
                    <span style={{ fontWeight: 600, fontSize: 13, color: c.included ? "#83ebd1" : "#f08f86" }}>
                      {c.included ? `✓ ${t.inSetLabel}` : t.excludedLabel}
                    </span>
                  </div>
                  <div style={{ position: "relative", height: 8, borderRadius: 99, background: "rgba(255,255,255,0.12)" }}>
                    <div
                      style={{
                        width: `${Math.min(100, c.aps_score * 100)}%`,
                        height: "100%",
                        borderRadius: 99,
                        background: c.included ? "#83ebd1" : "#f08f86",
                      }}
                    />
                    {freshConfData.q_hat_synthetic !== null && (
                      <span
                        aria-hidden="true"
                        style={{
                          position: "absolute",
                          top: -3,
                          bottom: -3,
                          left: `${Math.min(100, freshConfData.q_hat_synthetic * 100)}%`,
                          width: 2,
                          background: "#f2be6b",
                        }}
                      />
                    )}
                  </div>
                  <small style={{ display: "block", color: "#b6c7cf", marginTop: 4 }}>
                    Prob {formatPct(c.probability)} · APS score {c.aps_score}
                  </small>
                </div>
              ))}
            </div>
            <details style={{ marginTop: 14, fontSize: 12.5, color: "#d7e3e8" }}>
              <summary style={{ cursor: "pointer", fontWeight: 600 }}>{t.showDataTable}</summary>
              <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 8, fontSize: 12 }}>
                <thead>
                  <tr style={{ textAlign: "left", borderBottom: "1px solid var(--stage-rule)" }}>
                    <th style={{ padding: 6 }}>Candidate</th>
                    <th style={{ padding: 6 }}>Probability</th>
                    <th style={{ padding: 6 }}>APS score</th>
                    <th style={{ padding: 6 }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {freshConfData.candidates.map((c) => (
                    <tr key={c.label} style={{ borderBottom: "1px solid rgba(182,199,207,0.12)" }}>
                      <td style={{ padding: 5 }}>{c.label}</td>
                      <td style={{ padding: 5 }}>{formatPct(c.probability, 1)}</td>
                      <td style={{ padding: 5 }}>{c.aps_score}</td>
                      <td style={{ padding: 5 }}>{c.included ? t.inSetLabel : t.excludedLabel}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </div>

          <div className="card" style={{ display: "grid", gap: 14 }}>
            <strong style={{ fontSize: 14 }}>{t.targetCoverageLabel}</strong>
            <div style={{ display: "flex", gap: 8 }}>
              {[0.8, 0.9, 0.95].map((v) => (
                <button
                  key={v}
                  type="button"
                  className={`btn btn-sm ${Math.abs(targetCoverage - v) < 0.001 ? "btn-primary" : "btn-outline"}`}
                  onClick={() => setTargetCoverage(v)}
                >
                  {Math.round(v * 100)}%
                </button>
              ))}
            </div>
            <div style={{ fontSize: 13.5, display: "grid", gap: 4 }}>
              <div>Synthetic calibration n: <strong>{freshConfData.synthetic_calibration_n}</strong> (min required: {freshConfData.min_required_n})</div>
              <div>Synthetic q̂ quantile: <strong>{freshConfData.q_hat_synthetic ?? "Insufficient n"}</strong></div>
              <div>Prediction set size: <strong>{freshConfData.prediction_set.length}</strong></div>
              <div>{t.achievedCoverageLabel}: <strong>{freshConfData.achieved_empirical_coverage === null ? t.unavailableLabel : formatPct(freshConfData.achieved_empirical_coverage, 1)}</strong></div>
            </div>
            <p style={{ margin: 0, fontSize: 13.5, color: "var(--secondary)" }}>
              {confDesc.summary} {confDesc.caveat}
            </p>
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setTargetCoverage(0.9)}>{t.reset} (90%)</button>
          </div>
        </div>
      )}

      {/* 04 — Mondrian APS */}
      {tab === "mondrian" && monData && (
        <div className="card" style={{ display: "grid", gap: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <h2 style={{ margin: 0, fontSize: 24 }}>{t.tabs.mondrian}</h2>
            <ProvenanceBadge tag="PENDING_EVALUATION" label={t.pendingEvaluation} />
          </div>
          <p style={{ color: "var(--secondary)", fontSize: 14.5, margin: 0 }}>{monData.note}</p>
          <div className="pillars-grid" style={{ marginBlock: 0 }}>
            {monData.groups.map((g) => (
              <div key={g.locale} className="card" style={{ background: "var(--surface-alt)", padding: 18 }}>
                <span style={{ fontSize: 26, fontWeight: 600 }}>{g.native_label}</span>
                <strong style={{ display: "block", marginTop: 4 }}>{g.language_label} ({g.locale})</strong>
                <div style={{ fontSize: 13, marginTop: 10, display: "grid", gap: 4 }}>
                  <div>Empirical n: <strong>{g.empirical_sample_count ?? t.unavailableLabel}</strong></div>
                  <div>Group q̂: <strong>{g.empirical_quantile ?? t.unavailableLabel}</strong></div>
                  <div>{t.achievedCoverageLabel}: <strong>{g.empirical_achieved_coverage ?? t.unavailableLabel}</strong></div>
                  <div>{t.globalPoolingLabel}: <strong>{g.pooling_used ? "Yes" : t.noProhibited}</strong></div>
                </div>
                <span className="prov-tag pending" style={{ marginTop: 10 }}>{t.pendingEvaluation}</span>
              </div>
            ))}
          </div>
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13, border: "1px solid var(--rule)" }}>
              <caption className="sr-only">Mondrian APS group calibration status</caption>
              <thead>
                <tr style={{ background: "var(--surface-alt)", textAlign: "left" }}>
                  <th style={{ padding: 10 }}>Group</th>
                  <th style={{ padding: 10 }}>Empirical n</th>
                  <th style={{ padding: 10 }}>Group q̂</th>
                  <th style={{ padding: 10 }}>{t.achievedCoverageLabel}</th>
                  <th style={{ padding: 10 }}>{t.globalPoolingLabel}</th>
                  <th style={{ padding: 10 }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {monData.groups.map((g) => (
                  <tr key={g.locale} style={{ borderTop: "1px solid var(--rule)" }}>
                    <td style={{ padding: 10 }}><strong>{g.language_label}</strong> (<code>{g.locale}</code>)</td>
                    <td style={{ padding: 10 }}>{g.empirical_sample_count ?? t.unavailableLabel}</td>
                    <td style={{ padding: 10 }}>{g.empirical_quantile ?? t.unavailableLabel}</td>
                    <td style={{ padding: 10 }}>{g.empirical_achieved_coverage ?? t.unavailableLabel}</td>
                    <td style={{ padding: 10 }}>{g.pooling_used ? "Yes" : t.noProhibited}</td>
                    <td style={{ padding: 10 }}>{g.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 05 — Risk–Coverage (D08 proper ticks, units, legend, accessible table) */}
      {tab === "risk-coverage" && rcData && (
        <div className="two-col">
          <div className="stage-card">
            <h2 style={{ margin: "0 0 8px", fontSize: 26 }}>{t.tabs.riskCoverage}</h2>
            <p style={{ margin: "0 0 10px", color: "#b6c7cf", fontSize: 13.5 }}>{rcData.note}</p>
            <div style={{ display: "flex", gap: 16, fontSize: 12.5, color: "#d7e3e8", marginBottom: 8 }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 14, height: 3, background: "#83ebd1" }} /> Synthetic curve ({rcData.language_label})
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <span style={{ width: 8, height: 8, borderRadius: 99, background: "#49bfa3" }} /> Threshold point (accepted &gt; 0)
              </span>
            </div>
            <svg
              className="hist-chart"
              viewBox="0 0 640 250"
              role="img"
              aria-label={`Synthetic risk-coverage curve for ${rcData.language_label}; points with 0 accepted are omitted as undefined`}
            >
              {/* Grid lines + Y ticks */}
              {[0, 0.25, 0.5, 0.75, 1.0].map((v) => {
                const y = 190 - v * 160;
                return (
                  <g key={`y-${v}`}>
                    <line x1={62} x2={602} y1={y} y2={y} stroke="#314659" strokeDasharray={v === 0 ? undefined : "3 4"} />
                    <text x={54} y={y + 4} textAnchor="end" fill="#b6c7cf" fontSize="11">{Math.round(v * 100)}%</text>
                  </g>
                );
              })}
              {/* X ticks */}
              {[0, 0.25, 0.5, 0.75, 1.0].map((v) => {
                const x = 62 + v * 540;
                return (
                  <g key={`x-${v}`}>
                    <line x1={x} x2={x} y1={190} y2={195} stroke="#516575" />
                    <text x={x} y={211} textAnchor="middle" fill="#b6c7cf" fontSize="11">{Math.round(v * 100)}%</text>
                  </g>
                );
              })}
              {/* Y axis */}
              <line x1={62} y1={30} x2={62} y2={190} stroke="#516575" />
              <polyline
                fill="none"
                stroke="#83ebd1"
                strokeWidth={3}
                points={rcData.points
                  .filter((p) => p.risk !== null)
                  .sort((a, b) => a.coverage - b.coverage)
                  .map((p) => `${62 + p.coverage * 540},${190 - (p.risk ?? 0) * 160}`)
                  .join(" ")}
              />
              {rcData.points
                .filter((p) => p.risk !== null)
                .map((p) => (
                  <circle
                    key={p.threshold}
                    cx={62 + p.coverage * 540}
                    cy={190 - (p.risk ?? 0) * 160}
                    r={4}
                    fill="#49bfa3"
                  >
                    <title>{`Threshold ${Math.round(p.threshold * 100)}%: coverage ${formatPct(p.coverage, 1)}, risk ${formatPct(p.risk, 1)}, n=${p.accepted}`}</title>
                  </circle>
                ))}
              <text x={332} y={236} textAnchor="middle" fill="#d7e3e8" fontSize="12">{t.coverageAxisLabel}</text>
              <text x={15} y={112} textAnchor="middle" fill="#d7e3e8" fontSize="12" transform="rotate(-90 15 112)">{t.riskAxisLabel}</text>
            </svg>
            <details style={{ marginTop: 12, fontSize: 12.5, color: "#d7e3e8" }}>
              <summary style={{ cursor: "pointer", fontWeight: 600 }}>{t.showDataTable}</summary>
              <div style={{ overflowX: "auto", marginTop: 8 }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                  <thead>
                    <tr style={{ textAlign: "left", borderBottom: "1px solid var(--stage-rule)" }}>
                      <th style={{ padding: 6 }}>Threshold (%)</th>
                      <th style={{ padding: 6 }}>Accepted (n)</th>
                      <th style={{ padding: 6 }}>Coverage (%)</th>
                      <th style={{ padding: 6 }}>Selective risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rcData.points.map((p) => (
                      <tr key={p.threshold} style={{ borderBottom: "1px solid rgba(182,199,207,0.12)" }}>
                        <td style={{ padding: 5 }}>{Math.round(p.threshold * 100)}%</td>
                        <td style={{ padding: 5 }}>{p.accepted}</td>
                        <td style={{ padding: 5 }}>{formatPct(p.coverage, 1)}</td>
                        <td style={{ padding: 5 }}>{p.risk === null ? "Undefined (null)" : formatPct(p.risk, 1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          </div>

          <div className="card" style={{ display: "grid", gap: 14 }}>
            <strong style={{ fontSize: 14 }}>{t.languageLabel}</strong>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {LANGS.map((l) => (
                <button key={l.code} type="button" className={`chip-btn${locale === l.code ? " active" : ""}`} onClick={() => setLocale(l.code)}>
                  {l.label}
                </button>
              ))}
            </div>
            <p style={{ margin: 0, fontSize: 13.5, color: "var(--secondary)" }}>
              Points with <strong>0 accepted predictions</strong> return <code>risk: null</code> from the backend and are listed as <em>Undefined (null)</em> instead of plotting a misleading 0% error rate.
            </p>
          </div>
        </div>
      )}

      {/* 06 — Independent Policy Comparison */}
      {tab === "policies" && polData && (
        <div className="card" style={{ display: "grid", gap: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
            <div>
              <h2 style={{ margin: 0, fontSize: 24 }}>{t.tabs.policies}</h2>
              <p style={{ margin: "4px 0 0", color: "var(--secondary)", fontSize: 14 }}>
                {polData.scenario_title} · {polData.locale} · Top raw probability: {formatPct(polData.raw_top_probability)}
              </p>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {[
                ["transfer", copy.home.tabTransfer],
                ["travel", copy.home.tabTravel],
                ["support", copy.home.tabSupport],
              ].map(([k, lbl]) => (
                <button key={k} type="button" className={`chip-btn${scenarioKey === k ? " active" : ""}`} onClick={() => setScenarioKey(k)}>
                  {lbl}
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {LANGS.map((l) => (
              <button key={l.code} type="button" className={`chip-btn${locale === l.code ? " active" : ""}`} onClick={() => setLocale(l.code)}>
                {l.label}
              </button>
            ))}
          </div>

          <div className="policy-grid">
            {polData.policies.map((p) => (
              <div key={p.policy_id} className="card" style={{ background: "var(--surface-alt)", padding: 18 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <strong style={{ fontSize: 15.5 }}>{p.name}</strong>
                  <DecisionPill outcome={p.outcome} label={copy.decisions[p.outcome]} />
                </div>
                <p style={{ margin: "10px 0 8px", fontSize: 13.5, color: "var(--secondary)" }}>{p.reason}</p>
                <small style={{ color: "var(--secondary)" }}>{p.applicability}</small>
              </div>
            ))}
          </div>
          <p style={{ margin: 0, fontSize: 13, color: "var(--secondary)" }}>{polData.note}</p>
        </div>
      )}
    </main>
  );
}
