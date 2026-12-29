import { useEffect, useState } from "react";
import { getUiCopy } from "../lib/i18n";
import type { AppRoute, DecisionOutcome } from "../types/v2";
import { ArrowRightIcon, DecisionPill, VivekaMark } from "../components/Primitives";

const TOTAL = 7;

export function GuidedDemoScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const copy = getUiCopy(uiLocale);
  const t = copy.demo;
  const [stepIdx, setStepIdx] = useState(0);
  const [choice, setChoice] = useState<DecisionOutcome>("Escalate");

  const pct = ((stepIdx + 1) / TOTAL) * 100;

  let bgImage = "/assets/images/judge-transfer-transit.png";
  if (stepIdx === 1) bgImage = "/assets/images/story-transfer-s1.png";
  if (stepIdx === 4 && choice === "Accept") bgImage = "/assets/images/story-accept-man.png";
  if (stepIdx === 4 && choice === "Clarify") bgImage = "/assets/images/story-transfer-s1.png";
  if (stepIdx === 4 && choice === "Escalate") bgImage = "/assets/images/story-review-s6.png";

  const showBg = stepIdx <= 4;

  const ctaLabel = t.ctas[stepIdx];

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "Escape") onNavigate("/");
      else if (e.key === "ArrowRight") setStepIdx((i) => Math.min(TOTAL - 1, i + 1));
      else if (e.key === "ArrowLeft") setStepIdx((i) => Math.max(0, i - 1));
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onNavigate]);

  return (
    <div className="tour-shell">
      {/* Exact Figma Tour Header with Viveka AI Lockup */}
      <div className="tour-header">
        <button
          type="button"
          className="brand-lockup"
          onClick={() => onNavigate("/")}
          aria-label="Viveka AI — Exit tour and go home"
        >
          <VivekaMark size={34} />
          <span className="brand-wordmark">
            <strong style={{ fontSize: 20 }}>Viveka AI</strong>
            <span style={{ fontSize: 8.5 }}>{copy.home.footerTagline}</span>
          </span>
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 14, color: "var(--secondary)" }}>
          <span>{t.title}</span>
          <span>/</span>
          <span>{t.durationMeta}</span>
        </div>

        <button type="button" className="btn btn-ghost btn-sm" style={{ color: "var(--accept)" }} onClick={() => onNavigate("/")}>
          {t.exit} &nbsp;✕
        </button>
      </div>

      {/* Progress strip */}
      <div style={{ height: 4, background: "rgba(255,255,255,0.12)" }}>
        <div style={{ height: "100%", width: `${pct}%`, background: "#087f70", transition: "width 320ms var(--ease-out)" }} />
      </div>

      <div className="story-stage">
        {showBg && <img className="story-stage-bg" src={bgImage} alt="" aria-hidden="true" />}
        {showBg && <div className="story-stage-scrim" />}

        <div className="story-stage-content">
          {stepIdx === 0 && (
            <div style={{ maxWidth: 660 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>THE ₹10,000 MISUNDERSTANDING &nbsp;/&nbsp; CHENNAI</span>
              <h1 style={{ margin: "14px 0 18px", fontSize: "clamp(40px, 5.4vw, 66px)", lineHeight: 1.04, letterSpacing: "-0.04em" }}>
                <span style={{ color: "#83ebd1" }}>91%</span> confident.
                <br />
                Would you act?
              </h1>
              <div style={{ display: "flex", width: "min(440px, 100%)", height: 8, borderRadius: 99, overflow: "hidden", background: "rgba(255,255,255,0.16)", marginBottom: 20 }}>
                <span style={{ width: "84%", background: "#49bfa3" }} />
                <span style={{ width: "7%", background: "#f2be6b" }} />
              </div>
              <p style={{ margin: 0, fontSize: 18, color: "#d7e3e8", maxWidth: 520 }}>
                The AI thinks a transfer is delayed. Before it gives advice, one question matters: did the money ever leave the sender’s account?
              </p>
            </div>
          )}

          {stepIdx === 1 && (
            <div style={{ maxWidth: 650 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>02 / 07 &nbsp;&nbsp; TAMIL REQUEST</span>
              <h1 style={{ margin: "16px 0 12px", fontSize: "clamp(30px, 4.2vw, 48px)", lineHeight: 1.22 }}>
                “நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.”
              </h1>
              <p style={{ margin: "0 0 12px", fontSize: 20, color: "#e5eef0" }}>
                “The ₹10,000 I sent still hasn’t arrived.”
              </p>
              <p style={{ margin: 0, fontSize: 16, color: "#b6c7cf", maxWidth: 520 }}>
                Notice the sentence never mentions whether the debit succeeded.
              </p>
            </div>
          )}

          {stepIdx === 2 && (
            <div style={{ maxWidth: 620 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>03 / 07 &nbsp;&nbsp; RAW PREDICTION (SYNTHETIC)</span>
              <h1 style={{ margin: "12px 0 18px", fontSize: "clamp(34px, 4.4vw, 52px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                Raw scores hide the risk.
              </h1>
              <div className="tour-method-card" style={{ padding: 24 }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 18 }}><span>Credit delayed</span><strong style={{ color: "#83ebd1" }}>91%</strong></div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 18 }}><span>Debit missing / not initiated</span><strong style={{ color: "#f2be6b" }}>6%</strong></div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 18 }}><span>Other transfer issue</span><strong style={{ color: "#f08f86" }}>3%</strong></div>
              </div>
            </div>
          )}

          {stepIdx === 3 && (
            <div style={{ maxWidth: 980 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>04 / 07 &nbsp;&nbsp; THREE INDEPENDENT POLICIES</span>
              <h1 style={{ margin: "12px 0 8px", fontSize: "clamp(32px, 4.2vw, 48px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                Same 91% score. Three rules.
              </h1>
              <div className="story-policy-grid">
                <div className="story-policy-card">
                  <div><h3 style={{ color: "#83ebd1" }}>Fixed threshold</h3><p>91% clears a 90% global cutoff.</p></div>
                  <DecisionPill outcome="Accept" floating label={copy.decisions.Accept} />
                </div>
                <div className="story-policy-card">
                  <div><h3 style={{ color: "#f08f86" }}>Language-aware</h3><p>91% below illustrative 94% Tamil cutoff.</p></div>
                  <DecisionPill outcome="Escalate" floating label={copy.decisions.Escalate} />
                </div>
                <div className="story-policy-card">
                  <div><h3 style={{ color: "#f2be6b" }}>Mondrian APS</h3><p>Two plausible intents remain in the set.</p></div>
                  <DecisionPill outcome="Clarify" floating label={copy.decisions.Clarify} />
                </div>
              </div>
            </div>
          )}

          {/* Step 05 — Matches Tour 9.png branch view with real scene artwork */}
          {stepIdx === 4 && (
            <div style={{ maxWidth: 620 }}>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 20 }}>
                {(["Accept", "Clarify", "Escalate"] as DecisionOutcome[]).map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    className={`btn btn-sm ${choice === opt ? "btn-primary" : "btn-dark"}`}
                    onClick={() => setChoice(opt)}
                  >
                    {copy.decisions[opt]}
                  </button>
                ))}
              </div>
              <span
                className="eyebrow"
                style={{ color: choice === "Accept" ? "#83ebd1" : choice === "Clarify" ? "#f2be6b" : "#f08f86" }}
              >
                YOU CHOSE &nbsp;/&nbsp; {choice.toUpperCase()}
              </span>
              <h1 style={{ margin: "12px 0 14px", fontSize: "clamp(34px, 4.4vw, 52px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                {choice === "Accept" && "Check the recipient’s side."}
                {choice === "Clarify" && "Ask one focused question."}
                {choice === "Escalate" && "Pause for human review."}
              </h1>
              <p
                style={{
                  margin: "0 0 16px",
                  fontSize: 22,
                  color: choice === "Accept" ? "#83ebd1" : choice === "Clarify" ? "#f2be6b" : "#f08f86",
                }}
              >
                {choice === "Accept" && "“Let’s check whether the receiving bank has credited the transfer.”"}
                {choice === "Clarify" && "“Was ₹10,000 deducted from your account?”"}
                {choice === "Escalate" && "“A reviewer needs to check both sides of this transfer before we advise you.”"}
              </p>
              <p style={{ margin: 0, fontSize: 16, color: "#c9d7de" }}>
                {choice === "Accept" && "Fast when right — misleading if funds never left the sender account."}
                {choice === "Clarify" && "One short reply cleanly separates missing debit from delayed credit."}
                {choice === "Escalate" && "Review may take longer, but avoids acting on a guess. No case has been submitted."}
              </p>
            </div>
          )}

          {/* Step 06 — Matches Tour 5.png */}
          {stepIdx === 5 && (
            <div className="tour-split">
              <div>
                <span className="eyebrow" style={{ color: "#83ebd1" }}>METHODS</span>
                <h1 style={{ margin: "12px 0 16px", fontSize: "clamp(34px, 4.4vw, 52px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                  Test the rule, not just the score.
                </h1>
                <p style={{ margin: 0, fontSize: 17, color: "#c9d7de", maxWidth: 460 }}>
                  Use separate calibration and test examples. Compare the error rate among accepted requests with the share automated. Check prediction-set coverage and size within each language.
                </p>
              </div>
              <div className="tour-method-card">
                <div>
                  <strong style={{ fontSize: 19, color: "#83ebd1" }}>01 &nbsp; Calibration</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>Check confidence against observed outcomes.</p>
                </div>
                <div>
                  <strong style={{ fontSize: 19, color: "#83ebd1" }}>02 &nbsp; Selective prediction</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>Measure error among accepted cases.</p>
                </div>
                <div>
                  <strong style={{ fontSize: 19, color: "#83ebd1" }}>03 &nbsp; Mondrian APS</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>Group coverage assumes exchangeability.</p>
                </div>
              </div>
            </div>
          )}

          {/* Step 07 — Matches Tour 6.png ("What do we actually know?") */}
          {stepIdx === 6 && (
            <div className="tour-split">
              <div>
                <span className="eyebrow" style={{ color: "#83ebd1" }}>EVIDENCE AND LIMITS</span>
                <h1 style={{ margin: "12px 0 16px", fontSize: "clamp(34px, 4.4vw, 52px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                  What do we actually know?
                </h1>
                <p style={{ margin: "0 0 20px", fontSize: 17, color: "#c9d7de", maxWidth: 460 }}>
                  The scenario shows how policies can disagree. It does not establish accuracy, achieved coverage or a reduction in losses.
                </p>
                <button type="button" className="btn btn-ghost" style={{ color: "#83ebd1", paddingLeft: 0 }} onClick={() => onNavigate("/playground")}>
                  Try the Playground instead &nbsp;↗
                </button>
              </div>
              <div className="tour-method-card">
                <div>
                  <strong style={{ fontSize: 19, color: "#83ebd1" }}>Synthetic demonstration</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>All scores and policy cutoffs in this tour.</p>
                </div>
                <div>
                  <strong style={{ fontSize: 19, color: "#7cb4e4" }}>Theoretical explanation</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>Conditional on the stated assumptions.</p>
                </div>
                <div>
                  <strong style={{ fontSize: 19, color: "#f2be6b" }}>Empirical evidence unavailable</strong>
                  <p style={{ margin: "6px 0 0", color: "#c9d7de", fontSize: 14.5 }}>No verified evaluation artifacts supplied.</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Exact Figma Tour Footer */}
      <div className="tour-footer">
        <div style={{ display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
          <strong style={{ color: "var(--accept)", fontFamily: "var(--font-mono)" }}>0{stepIdx + 1} / 07</strong>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            disabled={stepIdx === 0}
            onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
          >
            ← {t.previous}
          </button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setStepIdx(0)}>
            {t.restart}
          </button>
          {stepIdx < 6 && (
            <button type="button" className="btn btn-ghost btn-sm" style={{ color: "var(--accept)" }} onClick={() => setStepIdx(6)}>
              {t.skipToEvidence} &nbsp;↗
            </button>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => onNavigate("/playground")}>
            {t.exploreIndependently}
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              if (stepIdx < TOTAL - 1) setStepIdx(stepIdx + 1);
              else onNavigate("/research");
            }}
          >
            {ctaLabel} <ArrowRightIcon size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
