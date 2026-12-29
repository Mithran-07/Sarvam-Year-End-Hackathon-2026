import { useCallback, useEffect, useRef, useState } from "react";
import { STORY_LIBRARY } from "../data/stories";
import { v2Api } from "../lib/api";
import { getUiCopy } from "../lib/i18n";
import {
  STORY_SCENE_DURATIONS_SEC,
  STORY_SCENE_OFFSETS_SEC,
  STORY_TOTAL_DURATION_SEC,
  formatMmSs,
  getSceneEndSec,
  getSceneStartSec,
} from "../lib/scientificHelpers";
import type { AppRoute, DecisionOutcome, StoryState } from "../types/v2";
import { ArrowRightIcon, DecisionPill } from "../components/Primitives";

const SPEEDS = [0.5, 1, 1.5, 2] as const;

const CAPTIONS_EN = [
  "The sender reports a missing transfer. The recipient's side is still unknown.",
  "The AI favors a delayed credit. It hasn't verified either account.",
  "Did the money leave the sender's account? Did it reach the recipient?",
  "Three independent rules assess the same prediction.",
  "Choose a response. No money will move.",
  "A high score alone cannot tell us which response is right.",
];

const CAPTIONS_TA = [
  "அனுப்பியவர் பணம் வரவில்லை என்று கூறுகிறார். கணக்கில் இருந்து பணம் கழிக்கப்பட்டதா என்பது தெரியவில்லை.",
  "AI தாமதமான வரவு என்கிறது; ஆனால் எந்தக் கணக்கும் சரிபார்க்கப்படவில்லை.",
  "அனுப்பியவர் கணக்கிலிருந்து பணம் கழிக்கப்பட்டதா? பெறுநருக்குச் சேர்ந்ததா?",
  "மூன்று சுயாதீனக் கொள்கைகள் ஒரே கணிப்பை மதிப்பிடுகின்றன.",
  "ஒரு பதிலைத் தேர்வு செய்யுங்கள். உண்மையான பணப் பரிமாற்றம் இல்லை.",
  "அதிக மதிப்பெண் மட்டுமே சரியான முடிவைத் தீர்மானிக்க முடியாது.",
];

const CAPTIONS_HI = [
  "भेजने वाले ने गायब ट्रांसफ़र की शिकायत की। प्राप्तकर्ता की स्थिति अभी अज्ञात है।",
  "AI देर से क्रेडिट होने को प्राथमिकता देता है। उसने किसी भी खाते की जाँच नहीं की है।",
  "क्या पैसा भेजने वाले के खाते से कटा? क्या वह प्राप्तकर्ता तक पहुँचा?",
  "तीन स्वतंत्र नियम एक ही पूर्वानुमान का मूल्यांकन करते हैं।",
  "एक प्रतिक्रिया चुनें। कोई वास्तविक पैसा नहीं भेजा जाएगा।",
  "केवल उच्च स्कोर यह नहीं बता सकता कि कौन-सी प्रतिक्रिया सही है।",
];

const CAPTIONS_KN = [
  "ಕಳುಹಿಸಿದವರು ವರ್ಗಾವಣೆ ಕಾಣೆಯಾಗಿದೆ ಎಂದು ತಿಳಿಸಿದ್ದಾರೆ. ಸ್ವೀಕರಿಸುವವರ ಬದಿಯ ಮಾಹಿತಿ ಇನ್ನೂ ತಿಳಿದಿಲ್ಲ.",
  "AI ತಡವಾದ ಜಮೆಗೆ ಆದ್ಯತೆ ನೀಡುತ್ತದೆ. ಆದರೆ ಅದು ಯಾವುದೇ ಖಾತೆಯನ್ನು ಪರಿಶೀಲಿಸಿಲ್ಲ.",
  "ಹಣ ಕಳುಹಿಸಿದವರ ಖಾತೆಯಿಂದ ಕಡಿತವಾಯಿತೇ? ಅದು ಸ್ವೀಕರಿಸುವವರಿಗೆ ತಲುಪಿತೇ?",
  "ಮೂರು ಸ್ವತಂತ್ರ ನೀತಿಗಳು ಒಂದೇ ಮುನ್ಸೂಚನೆಯನ್ನು ಮೌಲ್ಯಮಾಪನ ಮಾಡುತ್ತವೆ.",
  "ಒಂದು ಪ್ರತಿಕ್ರಿಯೆಯನ್ನು ಆರಿಸಿ. ಯಾವುದೇ ನೈಜ ಹಣ ವರ್ಗಾವಣೆಯಾಗುವುದಿಲ್ಲ.",
  "ಹೆಚ್ಚಿನ ಅಂಕ ಮಾತ್ರ ಯಾವ ಪ್ರತಿಕ್ರಿಯೆ ಸರಿಯಾಗಿದೆ ಎಂದು ಹೇಳಲು ಸಾಧ್ಯವಿಲ್ಲ.",
];

const BRANCH_CAPTIONS: Record<DecisionOutcome, { en: string; ta: string; hi: string; kn: string }> = {
  Accept: {
    en: "Accepting the prediction may send the customer to the wrong checklist.",
    ta: "கணிப்பை ஏற்பது வாடிக்கையாளரை தவறான சரிபார்ப்பிற்கு அனுப்பக்கூடும்.",
    hi: "पूर्वानुमान को स्वीकार करने से ग्राहक गलत जाँच सूची पर जा सकता है।",
    kn: "ಮುನ್ಸೂಚನೆಯನ್ನು ಸ್ವೀಕರಿಸುವುದರಿಂದ ಗ್ರಾಹಕರು ತಪ್ಪು ಪರಿಶೀಲನಾ ಪಟ್ಟಿಗೆ ಹೋಗಬಹುದು.",
  },
  Clarify: {
    en: "One question can separate a missing debit from a delayed credit.",
    ta: "ஒரு கேள்வி தவறான பிடித்தத்தையும் தாமதமான வரவையும் பிரித்தறிய உதவும்.",
    hi: "एक प्रश्न गायब डेबिट और देरी से क्रेडिट के बीच अंतर कर सकता है।",
    kn: "ಒಂದು ಪ್ರಶ್ನೆಯು ಕಾಣೆಯಾದ ಡೆಬಿಟ್ ಮತ್ತು ತಡವಾದ ಜಮೆಯ ನಡುವೆ ವ್ಯತ್ಯಾಸ ತೋರಿಸಬಹುದು.",
  },
  Escalate: {
    en: "Human review takes longer, but avoids acting on a guess.",
    ta: "மனித ஆய்வு நேரம் எடுக்கலாம்; ஆனால் தவறான ஊகத்தில் செயல்படுவதைத் தவிர்க்கும்.",
    hi: "मानव समीक्षा में समय अधिक लगता है, लेकिन अनुमान के आधार पर कार्रवाई टलती है।",
    kn: "ಮಾನವ ಪರಿಶೀಲನೆಗೆ ಹೆಚ್ಚು ಸಮಯ ಬೇಕಾಗುತ್ತದೆ, ಆದರೆ ಊಹೆಯ ಮೇಲೆ ಕ್ರಮ ಕೈಗೊಳ್ಳುವುದನ್ನು ತಪ್ಪಿಸುತ್ತದೆ.",
  },
};

function localeToCaptionLang(uiLocale: string): "en" | "ta" | "hi" | "kn" {
  if (uiLocale === "ta-IN") return "ta";
  if (uiLocale === "hi-IN") return "hi";
  if (uiLocale === "kn-IN") return "kn";
  return "en";
}

export function StoriesLibraryScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const t = getUiCopy(uiLocale).stories;
  const flagship = STORY_LIBRARY[0];
  const planned = STORY_LIBRARY.slice(1);

  return (
    <main className="container page-shell">
      <span className="eyebrow">{t.libraryHeading}</span>
      <h1 className="page-title">{t.libraryHeading}</h1>
      <p className="page-subtitle">{t.librarySub}</p>

      <div className="story-banner" style={{ marginTop: 28 }}>
        <img src={flagship.image} alt="Illustrated dusk Chennai backdrop for The ₹10,000 Misunderstanding" />
        <div className="story-banner-content">
          <span style={{ fontSize: 12, letterSpacing: "0.08em", color: "#83ebd1", fontWeight: 600 }}>
            INTERACTIVE STORY · 6 scenes / {flagship.durationLabel} / {flagship.language} · Synthetic
          </span>
          <h2 style={{ margin: 0, fontSize: "clamp(26px, 3vw, 38px)", lineHeight: 1.12, letterSpacing: "-0.03em" }}>
            {flagship.title}
          </h2>
          <p style={{ margin: 0, color: "#d7e3e8", maxWidth: 460 }}>{flagship.summary}</p>
          <button type="button" className="btn btn-white" onClick={() => onNavigate("/stories/transfer")}>
            {t.playStory}
          </button>
        </div>
      </div>

      <h2 style={{ margin: "44px 0 8px", fontSize: 24, letterSpacing: "-0.02em" }}>{t.moreHeading}</h2>
      <p style={{ margin: 0, color: "var(--secondary)", fontSize: 14.5 }}>{t.moreSub}</p>

      <div className="story-grid">
        {planned.map((story) => (
          <article key={story.id} className="story-card">
            <img src={story.image} alt={`Concept artwork for ${story.title}`} />
            <div className="story-card-body">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12, color: "var(--secondary)" }}>
                <span>{story.language} / {story.category}</span>
                <span style={{ color: "var(--accept)", fontWeight: 600 }}>{story.durationLabel}</span>
              </div>
              <h3 style={{ margin: "2px 0 0", fontSize: 17 }}>{story.title}</h3>
              <p style={{ margin: 0, fontSize: 13.5, color: "var(--secondary)" }}>{story.summary}</p>
              <span className="prov-tag pending" style={{ alignSelf: "flex-start", marginTop: 6 }}>{t.plannedBadge}</span>
            </div>
          </article>
        ))}
      </div>
    </main>
  );
}

export function FlagshipStoryScreen({
  uiLocale = "en-US",
  onNavigate,
}: {
  uiLocale?: string;
  onNavigate: (r: AppRoute) => void;
}) {
  const copy = getUiCopy(uiLocale);
  const t = copy.stories;
  const [sceneIdx, setSceneIdx] = useState(0);
  const [storyState, setStoryState] = useState<StoryState | null>(null);
  const [storyBusy, setStoryBusy] = useState(false);
  const [storyError, setStoryError] = useState<string | null>(null);
  const [selectedOutcome, setSelectedOutcome] = useState<DecisionOutcome | null>(null);
  const [showOutcomeView, setShowOutcomeView] = useState(false);
  const [clarifyReply, setClarifyReply] = useState<"deducted" | "not_deducted" | null>(null);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(1);
  const [elapsedSec, setElapsedSec] = useState<number>(0);
  const [captionLang, setCaptionLang] = useState<"en" | "ta" | "hi" | "kn" | "off">(() => localeToCaptionLang(uiLocale));
  const [captionOffByUser, setCaptionOffByUser] = useState(false);
  const playerRef = useRef<HTMLDivElement | null>(null);
  const lastTickMsRef = useRef<number | null>(null);
  const elapsedRef = useRef<number>(0);
  const advancingRef = useRef(false);

  useEffect(() => {
    if (!captionOffByUser) {
      setCaptionLang(localeToCaptionLang(uiLocale));
    }
  }, [uiLocale, captionOffByUser]);

  const syncState = useCallback((st: StoryState, syncClock = true, outcomeView = false) => {
    setStoryState(st);
    const nextIdx = Math.max(0, Math.min(5, st.scene - 1));
    setSceneIdx(nextIdx);
    setSelectedOutcome(st.choice ?? null);
    setShowOutcomeView(outcomeView);
    if (syncClock) {
      const nextSec = getSceneStartSec(outcomeView ? 4 : nextIdx);
      elapsedRef.current = nextSec;
      setElapsedSec(nextSec);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    v2Api
      .storyStart(controller.signal)
      .then((st) => syncState(st, true, false))
      .catch((err) => {
        if ((err as Error).name !== "AbortError") {
          setStoryError(err instanceof Error ? err.message : "Could not initialize story cursor.");
        }
      });
    return () => controller.abort();
  }, [syncState]);

  const dispatchStep = useCallback(
    async (action: "next" | "back" | "reset" | "choose", choice?: DecisionOutcome, showOutcomeAfterChoose = true) => {
      if (!storyState || storyBusy) return;
      setStoryBusy(true);
      setStoryError(null);
      try {
        const nextSt = await v2Api.storyStep({
          state: storyState,
          action,
          ...(choice ? { choice } : {}),
        });
        const isOutcomeView = action === "choose" && showOutcomeAfterChoose;
        syncState(nextSt, true, isOutcomeView);
        if (action === "reset") {
          setClarifyReply(null);
          setPlaying(false);
        } else if (action === "choose" || nextSt.requires_choice) {
          setPlaying(false);
        }
        return nextSt;
      } catch (err) {
        setStoryError(err instanceof Error ? err.message : "Story transition blocked.");
        return undefined;
      } finally {
        setStoryBusy(false);
      }
    },
    [storyState, storyBusy, syncState],
  );

  // Jump accurately to any reachable chapter (0..4, or 5 only once a decision choice exists)
  const jumpToChapter = useCallback(
    async (targetIdx: number) => {
      if (!storyState || storyBusy) return;
      setPlaying(false);
      setStoryError(null);
      if (targetIdx === 0) {
        await dispatchStep("reset");
        return;
      }
      if (targetIdx === sceneIdx && !showOutcomeView) {
        const startSec = getSceneStartSec(targetIdx);
        elapsedRef.current = startSec;
        setElapsedSec(startSec);
        return;
      }
      if (targetIdx === 4 && showOutcomeView) {
        // Already at scene 6 with a choice; go back to scene 5 decision prompt cleanly
        await dispatchStep("back");
        return;
      }
      if (targetIdx === 5) {
        if (storyState.choice) {
          setShowOutcomeView(false);
          const startSec = getSceneStartSec(5);
          elapsedRef.current = startSec;
          setElapsedSec(startSec);
        }
        return;
      }
      setStoryBusy(true);
      try {
        let cursor = storyState;
        while (cursor.scene - 1 < targetIdx && cursor.scene < 5) {
          cursor = await v2Api.storyStep({ state: cursor, action: "next" });
        }
        while (cursor.scene - 1 > targetIdx && cursor.scene > 1) {
          cursor = await v2Api.storyStep({ state: cursor, action: "back" });
        }
        syncState(cursor, true, false);
        setClarifyReply(null);
      } catch (err) {
        setStoryError(err instanceof Error ? err.message : "Could not jump to chapter.");
      } finally {
        setStoryBusy(false);
      }
    },
    [storyState, storyBusy, sceneIdx, showOutcomeView, dispatchStep, syncState],
  );

  // Real-time synchronized playback clock (D04): advances 1 real second per 1s at 1× speed!
  useEffect(() => {
    if (!playing || showOutcomeView || sceneIdx >= 4 || storyState?.requires_choice) {
      lastTickMsRef.current = null;
      return;
    }
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setPlaying(false);
      return;
    }

    lastTickMsRef.current = performance.now();
    elapsedRef.current = elapsedSec;
    const interval = window.setInterval(() => {
      if (advancingRef.current || storyBusy || !storyState) return;
      const now = performance.now();
      const prev = lastTickMsRef.current ?? now;
      lastTickMsRef.current = now;
      const deltaSec = Math.min(0.5, Math.max(0, (now - prev) / 1000)) * speed;
      const maxAutoSec = getSceneStartSec(4);
      const currentEnd = getSceneEndSec(sceneIdx);
      const nextElapsed = Math.min(maxAutoSec, elapsedRef.current + deltaSec);
      elapsedRef.current = Math.min(maxAutoSec, nextElapsed >= currentEnd - 0.01 ? currentEnd : nextElapsed);
      setElapsedSec(elapsedRef.current);

      if (nextElapsed >= currentEnd - 0.01 && !advancingRef.current) {
        advancingRef.current = true;
        v2Api
          .storyStep({ state: storyState, action: "next" })
          .then((nextSt) => {
            syncState(nextSt, false, false);
            if (nextSt.scene >= 5 || nextSt.requires_choice) {
              setPlaying(false);
            }
          })
          .catch((err) => {
            setPlaying(false);
            setStoryError(err instanceof Error ? err.message : "Story transition blocked.");
          })
          .finally(() => {
            advancingRef.current = false;
          });
      }
    }, 100);

    return () => {
      window.clearInterval(interval);
      lastTickMsRef.current = null;
    };
  }, [playing, speed, sceneIdx, showOutcomeView, storyBusy, storyState, syncState]);

  // Keyboard navigation
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "Escape") {
        onNavigate("/stories");
      } else if (e.key === " ") {
        if (sceneIdx < 4 && !showOutcomeView) {
          e.preventDefault();
          setPlaying((p) => !p);
        }
      } else if (e.key === "ArrowRight") {
        if (sceneIdx < 4 && !showOutcomeView && !storyBusy) {
          setPlaying(false);
          void dispatchStep("next");
        }
      } else if (e.key === "ArrowLeft") {
        if (showOutcomeView && !storyBusy) {
          setPlaying(false);
          void dispatchStep("back");
        } else if (sceneIdx > 0 && !storyBusy) {
          setPlaying(false);
          void dispatchStep("back");
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onNavigate, sceneIdx, showOutcomeView, storyBusy, dispatchStep]);

  const toggleFullscreen = () => {
    if (!playerRef.current) return;
    if (document.fullscreenElement) void document.exitFullscreen();
    else void playerRef.current.requestFullscreen?.();
  };

  // Visual stage index: when inspecting chosen branch outcome, render Scene 5 outcome artwork
  const visualSceneIdx = showOutcomeView ? 4 : sceneIdx;

  // Exact per-scene / per-outcome Figma artwork mapping
  let bgImage = "/assets/images/story-transfer-s1.png";
  if (visualSceneIdx === 2) bgImage = "/assets/images/judge-transfer-transit.png";
  if (visualSceneIdx === 4 && selectedOutcome === "Accept") bgImage = "/assets/images/story-accept-man.png";
  if (visualSceneIdx === 4 && selectedOutcome === "Escalate") bgImage = "/assets/images/story-review-s6.png";

  const captionPool =
    captionLang === "ta"
      ? CAPTIONS_TA
      : captionLang === "hi"
        ? CAPTIONS_HI
        : captionLang === "kn"
          ? CAPTIONS_KN
          : CAPTIONS_EN;
  let captionText = captionPool[visualSceneIdx];
  if (visualSceneIdx === 4 && selectedOutcome && captionLang !== "off") {
    captionText = BRANCH_CAPTIONS[selectedOutcome][captionLang];
  }

  const progressPct = Math.min(100, Math.max(0, (elapsedSec / STORY_TOTAL_DURATION_SEC) * 100));

  return (
    <div className="story-player" ref={playerRef}>
      <div className="story-player-top">
        <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-dark btn-sm" onClick={() => onNavigate("/stories")}>
            ← {t.backToLibrary}
          </button>
          <strong style={{ fontSize: 16 }}>{t.storyTitle}</strong>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 18, flexWrap: "wrap", fontSize: 13 }}>
          <span style={{ color: "#83ebd1", fontWeight: 600 }}>{t.syntheticStory}</span>
          <span style={{ color: "#e5eef0" }}>{t.requestMeta}</span>
          <span style={{ color: "#b6c7cf" }}>{t.narrationUnavailable}</span>
        </div>
      </div>

      <div className="story-stage">
        <img className="story-stage-bg" src={bgImage} alt="" aria-hidden="true" />
        <div className="story-stage-scrim" style={{ opacity: visualSceneIdx === 3 || visualSceneIdx === 5 ? 0.96 : 1 }} />
        <div className="story-stage-content">
          {/* Scene 1 — Request (Figma Scene 1.png) */}
          {visualSceneIdx === 0 && (
            <div style={{ maxWidth: 640 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>01 &nbsp;/&nbsp; 06 &nbsp;&nbsp; CHENNAI, INDIA</span>
              <p style={{ margin: "18px 0 12px", fontSize: "clamp(30px, 4vw, 46px)", fontWeight: 600, lineHeight: 1.22 }}>
                “நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.”
              </p>
              <h1 style={{ margin: "0 0 14px", fontSize: 23, fontWeight: 500, color: "#e5eef0" }}>
                “The ₹10,000 I sent still hasn’t arrived.”
              </h1>
              <p style={{ margin: "0 0 26px", fontSize: 16, color: "#b6c7cf", maxWidth: 460 }}>
                A banking customer sends this message in Tamil. What does “hasn’t arrived” mean?
              </p>
              <button type="button" className="btn btn-primary" disabled={storyBusy} onClick={() => void dispatchStep("next")}>
                See the prediction <ArrowRightIcon size={16} />
              </button>
            </div>
          )}

          {/* Scene 2 — Giant 91% First Guess (Figma Scene 2.png) */}
          {visualSceneIdx === 1 && (
            <div style={{ maxWidth: 560 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>02 &nbsp;/&nbsp; 06 &nbsp;&nbsp; THE AI’S FIRST GUESS</span>
              <div className="story-giant-pct">91%</div>
              <h1 style={{ margin: "0 0 10px", fontSize: 24, fontWeight: 600 }}>
                Raw confidence that the recipient wasn’t credited
              </h1>
              <p style={{ margin: "0 0 22px", fontSize: 15.5, color: "#c9d7de" }}>
                The AI reads “hasn’t arrived” as a delay at the receiving bank. That’s a prediction, not an account check.
              </p>
              <div style={{ display: "grid", gap: 12, marginBottom: 24, maxWidth: 420 }}>
                {[
                  ["Recipient not credited", 91, "#83ebd1"],
                  ["Sender not debited", 6, "#f2be6b"],
                  ["Other issue", 3, "#f08f86"],
                ].map(([label, pct, col]) => (
                  <div key={String(label)} style={{ display: "grid", gridTemplateColumns: "1fr 42px 150px", gap: 12, alignItems: "center", fontSize: 14 }}>
                    <div className="prob-bar-track" style={{ background: "rgba(255,255,255,0.14)", height: 7 }}>
                      <div className="prob-bar-fill" style={{ width: `${pct}%`, background: String(col) }} />
                    </div>
                    <strong style={{ fontFamily: "var(--font-mono)" }}>{pct}%</strong>
                    <span style={{ color: "#e5eef0" }}>{label}</span>
                  </div>
                ))}
              </div>
              <button type="button" className="btn btn-primary" disabled={storyBusy} onClick={() => void dispatchStep("next")}>
                See what else it could mean <ArrowRightIcon size={16} />
              </button>
            </div>
          )}

          {/* Scene 3 — Alternatives w/ transit artwork (Figma Scene 3.png) */}
          {visualSceneIdx === 2 && (
            <div style={{ maxWidth: 620 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>03 &nbsp;/&nbsp; 06 &nbsp;&nbsp; TWO POSSIBLE MEANINGS</span>
              <h1 style={{ margin: "14px 0 10px", fontSize: "clamp(32px, 4vw, 48px)", lineHeight: 1.1, letterSpacing: "-0.03em" }}>
                Which side of the transfer?
              </h1>
              <p style={{ margin: "0 0 8px", fontSize: 20, color: "#e5eef0" }}>
                “Hasn’t arrived” leaves two questions open.
              </p>
              <p style={{ margin: "0 0 26px", fontSize: 15.5, color: "#b6c7cf" }}>
                The message alone can’t tell us which account to check first.
              </p>
              <div style={{ display: "grid", gap: 18, marginBottom: 22 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
                  <strong style={{ fontSize: 38, color: "#83ebd1", minWidth: 82 }}>91%</strong>
                  <span style={{ fontSize: 19 }}>Is the recipient still waiting for the credit?</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
                  <strong style={{ fontSize: 38, color: "#f2be6b", minWidth: 82 }}>6%</strong>
                  <span style={{ fontSize: 19 }}>Did the money ever leave her account?</span>
                </div>
              </div>
              <p style={{ margin: "0 0 22px", fontSize: 13.5, color: "#b6c7cf" }}>
                Other interpretations: 3% &nbsp;·&nbsp; Synthetic probabilities
              </p>
              <button type="button" className="btn btn-primary" disabled={storyBusy} onClick={() => void dispatchStep("next")}>
                Compare the policies <ArrowRightIcon size={16} />
              </button>
            </div>
          )}

          {/* Scene 4 — Three Independent Policies Cards (Figma Scene 4.png) */}
          {visualSceneIdx === 3 && (
            <div style={{ maxWidth: 1020 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>04 &nbsp;/&nbsp; 06 &nbsp;&nbsp; THREE INDEPENDENT POLICIES</span>
              <h1 style={{ margin: "12px 0 8px", fontSize: "clamp(32px, 4vw, 48px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                One prediction. Three policies.
              </h1>
              <p style={{ margin: 0, fontSize: 18, color: "#d7e3e8" }}>
                Each rule starts with the same 91% prediction. None depends on another rule’s result.
              </p>
              <div className="story-policy-grid">
                <div className="story-policy-card">
                  <div>
                    <h3 style={{ color: "#83ebd1" }}>Fixed threshold</h3>
                    <p>91% clears a 90% cutoff. Use the most likely interpretation.</p>
                  </div>
                  <DecisionPill outcome="Accept" floating label={copy.decisions.Accept} />
                </div>
                <div className="story-policy-card">
                  <div>
                    <h3 style={{ color: "#f08f86" }}>Language-aware selective</h3>
                    <p>91% is below the Tamil cutoff of 94%. This rule sends the case for review.</p>
                  </div>
                  <DecisionPill outcome="Escalate" floating label={copy.decisions.Escalate} />
                </div>
                <div className="story-policy-card">
                  <div>
                    <h3 style={{ color: "#f2be6b" }}>Mondrian APS</h3>
                    <p>Two possible meanings remain in the prediction set. This rule asks a question.</p>
                  </div>
                  <DecisionPill outcome="Clarify" floating label={copy.decisions.Clarify} />
                </div>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                disabled={storyBusy}
                onClick={() => {
                  setClarifyReply(null);
                  void dispatchStep("next");
                }}
              >
                Make your decision <ArrowRightIcon size={16} />
              </button>
            </div>
          )}

          {/* Scene 5 — Choice Prompt */}
          {visualSceneIdx === 4 && !showOutcomeView && (
            <div style={{ maxWidth: 620 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>05 &nbsp;/&nbsp; 06 &nbsp;&nbsp; YOUR DECISION</span>
              <h1 style={{ margin: "12px 0 10px", fontSize: "clamp(34px, 4.4vw, 54px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                What would you do?
              </h1>
              <p style={{ margin: "0 0 26px", fontSize: 18, color: "#d7e3e8", maxWidth: 500 }}>
                The AI is 91% confident, but no one has checked whether the money left her account.
              </p>
              <div style={{ display: "grid", gap: 14 }}>
                {(
                  [
                    ["Accept", "Check for a delayed credit."],
                    ["Clarify", "Ask whether the money was deducted."],
                    ["Escalate", "Request a human review."],
                  ] as Array<[DecisionOutcome, string]>
                ).map(([opt, label]) => (
                  <button
                    key={opt}
                    type="button"
                    disabled={storyBusy}
                    className="story-decision-row"
                    onClick={() => {
                      setClarifyReply(null);
                      void dispatchStep("choose", opt, true);
                    }}
                  >
                    <DecisionPill outcome={opt} floating label={copy.decisions[opt]} />
                    <span style={{ fontSize: 18, fontWeight: 500 }}>{label}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Scene 5 — Dedicated Outcome Views (Accept / Clarify / Escalate) */}
          {showOutcomeView && selectedOutcome === "Accept" && (
            <div style={{ maxWidth: 580 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>05 &nbsp;/&nbsp; 06 &nbsp;&nbsp; YOU CHOSE {copy.decisions.Accept.toUpperCase()}</span>
              <h1 style={{ margin: "12px 0 14px", fontSize: "clamp(32px, 4.2vw, 50px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                Check the recipient’s side.
              </h1>
              <p style={{ margin: "0 0 16px", fontSize: 22, color: "#83ebd1", fontWeight: 500 }}>
                “Let’s check whether the receiving bank has credited the transfer.”
              </p>
              <p style={{ margin: "0 0 26px", fontSize: 16, color: "#d7e3e8" }}>
                This may help if the credit is delayed. If the money never left her account, she gets the wrong advice.
              </p>
              <div style={{ display: "flex", gap: 14, flexWrap: "wrap", alignItems: "center" }}>
                <button type="button" className="btn btn-ghost" style={{ color: "#fff" }} disabled={storyBusy} onClick={() => void dispatchStep("back")}>
                  ← {t.tryAnotherPath}
                </button>
                <button type="button" className="btn btn-primary" onClick={() => { setShowOutcomeView(false); const s = getSceneStartSec(5); elapsedRef.current = s; setElapsedSec(s); }}>
                  {t.compareEndings} <ArrowRightIcon size={16} />
                </button>
              </div>
            </div>
          )}

          {showOutcomeView && selectedOutcome === "Clarify" && (
            <div style={{ maxWidth: 620 }}>
              <span className="eyebrow" style={{ color: "#f2be6b" }}>05 &nbsp;/&nbsp; 06 &nbsp;&nbsp; YOU CHOSE {copy.decisions.Clarify.toUpperCase()}</span>
              <h1 style={{ margin: "12px 0 14px", fontSize: "clamp(32px, 4.2vw, 50px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                Ask one focused question.
              </h1>
              <p style={{ margin: "0 0 14px", fontSize: 22, color: "#f2be6b", fontWeight: 500 }}>
                “Was ₹10,000 deducted from your account?”
              </p>
              <p style={{ margin: "0 0 20px", fontSize: 16, color: "#d7e3e8" }}>
                Her answer tells us whether to check the debit or the credit. Try a sample reply.
              </p>
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 18 }}>
                <button
                  type="button"
                  className={`btn ${clarifyReply === "deducted" ? "btn-primary" : "btn-dark"}`}
                  onClick={() => setClarifyReply("deducted")}
                >
                  Yes, it was deducted <ArrowRightIcon size={15} />
                </button>
                <button
                  type="button"
                  className={`btn ${clarifyReply === "not_deducted" ? "btn-primary" : "btn-dark"}`}
                  onClick={() => setClarifyReply("not_deducted")}
                >
                  No, it wasn’t <ArrowRightIcon size={15} />
                </button>
              </div>
              {clarifyReply && (
                <div className="showcase-inline-note" style={{ maxWidth: 520, marginBottom: 18 }}>
                  {clarifyReply === "deducted"
                    ? "Sample reply recorded: check the receiving bank credit timeline. (Synthetic simulation — no bank call.)"
                    : "Sample reply recorded: money never left sender account! Guide retry/failed-debit check instead of delayed credit."}
                </div>
              )}
              <div style={{ display: "flex", gap: 14, flexWrap: "wrap", alignItems: "center" }}>
                <button type="button" className="btn btn-ghost" style={{ color: "#fff" }} disabled={storyBusy} onClick={() => void dispatchStep("back")}>
                  ← {t.tryAnotherPath}
                </button>
                <button type="button" className="btn btn-primary" onClick={() => { setShowOutcomeView(false); const s = getSceneStartSec(5); elapsedRef.current = s; setElapsedSec(s); }}>
                  {t.compareEndings} <ArrowRightIcon size={16} />
                </button>
              </div>
            </div>
          )}

          {showOutcomeView && selectedOutcome === "Escalate" && (
            <div style={{ maxWidth: 600 }}>
              <span className="eyebrow" style={{ color: "#f08f86" }}>05 &nbsp;/&nbsp; 06 &nbsp;&nbsp; YOU CHOSE {copy.decisions.Escalate.toUpperCase()}</span>
              <h1 style={{ margin: "12px 0 14px", fontSize: "clamp(32px, 4.2vw, 50px)", lineHeight: 1.08, letterSpacing: "-0.03em" }}>
                Hold for human review.
              </h1>
              <p style={{ margin: "0 0 16px", fontSize: 22, color: "#f08f86", fontWeight: 500 }}>
                “A reviewer needs to check both sides of this transfer before we advise you.”
              </p>
              <p style={{ margin: "0 0 26px", fontSize: 16, color: "#d7e3e8" }}>
                Avoids acting on a guess, at the cost of manual review time. No real case has been submitted.
              </p>
              <div style={{ display: "flex", gap: 14, flexWrap: "wrap", alignItems: "center" }}>
                <button type="button" className="btn btn-ghost" style={{ color: "#fff" }} disabled={storyBusy} onClick={() => void dispatchStep("back")}>
                  ← {t.tryAnotherPath}
                </button>
                <button type="button" className="btn btn-primary" onClick={() => { setShowOutcomeView(false); const s = getSceneStartSec(5); elapsedRef.current = s; setElapsedSec(s); }}>
                  {t.compareEndings} <ArrowRightIcon size={16} />
                </button>
              </div>
            </div>
          )}

          {/* Scene 6 — 3-Thumbnail Compare Endings (Figma Scene 6.png) */}
          {visualSceneIdx === 5 && (
            <div style={{ maxWidth: 1120 }}>
              <span className="eyebrow" style={{ color: "#83ebd1" }}>06 &nbsp;/&nbsp; 06 &nbsp;&nbsp; COMPARE THE ENDINGS</span>
              <h1 style={{ margin: "12px 0 8px", fontSize: "clamp(30px, 4vw, 48px)", lineHeight: 1.1, letterSpacing: "-0.03em" }}>
                Confidence is not the same as reliability.
              </h1>
              <p style={{ margin: 0, fontSize: 18, color: "#d7e3e8" }}>
                {storyState?.consequence ?? "The score stayed at 91%. Each response changed what the customer would do next."}
              </p>
              {storyState?.reliability_explanation && (
                <div className="showcase-inline-note" style={{ marginTop: 14, maxWidth: 780 }}>
                  <strong>Selected branch ({storyState.choice}):</strong> {storyState.reliability_explanation}
                </div>
              )}
              <div className="story-compare-grid">
                <button type="button" className="story-compare-card" disabled={storyBusy} onClick={() => void dispatchStep("choose", "Accept", true)}>
                  <img src="/assets/images/story-accept-man.png" alt="Accept outcome scene" />
                  <strong style={{ color: "#83ebd1", fontSize: 18 }}>{copy.decisions.Accept} &nbsp;↗</strong>
                  <span style={{ fontSize: 14, color: "#c9d7de" }}>Check the recipient’s credit now. If no money left the sender, that check won’t help.</span>
                </button>
                <button type="button" className="story-compare-card" disabled={storyBusy} onClick={() => void dispatchStep("choose", "Clarify", true)}>
                  <img src="/assets/images/story-transfer-s1.png" alt="Clarify outcome scene" />
                  <strong style={{ color: "#f2be6b", fontSize: 18 }}>{copy.decisions.Clarify} &nbsp;↗</strong>
                  <span style={{ fontSize: 14, color: "#c9d7de" }}>Ask about the debit first. One reply determines which side to check.</span>
                </button>
                <button type="button" className="story-compare-card" disabled={storyBusy} onClick={() => void dispatchStep("choose", "Escalate", true)}>
                  <img src="/assets/images/story-review-s6.png" alt="Escalate outcome scene" />
                  <strong style={{ color: "#f08f86", fontSize: 18 }}>{copy.decisions.Escalate} &nbsp;↗</strong>
                  <span style={{ fontSize: 14, color: "#c9d7de" }}>Wait for a reviewer to check both accounts. The customer may have to wait longer.</span>
                </button>
              </div>
              <button type="button" className="btn btn-primary" onClick={() => onNavigate("/lab")}>
                {t.openLab} <ArrowRightIcon size={16} />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Caption strip + Synchronized Real-Time Timeline & Controls Bar */}
      <div className="story-controls">
        {captionLang !== "off" && (
          <p style={{ margin: "0 0 12px", textAlign: "center", fontSize: 14.5, color: "#eef5f4" }} aria-live="polite">
            {captionText}
          </p>
        )}

        {storyError && (
          <p style={{ margin: "0 0 8px", textAlign: "center", fontSize: 13, color: "#f08f86" }} role="alert">
            {storyError}
          </p>
        )}

        {/* Continuous synchronized progress bar */}
        <div
          role="progressbar"
          aria-label="Story elapsed playback progress"
          aria-valuemin={0}
          aria-valuemax={STORY_TOTAL_DURATION_SEC}
          aria-valuenow={Math.round(elapsedSec)}
          style={{
            width: "100%",
            height: 4,
            background: "rgba(182, 199, 207, 0.22)",
            borderRadius: 99,
            overflow: "hidden",
            marginBottom: 10,
          }}
        >
          <div
            style={{
              height: "100%",
              width: `${progressPct}%`,
              background: "#49bfa3",
              transition: playing ? "none" : "width 200ms ease",
            }}
          />
        </div>

        <div className="chapter-bar" role="tablist" aria-label="Story chapters">
          {t.chapters.map((label, idx) => {
            const blockedForward = idx === 5 && !storyState?.choice;
            const startSec = STORY_SCENE_OFFSETS_SEC[idx];
            const durSec = STORY_SCENE_DURATIONS_SEC[idx];
            const isActive = idx === visualSceneIdx;
            const isDone = idx < visualSceneIdx;
            return (
              <button
                key={label}
                type="button"
                role="tab"
                disabled={blockedForward || storyBusy}
                aria-selected={isActive}
                title={blockedForward ? t.chooseFirstHint : `${label} (${formatMmSs(startSec)} · ${durSec}s)`}
                className={`chapter-btn${isActive ? " active" : ""}${isDone ? " done" : ""}`}
                onClick={() => void jumpToChapter(idx)}
              >
                <span className="chapter-btn-line" />
                <span>{label}</span>
                <small style={{ fontSize: 10.5, fontFamily: "var(--font-mono)", opacity: 0.72 }}>
                  {formatMmSs(startSec)} · {durSec}s
                </small>
              </button>
            );
          })}
        </div>

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-dark btn-sm"
              aria-label={t.prev}
              disabled={(visualSceneIdx === 0 && !showOutcomeView) || storyBusy}
              onClick={() => {
                setPlaying(false);
                void dispatchStep("back");
              }}
            >
              {t.prev}
            </button>
            <button
              type="button"
              className="btn btn-white btn-sm"
              disabled={visualSceneIdx >= 4 || showOutcomeView}
              onClick={() => setPlaying((p) => !p)}
            >
              {playing ? t.pause : t.play}
            </button>
            <button
              type="button"
              className="btn btn-dark btn-sm"
              aria-label={t.next}
              disabled={visualSceneIdx >= 4 || showOutcomeView || storyBusy}
              title={visualSceneIdx === 4 ? t.chooseFirstHint : undefined}
              onClick={() => {
                setPlaying(false);
                void dispatchStep("next");
              }}
            >
              {t.next}
            </button>
            <button
              type="button"
              className="btn btn-dark btn-sm"
              disabled={storyBusy}
              onClick={() => {
                setPlaying(false);
                void dispatchStep("reset");
              }}
            >
              {t.restart}
            </button>
            <span
              data-testid="story-clock"
              style={{ fontSize: 13, fontFamily: "var(--font-mono)", color: "#b6c7cf", marginLeft: 6 }}
            >
              {formatMmSs(elapsedSec)} / {formatMmSs(STORY_TOTAL_DURATION_SEC)}
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", fontSize: 13 }}>
            <div style={{ display: "inline-flex", gap: 4, alignItems: "center" }} role="group" aria-label={t.speed}>
              <span style={{ color: "#b6c7cf", marginRight: 2 }}>{t.speed}:</span>
              {SPEEDS.map((sp) => (
                <button
                  key={sp}
                  type="button"
                  className={`btn btn-sm ${speed === sp ? "btn-primary" : "btn-dark"}`}
                  style={{ minHeight: 32, padding: "0 9px", fontSize: 12 }}
                  aria-pressed={speed === sp}
                  onClick={() => setSpeed(sp)}
                >
                  {sp}×
                </button>
              ))}
            </div>
            <div style={{ display: "inline-flex", gap: 4, alignItems: "center" }} role="group" aria-label={t.captions}>
              <strong style={{ marginRight: 4 }}>{t.captions}</strong>
              {(["en", "ta", "hi", "kn", "off"] as const).map((l) => (
                <button
                  key={l}
                  type="button"
                  className={`btn btn-sm ${captionLang === l ? "btn-primary" : "btn-dark"}`}
                  style={{ minHeight: 32, padding: "0 8px", fontSize: 12 }}
                  onClick={() => {
                    setCaptionOffByUser(l === "off");
                    setCaptionLang(l);
                  }}
                >
                  {l === "en" ? "EN" : l === "ta" ? "தமிழ்" : l === "hi" ? "हिन्दी" : l === "kn" ? "ಕನ್ನಡ" : t.captionsOff}
                </button>
              ))}
            </div>
            <button type="button" className="btn btn-dark btn-sm" onClick={toggleFullscreen}>
              {t.fullscreen}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
