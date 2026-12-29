import type { DecisionOutcome } from "../types/v2";

export interface StoryScene {
  id: string;
  index: number;
  chapter: string;
  location: string;
  image: string;
  headlineTa?: string;
  headlineEn: string;
  body: string;
  captionEn: string;
  captionTa: string;
  durationSec: number;
  ctaLabel: string;
  kind: "intro" | "prediction" | "alternatives" | "policies" | "decision" | "consequence";
}

export interface StoryBranchOutcome {
  outcome: DecisionOutcome;
  title: string;
  summary: string;
  detail: string;
  captionEn: string;
  captionTa: string;
  hypotheticalNote: string;
}

export interface StoryLibraryEntry {
  id: string;
  title: string;
  language: string;
  category: string;
  durationLabel: string;
  summary: string;
  image: string;
  status: "AVAILABLE" | "PLANNED";
}

export const FLAGSHIP_SCENES: StoryScene[] = [
  {
    id: "scene-1",
    index: 0,
    chapter: "01 Request",
    location: "CHENNAI, INDIA",
    image: "/assets/images/story-transfer-s1.png",
    headlineTa: "“நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.”",
    headlineEn: "“The ₹10,000 I sent still hasn't arrived.”",
    body: "A fictional banking customer sends this message in Tamil. Notice what is missing: did the money actually leave the sender's account?",
    captionEn: "The sender reports a missing transfer. The recipient's side is still unknown.",
    captionTa: "அனுப்பியவர் பணம் வரவில்லை என்று கூறுகிறார். கணக்கில் இருந்து பணம் கழிக்கப்பட்டதா என்பது தெரியவில்லை.",
    durationSec: 22,
    ctaLabel: "See the prediction",
    kind: "intro",
  },
  {
    id: "scene-2",
    index: 1,
    chapter: "02 Prediction",
    location: "MODEL OUTPUT · SYNTHETIC",
    image: "/assets/images/story-transfer-s1.png",
    headlineEn: "91% confident it is a delayed credit.",
    body: "A raw intent classifier returns a dominant probability (91% Credit delayed). A high probability score looks reassuring, but confidence alone does not confirm missing facts.",
    captionEn: "Raw score 91% suggests delayed credit — without verifying the sender's debit state.",
    captionTa: "91% நம்பிக்கை மதிப்பு தாமதமான வரவு என்கிறது; ஆனால் பணம் கழிக்கப்பட்டதா என்பது உறுதிப்படுத்தப்படவில்லை.",
    durationSec: 24,
    ctaLabel: "Reveal alternatives",
    kind: "prediction",
  },
  {
    id: "scene-3",
    index: 2,
    chapter: "03 Alternatives",
    location: "HIDDEN AMBIGUITY",
    image: "/assets/images/story-transfer-s1.png",
    headlineEn: "Three distinct meanings share the same sentence.",
    body: "If the transfer was never debited, sending delayed-credit guidance misleads the customer. The remaining 9% probability mass hides a consequential failure mode.",
    captionEn: "Alternative explanations include a failed debit (6%) or another beneficiary/hold issue (3%).",
    captionTa: "பணம் கழிக்கப்படாத நிலை (6%) அல்லது பிற கணக்குப் பிரச்சினை (3%) ஆகிய மாற்று அர்த்தங்களும் உள்ளன.",
    durationSec: 26,
    ctaLabel: "Compare policies",
    kind: "alternatives",
  },
  {
    id: "scene-4",
    index: 3,
    chapter: "04 Policies",
    location: "INDEPENDENT EVALUATION",
    image: "/assets/images/story-transfer-s1.png",
    headlineEn: "Same prediction. Three independent policy branches.",
    body: "Fixed global threshold (90%) accepts 91%. Language-aware selective prediction (94% illustrative Tamil cutoff) escalates. Mondrian APS retains two plausible labels and prompts clarification.",
    captionEn: "These policies evaluate the same prediction independently — not as a mandatory sequence.",
    captionTa: "ஒரே கணிப்பை மூன்று சுயாதீனக் கொள்கைகள் வெவ்வேறு விதமாக மதிப்பிடுகின்றன.",
    durationSec: 28,
    ctaLabel: "Make your decision",
    kind: "policies",
  },
  {
    id: "scene-5",
    index: 4,
    chapter: "05 Your decision",
    location: "DECISION POINT",
    image: "/assets/images/story-transfer-s1.png",
    headlineEn: "How should Viveka AI respond?",
    body: "Choose whether to proceed automatically with the delayed-credit advice, ask one clarifying question about the debit, or withhold automation for review.",
    captionEn: "Choose Accept, Clarify, or Escalate to inspect the hypothetical consequence.",
    captionTa: "ஏற்றுக்கொள் (Accept), தெளிவுபடுத்து (Clarify), அல்லது மேலாய்வுக்கு அனுப்பு (Escalate) என்பதைத் தேர்வு செய்யவும்.",
    durationSec: 25,
    ctaLabel: "Inspect consequence",
    kind: "decision",
  },
  {
    id: "scene-6",
    index: 5,
    chapter: "06 Consequences",
    location: "HYPOTHETICAL OUTCOME · SYNTHETIC",
    image: "/assets/images/story-transfer-s1.png",
    headlineEn: "Why judgment matters more than raw confidence.",
    body: "Every outcome trades off speed, friction, and risk of confident error. This simulation is fictional — no real bank transaction or financial loss prevention occurred.",
    captionEn: "Synthetic educational simulation only. No live banking access or empirical loss claim.",
    captionTa: "இது கற்பனை கல்வி உருவகப்படுத்துதல் மட்டுமே. உண்மையான வங்கி பரிவர்த்தனை இல்லை.",
    durationSec: 25,
    ctaLabel: "Explore Interactive Lab",
    kind: "consequence",
  },
];

export const FLAGSHIP_BRANCHES: Record<DecisionOutcome, StoryBranchOutcome> = {
  Accept: {
    outcome: "Accept",
    title: "Automated delayed-credit guidance sent",
    summary: "Fastest response — but if the ₹10,000 was never debited, the customer waits unnecessarily based on the wrong assumption.",
    detail: "Accept illustrates what happens when a fixed global cutoff trusts raw 91% confidence without verifying debit status. Confidence alone cannot resolve missing context.",
    captionEn: "Accept path: zero friction when right, silent misdirection when the debit never occurred.",
    captionTa: "ஏற்றுக்கொள் பாதை: சரியாக இருந்தால் வேகமானது; பணம் கழிக்கப்படாமல் இருந்தால் தவறான வழிகாட்டுதல்.",
    hypotheticalNote: "Hypothetical outcome (synthetic). No real account message or financial action was performed.",
  },
  Clarify: {
    outcome: "Clarify",
    title: "One targeted question resolves the ambiguity",
    summary: "Asking “Was the money deducted from your account?” (உங்கள் கணக்கிலிருந்து பணம் கழிக்கப்பட்டதா?) takes seconds and cleanly separates delayed credit from a failed debit.",
    detail: "Clarify keeps the customer in control with low friction. Only after the missing fact is confirmed does the workflow prepare the relevant next step.",
    captionEn: "Clarify path: small extra turn prevents guessing across two plausible intents.",
    captionTa: "தெளிவுபடுத்து பாதை: ஒரு எளிய கேள்வி மூலம் தவறான ஊகத்தைத் தவிர்க்கலாம்.",
    hypotheticalNote: "Hypothetical outcome (synthetic). Clarification choice records intent only and never authorizes a bank action.",
  },
  Escalate: {
    outcome: "Escalate",
    title: "Automated action withheld for careful review",
    summary: "The system abstains from guessing and prepares a structured summary of the Tamil request, raw scores, and missing debit context for review.",
    detail: "Escalate avoids silent automated errors when stakes are high or group evidence is uncertified. No real human reviewer was contacted in this offline demo.",
    captionEn: "Escalate path: safest against automated error, at the cost of manual review delay.",
    captionTa: "மேலாய்வு பாதை: தானியங்கி பிழையைத் தவிர்க்கும்; ஆனால் நேரமும் மனித ஆய்வின் தேவையும் அதிகரிக்கும்.",
    hypotheticalNote: "Hypothetical outcome (synthetic). No real human reviewer or support ticket was contacted.",
  },
};

export const STORY_LIBRARY: StoryLibraryEntry[] = [
  {
    id: "transfer",
    title: "The ₹10,000 Misunderstanding",
    language: "Tamil + English",
    category: "Banking · Flagship",
    durationLabel: "02:30",
    summary: "A customer reports a missing transfer in Tamil. The AI is 91% confident. Would you let it act, ask, or escalate?",
    image: "/assets/images/story-transfer-s1.png",
    status: "AVAILABLE",
  },
  {
    id: "confident-assistant",
    title: "The Confident but Incorrect Assistant",
    language: "English",
    category: "Support",
    durationLabel: "Planned 02:05",
    summary: "A confident reply points to the wrong support team when a message spans two queues.",
    image: "/assets/images/story-assistant-s2.png",
    status: "PLANNED",
  },
  {
    id: "lost-in-translation",
    title: "Lost in Translation",
    language: "Hindi",
    category: "Travel",
    durationLabel: "Planned 01:50",
    summary: "A traveler's reschedule-or-refund request shifts meaning under literal translation.",
    image: "/assets/images/film-poster.png",
    status: "PLANNED",
  },
  {
    id: "one-threshold",
    title: "One Threshold, Four Languages",
    language: "Kannada",
    category: "Calibration",
    durationLabel: "Planned 03:10",
    summary: "Why a single confidence cutoff behaves unevenly across Tamil, Hindi, Kannada, and English.",
    image: "/assets/images/story-threshold-s4.png",
    status: "PLANNED",
  },
  {
    id: "ask-again",
    title: "When AI Should Ask Again",
    language: "Tamil",
    category: "Conversation",
    durationLabel: "Planned 02:20",
    summary: "How one short follow-up turn collapses a multi-label prediction set safely.",
    image: "/assets/images/story-askagain-s5.png",
    status: "PLANNED",
  },
  {
    id: "human-review",
    title: "The Human Review Decision",
    language: "English",
    category: "Oversight",
    durationLabel: "Planned 02:45",
    summary: "What structured uncertainty evidence actually helps a person decide faster.",
    image: "/assets/images/story-review-s6.png",
    status: "PLANNED",
  },
];
