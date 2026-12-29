import { useEffect, useState } from "react";
import { DEMO_MEDIA_CONFIG } from "../data/mediaConfig";
import { VivekaMark } from "./Primitives";

export function DemoPosterModal({
  open,
  onClose,
  onStartGuidedDemo,
}: {
  open: boolean;
  onClose: () => void;
  onStartGuidedDemo: () => void;
}) {
  const [showTranscript, setShowTranscript] = useState(false);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Product film preview — Viveka AI"
      onClick={onClose}
    >
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="poster-card" style={{ borderRadius: 0, border: 0, maxWidth: "none" }}>
          <img src={DEMO_MEDIA_CONFIG.posterUrl} alt="Viveka AI product film preview artwork — railway station at dusk" />
          <div className="poster-overlay">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <VivekaMark size={36} light />
                <div>
                  <strong style={{ display: "block", fontSize: 18 }}>Viveka AI</strong>
                  <span style={{ fontSize: 11, color: "#d7e3e8" }}>Intelligence with judgment.</span>
                </div>
              </div>
              <button type="button" className="btn btn-dark btn-sm" onClick={onClose} aria-label="Close demo preview">
                Close ✕
              </button>
            </div>

            <div>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>
                PRODUCT FILM / EXTERNAL GOOGLE DRIVE LINK
              </span>
              <h2 style={{ margin: "8px 0 10px", fontSize: "clamp(28px, 4vw, 48px)", lineHeight: 1.06, letterSpacing: "-0.03em" }}>
                Intelligence with judgment.
              </h2>
              <p style={{ margin: "0 0 18px", maxWidth: 520, color: "#e5eef0", fontSize: 14.5, lineHeight: 1.55 }}>
                {DEMO_MEDIA_CONFIG.disclosure}
              </p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
                {DEMO_MEDIA_CONFIG.publicFilmUrl && (
                  <a
                    href={DEMO_MEDIA_CONFIG.publicFilmUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-white"
                  >
                    Watch Demo · 03:00 ↗
                  </a>
                )}
                <button
                  type="button"
                  className="btn btn-dark"
                  onClick={() => {
                    onClose();
                    onStartGuidedDemo();
                  }}
                >
                  Start guided demo · 2½ min
                </button>
              </div>
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, fontSize: 13, color: "#d7e3e8" }}>
              <span>{DEMO_MEDIA_CONFIG.durationLabel} (external)</span>
              <span>No embedded VTT captions</span>
              <button
                type="button"
                className="btn btn-dark btn-sm"
                onClick={() => setShowTranscript((v) => !v)}
              >
                {showTranscript ? "Hide film outline" : "Film outline ↗"}
              </button>
            </div>
          </div>
        </div>

        {showTranscript && (
          <div style={{ padding: 24, borderTop: "1px solid var(--stage-rule)" }}>
            <h3 style={{ margin: "0 0 12px", fontSize: 16 }}>Film overview (not a verbatim transcript)</h3>
            <ul style={{ margin: 0, paddingLeft: 18, color: "#d7e3e8", display: "grid", gap: 8, fontSize: 14 }}>
              {DEMO_MEDIA_CONFIG.transcript.map((item) => (
                <li key={item.time}>
                  <strong>{item.time}</strong> — {item.text}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
