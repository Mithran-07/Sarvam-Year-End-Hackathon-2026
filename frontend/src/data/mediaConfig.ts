/**
 * Configurable product film media manifest (V2-04 & V2-17).
 * Drop approved MP4/WebVTT assets here once the separate video production phase completes.
 */
export interface DemoMediaConfig {
  available: boolean;
  posterUrl: string;
  videoUrl: string | null;
  captionsUrl: string | null;
  durationLabel: string;
  transcript: Array<{ time: string; text: string }>;
}

export const DEMO_MEDIA_CONFIG: DemoMediaConfig = {
  available: false, // Footage pending — never fabricate product video
  posterUrl: "/assets/images/film-poster.png",
  videoUrl: null,
  captionsUrl: null,
  durationLabel: "Duration pending",
  transcript: [
    { time: "0:00", text: "Planned scene 1: Introduce the 91% confidence question on a fictional ₹10,000 missing-transfer message." },
    { time: "0:15", text: "Planned scene 2: Read the Tamil request and English gloss, highlighting the missing debit context." },
    { time: "0:35", text: "Planned scene 3: Compare Fixed Threshold, Language-Aware Selective Prediction, and Mondrian APS independently." },
    { time: "1:05", text: "Planned scene 4: Choose Accept, Clarify, or Escalate and observe the hypothetical consequence." },
    { time: "1:35", text: "Planned scene 5: Inspect Research & Evidence limits and close on the four-facet Viveka AI mark." },
  ],
};
