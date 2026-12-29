import { useEffect, useState } from "react";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import type { AppRoute, ResearchEvidenceResponse } from "../types/v2";
import { ArrowRightIcon, DecisionPill, ProvenanceBadge } from "../components/Primitives";

export function ResearchScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const t = getUiCopy(uiLocale).research;
  const [data, setData] = useState<ResearchEvidenceResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    v2Api
      .research()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load research evidence."));
  }, []);

  return (
    <main className="container page-shell">
      <div className="two-col" style={{ alignItems: "center" }}>
        <div>
          <span className="eyebrow">{t.eyebrow}</span>
          <h1 className="page-title">{t.heading}</h1>
          <p className="page-subtitle">
            {t.subtitle}
          </p>
          <div style={{ display: "flex", gap: 10, marginTop: 22, flexWrap: "wrap" }}>
            <button type="button" className="btn btn-primary" onClick={() => onNavigate("/lab")}>
              {t.exploreSynthetic} <ArrowRightIcon />
            </button>
            <button type="button" className="btn btn-outline" onClick={() => onNavigate("/demo")}>
              {t.guidedDemo}
            </button>
          </div>
        </div>

        <div className="stage-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
            <span className="eyebrow" style={{ color: "#83ebd1", fontSize: 11 }}>{t.syntheticNote}</span>
            <button type="button" className="btn btn-ghost btn-sm" style={{ color: "#83ebd1" }} onClick={() => onNavigate("/lab")}>
              {t.compareInLab} ↗
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "auto 1fr", gap: 24, alignItems: "center" }}>
            <div>
              <strong style={{ fontSize: 48, lineHeight: 1, letterSpacing: "-0.04em" }}>91%</strong>
              <small style={{ display: "block", color: "#b6c7cf", marginTop: 4 }}>Raw confidence</small>
            </div>
            <div style={{ display: "grid", gap: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                <div><strong>Fixed threshold</strong><small style={{ display: "block", color: "#b6c7cf" }}>91% clears 90%</small></div>
                <DecisionPill outcome="Accept" />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                <div><strong>Language-aware</strong><small style={{ display: "block", color: "#b6c7cf" }}>91% below 94%</small></div>
                <DecisionPill outcome="Escalate" />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                <div><strong>Mondrian APS</strong><small style={{ display: "block", color: "#b6c7cf" }}>2 plausible intents</small></div>
                <DecisionPill outcome="Clarify" />
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 28, display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", background: "var(--surface-alt)" }}>
        <ProvenanceBadge tag="UNAVAILABLE" label={t.unavailableBadge} />
        <span style={{ fontSize: 14.5, color: "var(--secondary)" }}>
          No verified empirical evaluation runs are attached publicly. <code>APPROVED_PLAN_SHA256 = None</code>. Story and Lab use synthetic data.
        </span>
      </div>

      <nav aria-label="Research sections" className="lab-tabs" style={{ marginTop: 20 }}>
        {[
          ["#research-policies", t.navSections[0]],
          ["#research-protocol", t.navSections[1]],
          ["#research-evidence", t.navSections[2]],
          ["#research-inventory", t.navSections[3]],
          ["#research-references", t.navSections[4]],
        ].map(([href, label]) => (
          <a key={href} href={href} className="chip-btn" style={{ textDecoration: "none" }}>
            {label}
          </a>
        ))}
      </nav>

      {error && (
        <div className="card" style={{ marginTop: 20, borderColor: "var(--escalate-border)" }} role="alert">
          {error}
        </div>
      )}

      {data && (
        <div style={{ display: "grid", gap: 36, marginTop: 32 }}>
          <section id="research-policies">
            <h2 style={{ margin: "0 0 8px", fontSize: 26, letterSpacing: "-0.025em" }}>{t.sec1Title}</h2>
            <p style={{ margin: "0 0 16px", color: "var(--secondary)" }}>
              {t.sec1Sub}
            </p>
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--panel)", borderRadius: 12, overflow: "hidden", border: "1px solid var(--rule)" }}>
                <thead>
                  <tr style={{ background: "var(--surface-alt)", textAlign: "left", fontSize: 13 }}>
                    <th style={{ padding: 14 }}>Policy</th>
                    <th style={{ padding: 14 }}>What it uses</th>
                    <th style={{ padding: 14 }}>Decision &amp; limitation</th>
                  </tr>
                </thead>
                <tbody style={{ fontSize: 14.5 }}>
                  <tr style={{ borderTop: "1px solid var(--rule)" }}>
                    <td style={{ padding: 14, fontWeight: 600 }}>Fixed threshold</td>
                    <td style={{ padding: 14 }}>Single global confidence cutoff</td>
                    <td style={{ padding: 14 }}>Accept at or above cutoff. A common score can behave unevenly across languages.</td>
                  </tr>
                  <tr style={{ borderTop: "1px solid var(--rule)" }}>
                    <td style={{ padding: 14, fontWeight: 600 }}>Language-aware selective</td>
                    <td style={{ padding: 14 }}>Rule fitted per language split</td>
                    <td style={{ padding: 14 }}>Accept or abstain. Report accepted share and error rate on accepted items only.</td>
                  </tr>
                  <tr style={{ borderTop: "1px solid var(--rule)" }}>
                    <td style={{ padding: 14, fontWeight: 600 }}>Mondrian APS</td>
                    <td style={{ padding: 14 }}>Ranked label mass &amp; group calibration quantile</td>
                    <td style={{ padding: 14 }}>Return a set of plausible labels. A separate rule asks for context or review.</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="card" style={{ marginTop: 14, background: "var(--surface-alt)" }}>
              <strong>Temperature scaling is a separate probability-quality ablation</strong>
              <p style={{ margin: "6px 0 0", fontSize: 14, color: "var(--secondary)" }}>
                {data.protocol.secondary_method}. Positive scalar temperature preserves class ranking and argmax; never assume conformal branches require scaled scores.
              </p>
            </div>
          </section>

          <section id="research-protocol">
            <h2 style={{ margin: "0 0 12px", fontSize: 26 }}>{t.sec2Title}</h2>
            <div className="card" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16, fontSize: 14 }}>
              <div><small style={{ color: "var(--secondary)" }}>Primary method</small><div style={{ fontWeight: 600 }}>{data.protocol.conformal_primary_method.toUpperCase()} (comparator: {data.protocol.conformal_comparator_method.toUpperCase()})</div></div>
              <div><small style={{ color: "var(--secondary)" }}>Conformal α (target)</small><div style={{ fontWeight: 600 }}>{data.protocol.conformal_alpha} (sensitivity {data.protocol.conformal_sensitivity_alpha})</div></div>
              <div><small style={{ color: "var(--secondary)" }}>Selective risk target</small><div style={{ fontWeight: 600 }}>{(data.protocol.risk_target * 100).toFixed(1)}% (Wilson upper ≤ {(data.protocol.held_out_wilson_upper * 100).toFixed(1)}%)</div></div>
              <div><small style={{ color: "var(--secondary)" }}>Partitions</small><div style={{ fontWeight: 600 }}>{data.protocol.partition_tier}</div></div>
              <div><small style={{ color: "var(--secondary)" }}>Primary locales</small><div style={{ fontWeight: 600 }}>{data.protocol.primary_languages.join(", ")}</div></div>
              <div><small style={{ color: "var(--secondary)" }}>Pilot call ceiling</small><div style={{ fontWeight: 600 }}>HARD_MAX_CALLS = {data.protocol.hard_max_calls_pilot}</div></div>
            </div>
          </section>

          <section id="research-evidence">
            <h2 style={{ margin: "0 0 12px", fontSize: 26 }}>{t.sec3Title}</h2>
            <div style={{ display: "grid", gap: 10 }}>
              {data.evidence_rows.map((row) => (
                <div key={row.id} className="card" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 14, alignItems: "center", padding: 16 }}>
                  <strong>{row.label}</strong>
                  <ProvenanceBadge tag={row.provenance} />
                  <span style={{ fontSize: 14, color: "var(--secondary)" }}>{row.detail}</span>
                </div>
              ))}
            </div>
          </section>

          <section id="research-inventory">
            <h2 style={{ margin: "0 0 12px", fontSize: 26 }}>{t.sec4Title}</h2>
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", background: "var(--panel)", border: "1px solid var(--rule)", fontSize: 13.5 }}>
                <thead>
                  <tr style={{ background: "var(--surface-alt)", textAlign: "left" }}>
                    <th style={{ padding: 12 }}>Product</th>
                    <th style={{ padding: 12 }}>Model</th>
                    <th style={{ padding: 12 }}>Live verification</th>
                    <th style={{ padding: 12 }}>Calls</th>
                  </tr>
                </thead>
                <tbody>
                  {data.products.map((p) => (
                    <tr key={p.product_id} style={{ borderTop: "1px solid var(--rule)" }}>
                      <td style={{ padding: 12, fontWeight: 600 }}>{p.name}</td>
                      <td style={{ padding: 12 }}><code>{p.model_id}</code></td>
                      <td style={{ padding: 12 }}>{p.status}</td>
                      <td style={{ padding: 12 }}>{p.live_calls ?? "Unavailable"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section id="research-references">
            <h2 style={{ margin: "0 0 6px", fontSize: 26 }}>{t.sec5Title}</h2>
            <p style={{ margin: "0 0 14px", fontSize: 13.5, color: "var(--secondary)" }}>{t.referencesSub}</p>
            {data.reference_items && data.reference_items.length > 0 ? (
              <div style={{ display: "grid", gap: 10 }}>
                {data.reference_items.map((item) => (
                  <article key={item.id} className="card" style={{ padding: 16, display: "grid", gap: 6 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                      <span className="prov-tag theory">{item.topic}</span>
                      {item.url && item.doi ? (
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{ color: "var(--accept)", fontWeight: 600, fontSize: 13, fontFamily: "var(--font-mono)" }}
                        >
                          DOI: {item.doi} ↗
                        </a>
                      ) : (
                        <span style={{ fontSize: 12, color: "var(--secondary)" }}>{t.noCrossrefDoi}</span>
                      )}
                    </div>
                    <p style={{ margin: 0, fontSize: 14.5, fontWeight: 500 }}>{item.citation}</p>
                    <p style={{ margin: 0, fontSize: 13, color: "var(--secondary)" }}>{item.note}</p>
                  </article>
                ))}
              </div>
            ) : (
              <ul style={{ margin: 0, paddingLeft: 20, display: "grid", gap: 6, color: "var(--secondary)", fontSize: 14.5 }}>
                {data.references.map((ref) => (
                  <li key={ref}>{ref}</li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </main>
  );
}
