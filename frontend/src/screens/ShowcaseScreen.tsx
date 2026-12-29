import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import { detectWebGLSupport, formatPct } from "../lib/labMath";
import {
  FLAGSHIP_TRANSFER_CALIBRATION_PROBS,
  computeScaledTransferProbs,
  describeConformalTarget,
  describeTemperatureShift,
  formatTemperatureValue,
} from "../lib/scientificHelpers";
import type { AppRoute, ConformalResponse, TemperatureResponse } from "../types/v2";
import { ArrowRightIcon, DecisionPill } from "../components/Primitives";

const ShowcaseScene3D = lazy(() => import("../components/ShowcaseScene3D"));

type StageId = "prism" | "probabilities" | "calibration" | "conformal" | "decisions";

const CONFORMAL_SCORES = [
  { id: "transfer", label: "Transfer · In", short: "Transfer", score: 0.38, xPct: 33, yPct: 36, size: 78 },
  { id: "refund", label: "Refund · In", short: "Refund", score: 0.72, xPct: 68, yPct: 66, size: 74 },
  { id: "other", label: "Other · Out", short: "Other", score: 0.90, xPct: 86, yPct: 28, size: 76 },
];

export function ShowcaseScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const t = getUiCopy(uiLocale).showcase;
  const [stageIdx, setStageIdx] = useState(0);
  const [rotY, setRotY] = useState(0);
  const [rotX, setRotX] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [useWebGL, setUseWebGL] = useState(false);
  const [resetTick, setResetTick] = useState(0);
  const [webglSupported] = useState(() => detectWebGLSupport());
  const [reducedMotion] = useState(() =>
    typeof window !== "undefined" ? Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) : false,
  );
  const [selectedProb, setSelectedProb] = useState<string>("credit_delayed");
  const [temperature, setTemperature] = useState<number>(2.0);
  const [tempRes, setTempRes] = useState<TemperatureResponse | null>(null);
  const [targetCov, setTargetCov] = useState<number>(0.9);
  const [confRes, setConfRes] = useState<ConformalResponse | null>(null);
  const dragRef = useRef<{ active: boolean; x: number; y: number }>({ active: false, x: 0, y: 0 });

  const stageIds: StageId[] = ["prism", "probabilities", "calibration", "conformal", "decisions"];
  const stage = stageIds[stageIdx];

  useEffect(() => {
    const controller = new AbortController();
    if (stage === "calibration") {
      v2Api
        .temperature(temperature, controller.signal)
        .then(setTempRes)
        .catch(() => setTempRes(null));
    } else if (stage === "conformal") {
      v2Api
        .conformal(targetCov, controller.signal)
        .then(setConfRes)
        .catch(() => setConfRes(null));
    }
    return () => controller.abort();
  }, [stage, temperature, targetCov]);

  const activeProb =
    FLAGSHIP_TRANSFER_CALIBRATION_PROBS.find((c) => c.id === selectedProb) ?? FLAGSHIP_TRANSFER_CALIBRATION_PROBS[0];
  const tempDesc = describeTemperatureShift(temperature, uiLocale);
  const confDesc = describeConformalTarget(targetCov, uiLocale);
  const freshTempItems =
    tempRes && Math.abs(tempRes.temperature - temperature) < 1e-3
      ? tempRes.items
      : (() => {
          const scaled = computeScaledTransferProbs(temperature);
          return FLAGSHIP_TRANSFER_CALIBRATION_PROBS.map((p, i) => ({
            label: p.label,
            before: p.probability,
            after: scaled[i],
          }));
        })();

  // Match illustrative 3-bubble nonconformity cutoff cleanly while shifting with targetCov
  const qCutoff = targetCov === 0.8 ? 0.62 : targetCov === 0.95 ? 0.92 : 0.80;
  const includedNames = CONFORMAL_SCORES.filter((s) => s.score <= qCutoff + 1e-9).map((s) => s.short);

  const stageMeta = t.stages[stageIdx];
  const stageCta = stageIdx === 0 ? t.startTour : stageIdx < 4 ? t.nextStage : t.openLab;
  const stageAction = () => {
    if (stageIdx < 4) setStageIdx(stageIdx + 1);
    else onNavigate("/lab");
  };

  // Dynamic right-column copy for Stage 03 (D05) & Stage 04 (D06)
  let metaCopy = stageMeta.copy;
  if (stage === "calibration") {
    metaCopy = `${tempDesc.explanation} ${tempDesc.calibrationCaveat}`;
  } else if (stage === "conformal") {
    metaCopy = `${confDesc.summary} ${confDesc.caveat}`;
  }

  const onPrismPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (useWebGL) return;
    dragRef.current = { active: true, x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onPrismPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current.active || useWebGL) return;
    const dx = e.clientX - dragRef.current.x;
    const dy = e.clientY - dragRef.current.y;
    dragRef.current = { active: true, x: e.clientX, y: e.clientY };
    setRotY((r) => Math.max(-45, Math.min(45, r + dx * 0.45)));
    setRotX((r) => Math.max(-25, Math.min(25, r - dy * 0.35)));
  };
  const onPrismPointerUp = () => {
    dragRef.current.active = false;
  };

  const resetView = () => {
    setRotY(0);
    setRotX(0);
    setZoom(1);
    setResetTick((n) => n + 1);
  };

  return (
    <main className="showcase-shell">
      <div className="container">
        {/* Top stage selector strip matching Figma Showcase/Prism 1–5 */}
        <div className="showcase-stage-strip" role="tablist" aria-label="Optical & scientific showcase stages">
          {t.tabs.map((label, idx) => (
            <button
              key={label}
              type="button"
              role="tab"
              aria-selected={idx === stageIdx}
              className={`showcase-tab${idx === stageIdx ? " active" : ""}`}
              onClick={() => setStageIdx(idx)}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="showcase-grid">
          {/* LEFT STAGE — Authoritative Figma compositions OR optional WebGL 3D orbit */}
          <div className="showcase-visual-area">
            {useWebGL && webglSupported ? (
              <div className="showcase-prism-card" style={{ minHeight: 460 }}>
                <div className="showcase-prism-top">
                  <span style={{ color: "#087f70" }}>VIVEKA / 3D WEBGL · {stage.toUpperCase()}</span>
                  <span style={{ color: "#536473" }}>{t.dragHint}</span>
                </div>
                <div style={{ height: 360, width: "100%", borderRadius: 14, overflow: "hidden", marginBlock: 10 }}>
                  <Suspense fallback={<div style={{ padding: 24, textAlign: "center" }}>Loading 3D scene…</div>}>
                    <ShowcaseScene3D
                      stage={stage}
                      paused={reducedMotion}
                      zoom={zoom}
                      resetTick={resetTick}
                      reducedMotion={reducedMotion}
                      temperature={temperature}
                    />
                  </Suspense>
                </div>
                <div className="showcase-prism-bottom">
                  <span>{stageMeta.title}</span>
                  <span style={{ color: "#087f70" }}>·</span>
                  <span>Synthetic illustration</span>
                </div>
              </div>
            ) : (
              <>
                {stage === "prism" && (
                  <div
                    className="showcase-prism-card"
                    tabIndex={0}
                    aria-label={`Interactive optical prism. ${t.dragHint}.`}
                    onKeyDown={(e) => {
                      if (e.key === "ArrowLeft") setRotY((r) => Math.max(-45, r - 12));
                      else if (e.key === "ArrowRight") setRotY((r) => Math.min(45, r + 12));
                      else if (e.key === "ArrowUp") setZoom((z) => Math.min(1.35, Number((z + 0.1).toFixed(2))));
                      else if (e.key === "ArrowDown") setZoom((z) => Math.max(0.8, Number((z - 0.1).toFixed(2))));
                    }}
                    onPointerDown={onPrismPointerDown}
                    onPointerMove={onPrismPointerMove}
                    onPointerUp={onPrismPointerUp}
                    onPointerCancel={onPrismPointerUp}
                    style={{ cursor: "grab", userSelect: "none", touchAction: "none" }}
                  >
                    <div className="showcase-prism-top">
                      <span style={{ color: "#087f70" }}>VIVEKA / OPTICAL STUDY</span>
                      <span style={{ color: "#536473" }}>
                        {rotY !== 0 || rotX !== 0 ? `Y ${Math.round(rotY)}° · X ${Math.round(rotX)}°` : "01  FRONT"}
                      </span>
                    </div>
                    <div className="showcase-prism-center">
                      <img
                        src="/assets/images/prism-optical-study.png"
                        alt="Viveka AI four-facet emerald optical prism"
                        className="showcase-prism-art"
                        draggable={false}
                        style={{
                          transform: `perspective(1200px) rotateY(${rotY}deg) rotateX(${rotX}deg) scale(${zoom})`,
                        }}
                      />
                    </div>
                    <div className="showcase-prism-bottom">
                      <span>Tamil request</span>
                      <span style={{ color: "#087f70" }}>→</span>
                      <span>Ranked meanings</span>
                      <span style={{ color: "#087f70" }}>→</span>
                      <span>Policy choices</span>
                    </div>
                  </div>
                )}

                {stage === "probabilities" && (
                  <div className="showcase-dark-panel">
                    <div>
                      <span className="prov-tag synthetic" style={{ marginBottom: 10 }}>
                        Example: ₹10,000 Tamil transfer (Synthetic) · Same base distribution as Stage 03
                      </span>
                      <h2 className="showcase-panel-h2">Possible meanings</h2>
                      <p className="showcase-panel-sub">Raw probability (91% / 6% / 2% / 1%) &nbsp;/&nbsp; Select a column for context</p>
                    </div>

                    <div className="iso-chart">
                      {[100, 80, 60, 40, 20, 0].map((tick) => (
                        <div key={tick} className="iso-grid-line" style={{ bottom: `${tick * 1.9 + 36}px` }}>
                          <span>{tick}%</span>
                        </div>
                      ))}
                      <div className="iso-bars">
                        {FLAGSHIP_TRANSFER_CALIBRATION_PROBS.map((col) => {
                          const active = col.id === selectedProb;
                          const barH = Math.max(10, col.pct * 1.9);
                          return (
                            <button
                              key={col.id}
                              type="button"
                              className={`iso-col-btn${active ? " active" : ""}`}
                              onClick={() => setSelectedProb(col.id)}
                              aria-pressed={active}
                            >
                              <span className="iso-pct" style={{ color: col.colorTop }}>{col.pct}%</span>
                              <span className="iso-prism" style={{ height: `${barH}px`, background: col.colorFront }}>
                                <span className="iso-prism-top" style={{ background: col.colorTop }} />
                                <span className="iso-prism-side" style={{ background: col.colorSide }} />
                              </span>
                              <span className="iso-label">{col.label}</span>
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    <div className="showcase-inline-note">
                      <strong>{activeProb.label} ({activeProb.pct}%):</strong> {activeProb.note}
                    </div>
                    <small style={{ color: "#8ca0ae" }}>The height shows synthetic raw probability, not the cost of being wrong. Sum = 100%.</small>
                  </div>
                )}

                {stage === "calibration" && (
                  <div className="showcase-dark-panel">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
                      <div>
                        <span className="prov-tag synthetic" style={{ marginBottom: 10 }}>
                          Same ₹10,000 transfer base (91% / 6% / 2% / 1%)
                        </span>
                        <h2 className="showcase-panel-h2">{tempDesc.title}</h2>
                        <p className="showcase-panel-sub">{tempDesc.subtitle}</p>
                      </div>
                      <div style={{ display: "flex", gap: 6 }}>
                        {[0.5, 1, 2].map((val) => (
                          <button
                            key={val}
                            type="button"
                            className={`btn btn-sm ${Math.abs(temperature - val) < 0.05 ? "btn-primary" : "btn-dark"}`}
                            aria-pressed={Math.abs(temperature - val) < 0.05}
                            onClick={() => setTemperature(val)}
                          >
                            T = {val}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div style={{ display: "flex", gap: 22, fontSize: 13.5, marginBlock: "10px 18px", flexWrap: "wrap" }}>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                        <span style={{ width: 16, height: 6, borderRadius: 9, background: "#7cb4e4" }} /> Original
                      </span>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                        <span style={{ width: 16, height: 6, borderRadius: 9, background: "#83ebd1" }} /> T = {formatTemperatureValue(temperature)} ({tempDesc.direction})
                      </span>
                    </div>

                    <div style={{ display: "grid", gap: 18 }}>
                      {freshTempItems.map((item) => (
                        <div key={item.label} style={{ display: "grid", gridTemplateColumns: "minmax(92px, 140px) 1fr 60px", gap: 10, alignItems: "center" }}>
                          <strong style={{ fontSize: 15 }}>{item.label}</strong>
                          <div style={{ display: "grid", gap: 6 }}>
                            <div className="calib-bar-track">
                              <span style={{ width: `${Math.max(2, item.before * 100)}%`, background: "#7cb4e4" }} />
                            </div>
                            <div className="calib-bar-track">
                              <span style={{ width: `${Math.max(2, item.after * 100)}%`, background: "#83ebd1" }} />
                            </div>
                          </div>
                          <div style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontSize: 13.5, lineHeight: 1.45 }}>
                            <div style={{ color: "#7cb4e4" }}>{formatPct(item.before, 1)}</div>
                            <div style={{ color: "#83ebd1" }}>{formatPct(item.after, 1)}</div>
                          </div>
                        </div>
                      ))}
                    </div>

                    <small style={{ color: "#b6c7cf", display: "block", marginTop: 18 }}>
                      {tempDesc.calibrationCaveat} Live backend computation via <code>/api/v2/lab/temperature</code> (log-probability space).
                    </small>
                  </div>
                )}

                {stage === "conformal" && (
                  <div className="showcase-dark-panel">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
                      <div>
                        <span className="prov-tag theory" style={{ color: "#e5eef0", background: "rgba(182,199,207,0.14)", borderColor: "rgba(182,199,207,0.3)", marginBottom: 10 }}>
                          Distinct illustrative APS score space (not 91/6/2/1 probs)
                        </span>
                        <h2 className="showcase-panel-h2">Which labels belong?</h2>
                        <p className="showcase-panel-sub">
                          Tamil group &nbsp;/&nbsp; Target {confDesc.targetPct}% (α = {confDesc.alpha}) &nbsp;/&nbsp; Achieved coverage: Unavailable
                        </p>
                      </div>
                      <div style={{ display: "flex", gap: 6 }}>
                        {[0.8, 0.9, 0.95].map((cov) => (
                          <button
                            key={cov}
                            type="button"
                            className={`btn btn-sm ${Math.abs(targetCov - cov) < 0.01 ? "btn-primary" : "btn-dark"}`}
                            aria-pressed={Math.abs(targetCov - cov) < 0.01}
                            onClick={() => setTargetCov(cov)}
                          >
                            {Math.round(cov * 100)}%
                          </button>
                        ))}
                      </div>
                    </div>

                    <div className="conformal-space">
                      <div className="conformal-threshold-line" style={{ left: `${qCutoff * 100}%` }}>
                        <span>q = {qCutoff.toFixed(2)}</span>
                      </div>
                      {CONFORMAL_SCORES.map((pt) => {
                        const included = pt.score <= qCutoff + 1e-9;
                        return (
                          <div
                            key={pt.id}
                            className={`conformal-bubble${included ? " in" : " out"}`}
                            style={{ left: `${pt.xPct}%`, top: `${pt.yPct}%`, width: pt.size, height: pt.size }}
                          >
                            <small className="conformal-bubble-lbl">
                              {pt.short} · {included ? "In" : "Out"}
                            </small>
                            <strong>{pt.score.toFixed(2)}</strong>
                          </div>
                        );
                      })}
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, color: "#8ca0ae", marginTop: 8 }}>
                      <span>0</span>
                      <span>Nonconformity score (lower = more plausible)</span>
                      <span>1</span>
                    </div>
                    <p style={{ margin: "14px 0 0", fontSize: 15 }}>
                      <span style={{ color: "#b6c7cf" }}>Illustrative 3-label set at target {confDesc.targetPct}%: &nbsp;</span>
                      <strong>{`{ ${includedNames.join(", ")} }`}</strong>
                      {confRes && Math.abs(confRes.target_coverage - targetCov) < 1e-3 && (
                        <span style={{ color: "#8ca0ae", fontSize: 12.5, display: "block", marginTop: 4 }}>
                          Backend 5-class APS check (61/24/10/3/2, synthetic n={confRes.synthetic_calibration_n}): q̂ = {confRes.q_hat_synthetic ?? "Insufficient n"} · set = {`{ ${confRes.prediction_set.join(", ")} }`}
                        </span>
                      )}
                    </p>
                  </div>
                )}

                {stage === "decisions" && (
                  <div className="showcase-dark-panel">
                    <div>
                      <span className="prov-tag synthetic" style={{ marginBottom: 10 }}>
                        Same ₹10,000 Tamil transfer (top score 91%)
                      </span>
                      <h2 className="showcase-panel-h2">One input, three policies</h2>
                      <p className="showcase-panel-sub">Tamil transfer &nbsp;/&nbsp; Synthetic top score: 91% (same as Stages 02 &amp; 03)</p>
                    </div>

                    <div className="junction-diagram">
                      <div className="junction-score">
                        <strong>91%</strong>
                        <small>Raw score</small>
                      </div>
                      <div className="junction-branches">
                        <div className="junction-row">
                          <span className="junction-dot" style={{ background: "#49bfa3" }} />
                          <div>
                            <strong>Fixed cutoff</strong>
                            <small style={{ color: "#83ebd1" }}>91% clears 90%</small>
                          </div>
                          <DecisionPill outcome="Accept" floating />
                        </div>
                        <div className="junction-row">
                          <span className="junction-dot" style={{ background: "#f08f86" }} />
                          <div>
                            <strong>Language-aware</strong>
                            <small style={{ color: "#f08f86" }}>91% falls below 94%</small>
                          </div>
                          <DecisionPill outcome="Escalate" floating />
                        </div>
                        <div className="junction-row">
                          <span className="junction-dot" style={{ background: "#f2be6b" }} />
                          <div>
                            <strong>Mondrian APS</strong>
                            <small style={{ color: "#f2be6b" }}>Two plausible intents</small>
                          </div>
                          <DecisionPill outcome="Clarify" floating />
                        </div>
                      </div>
                    </div>

                    <small style={{ color: "#8ca0ae", display: "block", marginTop: 18 }}>
                      These rules are alternatives evaluated independently. None is a required input to the next.
                    </small>
                  </div>
                )}
              </>
            )}
          </div>

          {/* RIGHT DESCRIPTION COLUMN */}
          <div className="showcase-meta">
            <span className="eyebrow" style={{ color: "#83ebd1", letterSpacing: "0.08em" }}>
              CONCEPT STUDY &nbsp;/&nbsp; 0{stageIdx + 1} OF 05
            </span>
            <h1 className="showcase-title">{stageMeta.title}</h1>
            <p className="showcase-copy">{metaCopy}</p>
            <button type="button" className="btn btn-primary" onClick={stageAction}>
              {stageCta} <ArrowRightIcon size={17} />
            </button>
            <p style={{ margin: "12px 0 0", fontSize: 13.5, color: "#8ca0ae" }}>{t.syntheticCaption}</p>
          </div>
        </div>

        {/* Bottom Controls Bar */}
        <div className="showcase-bottom-bar">
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            {(stage === "prism" || useWebGL) && (
              <>
                {!useWebGL && (
                  <>
                    <button type="button" className="showcase-ctrl-btn" onClick={() => setRotY((r) => Math.max(-45, r - 15))}>
                      {t.rotateLeft}
                    </button>
                    <button type="button" className="showcase-ctrl-btn" onClick={() => setRotY((r) => Math.min(45, r + 15))}>
                      {t.rotateRight}
                    </button>
                  </>
                )}
                <button type="button" className="showcase-ctrl-btn" onClick={() => setZoom((z) => Math.min(1.4, Number((z + 0.15).toFixed(2))))}>
                  {t.zoomIn}
                </button>
                <button type="button" className="showcase-ctrl-btn" onClick={() => setZoom((z) => Math.max(0.75, Number((z - 0.15).toFixed(2))))}>
                  {t.zoomOut}
                </button>
                <button type="button" className="showcase-ctrl-btn" onClick={resetView}>
                  {t.resetView}
                </button>
              </>
            )}
            {webglSupported && (
              <button type="button" className="showcase-ctrl-btn" onClick={() => setUseWebGL((v) => !v)}>
                {useWebGL ? t.view2D : t.view3D}
              </button>
            )}
            {!webglSupported && (
              <span style={{ fontSize: 12.5, color: "#8ca0ae" }}>WebGL unavailable — showing Figma 2D study</span>
            )}
            {stage !== "prism" && !useWebGL && (
              <button type="button" className="showcase-ctrl-btn" onClick={() => setStageIdx(0)}>
                {t.resetView}
              </button>
            )}
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            style={{ color: "#83ebd1" }}
            onClick={() => onNavigate("/languages")}
          >
            {t.languageLabel}: {uiLocale === "hi-IN" ? "हिन्दी" : uiLocale === "kn-IN" ? "ಕನ್ನಡ" : uiLocale === "en-US" ? "English" : "தமிழ்"} &nbsp;↗
          </button>
        </div>
      </div>
    </main>
  );
}
