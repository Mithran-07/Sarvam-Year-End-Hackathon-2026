/**
 * Product film media manifest (V2-04 & CP47-R).
 * Public demo film is hosted externally on Google Drive so the app maintains zero
 * automatic external network requests during offline runtime. Local poster artwork
 * remains bundled for thumbnail preview; clicking Watch Demo is user-initiated.
 */
export const PUBLIC_DEMO_FILM_URL =
  "https://drive.google.com/file/d/1ETozWBSnp2-Ck-hFbi6Dkn48x0PPwFhu/view?usp=sharing";

export interface DemoMediaConfig {
  available: boolean;
  posterUrl: string;
  videoUrl: string | null;
  publicFilmUrl: string | null;
  captionsUrl: string | null;
  durationLabel: string;
  disclosure: string;
  transcript: Array<{ time: string; text: string }>;
}

export const DEMO_MEDIA_CONFIG: DemoMediaConfig = {
  available: true,
  posterUrl: "/assets/images/film-poster.png",
  videoUrl: null, // External link only — never auto-load video streams offline
  publicFilmUrl: PUBLIC_DEMO_FILM_URL,
  captionsUrl: null,
  durationLabel: "03:00 · 1080p",
  disclosure:
    "Combines conceptual crystalline opening/closing footage, real offline app captures, prerecorded live evidence screenshots (CP40-L / CP41-P), and a short authentic live Bulbul Kannada audio excerpt (raw Bulbul audio is not redistributed separately per C-04).",
  transcript: [
    { time: "0:00", text: "Overview: Introduce the 91% confidence question on a fictional ₹10,000 missing-transfer message." },
    { time: "0:15", text: "Multilingual input: Read the Tamil request and English gloss, highlighting the missing debit context." },
    { time: "0:35", text: "Policies: Compare Fixed Threshold, Language-Aware Selective Prediction, and Mondrian APS independently." },
    { time: "1:05", text: "Decisions: Choose Accept, Clarify, or Escalate and observe the hypothetical consequence." },
    { time: "1:35", text: "Evidence & limits: Inspect Research disclosures, prerecorded live captures, and close on the four-facet Viveka AI mark." },
  ],
};
