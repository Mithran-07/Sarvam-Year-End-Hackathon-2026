import { useState } from "react";
import { DEMO_MEDIA_CONFIG } from "../data/mediaConfig";
import { getUiCopy } from "../lib/i18n";
import type { AppRoute, DecisionOutcome } from "../types/v2";
import {
  ArrowRightIcon,
  DecisionPill,
  OrbitIcon,
  PlayCircleIcon,
  PrismSpectrumIcon,
} from "../components/Primitives";

const HERO_LANGS = [
  { code: "ta-IN", label: "தமிழ்", left: 33, top: 99, y: 112, endX: 256, endY: 205 },
  { code: "hi-IN", label: "हिन्दी", left: 49, top: 187, y: 200, endX: 274, endY: 233 },
  { code: "kn-IN", label: "ಕನ್ನಡ", left: 44, top: 275, y: 288, endX: 290, endY: 260 },
  { code: "en-US", label: "English", left: 24, top: 363, y: 376, endX: 306, endY: 288 },
];

const HERO_OUTCOMES: Array<{
  outcome: DecisionOutcome;
  top: number;
  startX: number;
  startY: number;
  endY: number;
  color: string;
}> = [
  { outcome: "Accept", top: 88, startX: 468, startY: 208, endY: 111, color: "#087f70" },
  { outcome: "Clarify", top: 225, startX: 444, startY: 258, endY: 248, color: "#c27a1a" },
  { outcome: "Escalate", top: 362, startX: 414, startY: 306, endY: 385, color: "#bd5146" },
];

export function HomeScreen({
  uiLocale,
  onChangeLocale,
  onNavigate,
  onOpenPoster,
}: {
  uiLocale: string;
  onChangeLocale: (loc: string) => void;
  onNavigate: (r: AppRoute) => void;
  onOpenPoster: () => void;
}) {
  const [scenarioKey, setScenarioKey] = useState<"transfer" | "travel" | "support">("transfer");
  const copy = getUiCopy(uiLocale);
  const t = copy.home;

  const scenarios: Record<
    "transfer" | "travel" | "support",
    {
      label: string;
      request: string;
      reason: string;
      choices: Array<{ outcome: DecisionOutcome; text: string }>;
    }
  > = {
    transfer: {
      label: t.tabTransfer,
      request: t.scenarios.transfer.request,
      reason: t.scenarios.transfer.reason,
      choices: [
        { outcome: "Accept", text: t.scenarios.transfer.choices[0] },
        { outcome: "Clarify", text: t.scenarios.transfer.choices[1] },
        { outcome: "Escalate", text: t.scenarios.transfer.choices[2] },
      ],
    },
    travel: {
      label: t.tabTravel,
      request: t.scenarios.travel.request,
      reason: t.scenarios.travel.reason,
      choices: [
        { outcome: "Accept", text: t.scenarios.travel.choices[0] },
        { outcome: "Clarify", text: t.scenarios.travel.choices[1] },
        { outcome: "Escalate", text: t.scenarios.travel.choices[2] },
      ],
    },
    support: {
      label: t.tabSupport,
      request: t.scenarios.support.request,
      reason: t.scenarios.support.reason,
      choices: [
        { outcome: "Accept", text: t.scenarios.support.choices[0] },
        { outcome: "Clarify", text: t.scenarios.support.choices[1] },
        { outcome: "Escalate", text: t.scenarios.support.choices[2] },
      ],
    },
  };

  const activeScenario = scenarios[scenarioKey];

  return (
    <main>
      {/* Hero — Exact Figma 3:43 Composition */}
      <section className="hero-section">
        <div className="container hero-layout">
          <div className="hero-copy">
            <div className="hero-eyebrow">
              <PrismSpectrumIcon />
              <span>{t.eyebrow}</span>
            </div>

            <h1 className="hero-headline">
              <span className="hero-line">{t.heroLine1}</span>
              <span className="hero-line">
                {t.heroWhenTo ? `${t.heroWhenTo} ` : ""}<em>{t.heroAct}</em>, <em>{t.heroAsk}</em>,
              </span>
              <span className="hero-line">
                {t.heroOr} <em>{t.heroEscalate}</em>.
              </span>
            </h1>

            <p className="hero-lead">{t.heroLead}</p>

            <div className="hero-cta-row">
              <button type="button" className="btn btn-primary hero-cta-primary" onClick={() => onNavigate("/playground")}>
                {copy.nav.tryViveka} <ArrowRightIcon size={19} />
              </button>
              {DEMO_MEDIA_CONFIG.publicFilmUrl ? (
                <a
                  href={DEMO_MEDIA_CONFIG.publicFilmUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-outline hero-cta-demo"
                  aria-label={`${t.watchDemo} (opens public demo film on Google Drive in a new tab)`}
                >
                  <PlayCircleIcon size={21} />
                  <span>{t.watchDemo}</span>
                  <span aria-hidden="true" style={{ fontSize: 14, opacity: 0.78 }}>↗</span>
                </a>
              ) : (
                <button type="button" className="btn btn-outline hero-cta-demo" onClick={onOpenPoster}>
                  <PlayCircleIcon size={21} />
                  <span>{t.watchDemo}</span>
                </button>
              )}
              <button type="button" className="hero-guided-link" onClick={() => onNavigate("/demo")}>
                {t.guidedTour} &nbsp;↗
              </button>
            </div>
          </div>

          {/* Desktop 740x506 exact Figma Language-to-Judgment Optical Diagram */}
          <div className="hero-diagram-wrap" aria-label="Language inputs flowing through the Viveka optical prism to Accept, Clarify, and Escalate outcomes">
            <div className="hero-diagram">
              <div className="hero-prism-layer">
                <img
                  src="/assets/images/prism-optical-study.png"
                  alt="Viveka AI four-facet emerald optical prism"
                  className="hero-prism-img hero-prism-light"
                />
                <img
                  src="/assets/images/prism-optical-study-dark.png"
                  alt=""
                  aria-hidden="true"
                  className="hero-prism-img hero-prism-dark"
                />
              </div>

              <svg
                className="hero-pathways-svg"
                viewBox="0 0 740 506"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                aria-hidden="true"
              >
                {HERO_LANGS.map((l, idx) => {
                  const active = uiLocale === l.code;
                  const c1x = 175;
                  const c2x = 210;
                  return (
                    <g
                      key={l.code}
                      className="hero-input-stream"
                      style={{ animationDelay: `${idx * 0.14}s` }}
                    >
                      <path
                        d={`M 96 ${l.y} C ${c1x} ${l.y}, ${c2x} ${l.endY}, ${l.endX} ${l.endY}`}
                        stroke={active ? "#087f70" : "#5e9e97"}
                        strokeWidth={active ? "2" : "1.5"}
                        strokeDasharray="3.5 4.5"
                        strokeLinecap="round"
                        opacity={active ? "0.95" : "0.62"}
                      />
                      <circle
                        cx="96"
                        cy={l.y}
                        r={active ? "4.5" : "3.5"}
                        fill={active ? "#087f70" : "#6ca8a1"}
                      />
                    </g>
                  );
                })}

                {HERO_OUTCOMES.map((o) => (
                  <g key={o.outcome}>
                    <path
                      d={`M ${o.startX} ${o.startY} C 520 ${o.startY}, 530 ${o.endY}, 584 ${o.endY}`}
                      stroke={o.color}
                      strokeWidth="1.65"
                      strokeLinecap="round"
                      opacity="0.72"
                    />
                    <circle
                      cx={o.startX}
                      cy={o.startY}
                      r="5"
                      fill="#faf9f5"
                      stroke={o.color}
                      strokeWidth="1.6"
                    />
                    <circle cx="584" cy={o.endY} r="3.5" fill={o.color} />
                  </g>
                ))}
              </svg>

              {HERO_LANGS.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  className={`hero-diagram-lang${uiLocale === l.code ? " active" : ""}`}
                  style={{ left: l.left, top: l.top }}
                  onClick={() => onChangeLocale(l.code)}
                  aria-pressed={uiLocale === l.code}
                >
                  {l.label}
                </button>
              ))}

              {HERO_OUTCOMES.map((o) => (
                <button
                  key={o.outcome}
                  type="button"
                  className="hero-diagram-outcome"
                  style={{ left: 597, top: o.top }}
                  onClick={() => onNavigate("/lab")}
                >
                  <DecisionPill outcome={o.outcome} floating label={copy.decisions[o.outcome]} />
                </button>
              ))}

              <button
                type="button"
                className="hero-explore-prism"
                onClick={() => onNavigate("/showcase")}
              >
                <OrbitIcon size={19} />
                <span>{t.explorePrism}</span>
              </button>
            </div>
          </div>

          {/* Mobile clean stacked hero diagram (Figma 3:17984) */}
          <div className="hero-mobile-diagram">
            <div className="hero-mobile-langs">
              {HERO_LANGS.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  className={`hero-lang-btn${uiLocale === l.code ? " active" : ""}`}
                  onClick={() => onChangeLocale(l.code)}
                >
                  {l.label}
                </button>
              ))}
            </div>
            <img
              src="/assets/images/prism-optical-study.png"
              alt="Viveka AI four-facet emerald optical prism"
              className="hero-mobile-prism hero-prism-light"
            />
            <img
              src="/assets/images/prism-optical-study-dark.png"
              alt=""
              aria-hidden="true"
              className="hero-mobile-prism hero-prism-dark"
            />
            <div className="hero-mobile-outcomes">
              {HERO_OUTCOMES.map((o) => (
                <button
                  key={o.outcome}
                  type="button"
                  className="hero-diagram-outcome-inline"
                  onClick={() => onNavigate("/lab")}
                >
                  <DecisionPill outcome={o.outcome} floating label={copy.decisions[o.outcome]} />
                </button>
              ))}
            </div>
            <button
              type="button"
              className="hero-mobile-story-cta"
              onClick={() => onNavigate("/stories/transfer")}
            >
              <span>{t.sec3Title}</span>
              <ArrowRightIcon size={18} />
            </button>
          </div>
        </div>
      </section>

      {/* Section 01 — Distinct White Band (Figma 3:46) */}
      <section className="section-white">
        <div className="container scenario-grid">
          <div>
            <p className="section-kicker">{t.sec1Kicker}</p>
            <h2 className="section-heading">
              {t.sec1Heading1}
              <br />
              {t.sec1Heading2}
            </h2>

            <div className="scenario-tabs" role="tablist" aria-label="Try a scenario">
              {(["transfer", "travel", "support"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  role="tab"
                  aria-selected={scenarioKey === k}
                  className={`scenario-tab${scenarioKey === k ? " active" : ""}`}
                  onClick={() => setScenarioKey(k)}
                >
                  {scenarios[k].label}
                </button>
              ))}
            </div>

            <p className="scenario-quote">{activeScenario.request}</p>
            <p className="scenario-reason">{activeScenario.reason}</p>
          </div>

          <div className="scenario-panel">
            {activeScenario.choices.map((c) => (
              <button
                key={c.outcome}
                type="button"
                className="scenario-choice-row"
                onClick={() => onNavigate("/playground")}
              >
                <DecisionPill outcome={c.outcome} floating label={copy.decisions[c.outcome]} />
                <span className="scenario-choice-text">{c.text}</span>
                <span className="scenario-choice-arrow" aria-hidden="true">↗</span>
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Section 02 — Product Demo Band (Figma #142332 Navy) */}
      <section className="home-section band-navy">
        <div className="container demo-band-grid">
          <div>
            <p className="section-kicker-light">{t.sec2Kicker}</p>
            <h2 className="demo-band-title">
              {t.sec2Title1}
              <br />
              {t.sec2Title2}
            </h2>
            <p className="demo-band-lead">{t.sec2Lead}</p>
            <button type="button" className="btn btn-white" onClick={() => onNavigate("/demo")}>
              {t.startGuidedDemo} <ArrowRightIcon size={18} />
            </button>
          </div>

          <div className="poster-card">
            <img src="/assets/images/film-poster.png" alt="Viveka AI film preview poster showing a railway station at sunset" />
            <div className="poster-overlay">
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ fontSize: 16, fontWeight: 700, letterSpacing: "-0.02em" }}>Viveka AI</span>
              </div>
              <p className="poster-headline">
                {t.footerTagline}
              </p>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  {DEMO_MEDIA_CONFIG.publicFilmUrl && (
                    <a
                      href={DEMO_MEDIA_CONFIG.publicFilmUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-white btn-sm"
                      aria-label={`${t.watchDemo} (opens public demo film on Google Drive in a new tab)`}
                    >
                      <PlayCircleIcon size={18} />
                      {t.watchDemo} ↗
                    </a>
                  )}
                  <button type="button" className="btn btn-dark btn-sm" onClick={onOpenPoster}>
                    {t.viewPoster}
                  </button>
                </div>
                <span style={{ fontSize: 13, letterSpacing: "0.06em", color: "#fff" }}>{t.filmPending}</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 03 — Flagship Playable Story Banner (Figma 3:569) */}
      <section className="story-full-band">
        <img
          src="/assets/images/story-transfer-s1.png"
          alt="Illustrated dusk scene in Chennai for The ₹10,000 Misunderstanding story"
          className="story-full-bg"
        />
        <div className="story-full-scrim" />
        <div className="container story-full-content">
          <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
            <PlayCircleIcon size={20} />
            <span className="section-kicker-light" style={{ margin: 0 }}>{t.sec3Kicker}</span>
            <span style={{ fontSize: 14, color: "#b6c7cf" }}>{t.sec3Meta}</span>
          </div>
          <h2 className="story-full-title">{t.sec3Title}</h2>
          <p className="story-full-lead">{t.sec3Lead}</p>
          <button type="button" className="btn btn-white" onClick={() => onNavigate("/stories/transfer")}>
            <PlayCircleIcon size={19} />
            {t.playStory}
          </button>
        </div>
      </section>

      {/* Experiment with uncertainty (Figma 3:47) */}
      <section className="home-section">
        <div className="container">
          <h2 className="section-heading" style={{ marginBottom: 28 }}>{t.expHeading}</h2>
          <div className="explore-bento">
            <button type="button" className="explore-preview-card" onClick={() => onNavigate("/lab")}>
              <div className="preview-visual" style={{ background: "#142332", alignItems: "flex-end", gap: 6 }}>
                {[12, 18, 26, 36, 48, 42, 54, 68, 84, 96, 86, 78, 64, 52, 40, 28, 18].map((h, i) => (
                  <span
                    key={i}
                    style={{
                      flex: 1,
                      maxWidth: 14,
                      height: `${h}%`,
                      borderRadius: "4px 4px 0 0",
                      background: i >= 9 ? "#83ebd1" : "#4a6173",
                    }}
                  />
                ))}
              </div>
              <strong style={{ fontSize: 22, letterSpacing: "-0.02em" }}>{t.expLabTitle} &nbsp;↗</strong>
              <span style={{ color: "var(--secondary)", fontSize: 15.5 }}>{t.expLabSub}</span>
            </button>

            <button type="button" className="explore-preview-card" onClick={() => onNavigate("/languages")}>
              <div className="preview-visual explore-lang-preview">
                <span className="lang-g-accent">அ</span>
                <span className="lang-g-ink">अ</span>
                <span className="lang-g-accent">ಅ</span>
                <span className="lang-g-ink">A</span>
              </div>
              <strong style={{ fontSize: 22, letterSpacing: "-0.02em" }}>{t.expLangTitle} &nbsp;↗</strong>
              <span style={{ color: "var(--secondary)", fontSize: 15.5 }}>{t.expLangSub}</span>
            </button>
          </div>

          <div className="explore-quick-links">
            {(
              [
                ["/playground", `${copy.nav.playground} ↗`],
                ["/stories", `${copy.nav.stories} ↗`],
                ["/showcase", `${copy.nav.showcase} ↗`],
                ["/voice", `${copy.nav.voice} ↗`],
              ] as Array<[AppRoute, string]>
            ).map(([r, label]) => (
              <button key={r} type="button" className="explore-quick-link" onClick={() => onNavigate(r)}>
                {label}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* What makes a prediction reliable? */}
      <section className="section-white" style={{ borderTop: "1px solid var(--rule)" }}>
        <div className="container">
          <h2 className="section-heading" style={{ fontSize: "clamp(30px, 3.2vw, 42px)" }}>
            {t.pillarsHeading}
          </h2>
          <div className="pillars-grid">
            {t.pillars.map((p) => (
              <div key={p.tag}>
                <span className="section-kicker" style={{ marginBottom: 8 }}>{p.tag}</span>
                <h3 style={{ margin: "6px 0 8px", fontSize: 19, letterSpacing: "-0.02em" }}>{p.title}</h3>
                <p style={{ margin: 0, color: "var(--secondary)", fontSize: 14.5, lineHeight: 1.55 }}>{p.body}</p>
              </div>
            ))}
          </div>
          <button type="button" className="btn btn-primary" onClick={() => onNavigate("/research")}>
            {t.viewResearch} <ArrowRightIcon size={17} />
          </button>
        </div>
      </section>
    </main>
  );
}
