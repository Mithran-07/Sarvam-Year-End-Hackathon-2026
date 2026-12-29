/** Pure helpers closing QA defects D01, D02, D04, D05, D06, and D07. */

export const SUPPORTED_UI_LOCALES = ["en-US", "ta-IN", "hi-IN", "kn-IN"] as const;
export type SupportedUiLocale = (typeof SUPPORTED_UI_LOCALES)[number];

export const UI_LOCALE_STORAGE_KEY = "viveka_ui_locale";

export function normalizeUiLocale(value: string | null | undefined): SupportedUiLocale {
  if (value && (SUPPORTED_UI_LOCALES as readonly string[]).includes(value)) {
    return value as SupportedUiLocale;
  }
  return "en-US";
}

export function loadStoredLocale(storage?: Pick<Storage, "getItem"> | null): SupportedUiLocale {
  if (!storage) return "en-US";
  try {
    return normalizeUiLocale(storage.getItem(UI_LOCALE_STORAGE_KEY));
  } catch {
    return "en-US";
  }
}

export function saveStoredLocale(locale: string, storage?: Pick<Storage, "setItem"> | null): SupportedUiLocale {
  const normalized = normalizeUiLocale(locale);
  if (storage) {
    try {
      storage.setItem(UI_LOCALE_STORAGE_KEY, normalized);
    } catch {
      // Ignore storage quota or private-mode access errors.
    }
  }
  return normalized;
}

export interface PlaygroundDefaultInput {
  locale: SupportedUiLocale;
  scenarioId: string;
  text: string;
}

/**
 * Default synthetic scenario paired strictly with its actual input language (D01).
 * Matches V2_SYNTHETIC_SCENARIOS in backend viveka_v2_api.py exactly.
 */
export const PLAYGROUND_DEFAULTS_BY_LOCALE: Record<SupportedUiLocale, PlaygroundDefaultInput> = {
  "ta-IN": {
    locale: "ta-IN",
    scenarioId: "transfer-ta",
    text: "நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.",
  },
  "hi-IN": {
    locale: "hi-IN",
    scenarioId: "travel-hi",
    text: "मेरी कल की ट्रेन बदल दो या पैसे वापस कर दो।",
  },
  "kn-IN": {
    locale: "kn-IN",
    scenarioId: "services-kn",
    text: "ನನ್ನ ವಿಳಾಸ ಬದಲಾವಣೆಗೆ ಯಾವ ದಾಖಲೆ ಬೇಕು?",
  },
  "en-US": {
    locale: "en-US",
    scenarioId: "support-en",
    text: "My card was charged twice and the app won't open my receipt.",
  },
};

export function resolvePlaygroundDefaultForLocale(uiLocale: string): PlaygroundDefaultInput {
  return PLAYGROUND_DEFAULTS_BY_LOCALE[normalizeUiLocale(uiLocale)];
}

/** Authoritative scene durations for the 6-scene flagship transfer story (D04). */
export const STORY_SCENE_DURATIONS_SEC = [22, 24, 26, 28, 25, 25] as const;

export const STORY_SCENE_OFFSETS_SEC = STORY_SCENE_DURATIONS_SEC.reduce<number[]>((acc, _dur, idx) => {
  acc.push(idx === 0 ? 0 : acc[idx - 1] + STORY_SCENE_DURATIONS_SEC[idx - 1]);
  return acc;
}, []);

export const STORY_TOTAL_DURATION_SEC = STORY_SCENE_DURATIONS_SEC.reduce((a, b) => a + b, 0); // 150s = 02:30

export function formatMmSs(totalSeconds: number): string {
  const safe = Number.isFinite(totalSeconds) ? Math.max(0, Math.floor(totalSeconds)) : 0;
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function getSceneEndSec(sceneIdx: number): number {
  const idx = Math.max(0, Math.min(STORY_SCENE_DURATIONS_SEC.length - 1, sceneIdx));
  return STORY_SCENE_OFFSETS_SEC[idx] + STORY_SCENE_DURATIONS_SEC[idx];
}

export function getSceneStartSec(sceneIdx: number): number {
  const idx = Math.max(0, Math.min(STORY_SCENE_DURATIONS_SEC.length - 1, sceneIdx));
  return STORY_SCENE_OFFSETS_SEC[idx];
}

export function formatTemperatureValue(temperature: number): string {
  const tVal = Number.isFinite(temperature) && temperature > 0 ? temperature : 1.0;
  if (Math.abs(tVal * 10 - Math.round(tVal * 10)) < 1e-6) {
    return tVal.toFixed(1);
  }
  if (Math.abs(tVal * 100 - Math.round(tVal * 100)) < 1e-6) {
    return tVal.toFixed(2);
  }
  return tVal.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
}

export interface TemperatureDescription {
  direction: "sharper" | "unchanged" | "softer";
  title: string;
  subtitle: string;
  explanation: string;
  calibrationCaveat: string;
}

/** Direction-aware description for temperature scaling (D05), localized for EN/TA/HI/KN. */
export function describeTemperatureShift(temperature: number, uiLocale = "en-US"): TemperatureDescription {
  const tVal = Number.isFinite(temperature) && temperature > 0 ? temperature : 1.0;
  const formattedT = formatTemperatureValue(tVal);
  const loc = normalizeUiLocale(uiLocale);

  if (tVal < 1 - 1e-6) {
    if (loc === "ta-IN") {
      return {
        direction: "sharper",
        title: "அதே வெற்றியாளர், கூர்மையான மதிப்பெண்கள்",
        subtitle: `T = ${formattedT} இல் மறுஅளவிடப்பட்ட நிகழ்தகவுகள் (முதல் வகுப்பில் குவிகிறது)`,
        explanation: `வெப்பநிலையை 1-க்குக் கீழே குறைப்பது (T = ${formattedT}) விநியோகத்தைக் கூர்மையாக்குகிறது; தரவரிசை மாறாமல் முதல் வகுப்பின் நிகழ்தகவு அதிகரிக்கிறது.`,
        calibrationCaveat: "கூர்மையாக்குதல் மட்டும் அளவுத்திருத்தத்தை மேம்படுத்துகிறது என்பதற்கான சான்றல்ல (held-out மதிப்பீடு தேவை).",
      };
    }
    if (loc === "hi-IN") {
      return {
        direction: "sharper",
        title: "वही विजेता, अधिक तेज़ (शार्पर) स्कोर",
        subtitle: `T = ${formattedT} पर पुनः स्केल की गई प्रायिकताएँ (शीर्ष वर्ग पर केंद्रित)`,
        explanation: `तापमान को 1 से नीचे घटाना (T = ${formattedT}) वितरण को अधिक तेज़ बनाता है और रैंकिंग बदले बिना शीर्ष वर्ग की प्रायिकता बढ़ाता है।`,
        calibrationCaveat: "केवल शार्प करने से बेहतर कैलिब्रेशन सिद्ध नहीं होता (held-out मूल्यांकन आवश्यक है)।",
      };
    }
    if (loc === "kn-IN") {
      return {
        direction: "sharper",
        title: "ಅದೇ ವಿಜೇತರು, ಹೆಚ್ಚು ತೀಕ್ಷ್ಣವಾದ (ಶಾರ್ಪರ್) ಅಂಕಗಳು",
        subtitle: `T = ${formattedT} ನಲ್ಲಿ ಮರುಮಾಪನಗೊಂಡ ಸಂಭವನೀಯತೆಗಳು (ಅಗ್ರ ವರ್ಗದಲ್ಲಿ ಕೇಂದ್ರೀಕೃತ)`,
        explanation: `ತಾಪಮಾನವನ್ನು 1 ಕ್ಕಿಂತ ಕಡಿಮೆ ಮಾಡುವುದರಿಂದ (T = ${formattedT}) ವಿತರಣೆ ಹೆಚ್ಚು ತೀಕ್ಷ್ಣವಾಗುತ್ತದೆ; ಶ್ರೇಣೀಕರಣ ಬದಲಾಗದೆ ಅಗ್ರ ವರ್ಗದ ಸಂಭವನೀಯತೆ ಹೆಚ್ಚುತ್ತದೆ.`,
        calibrationCaveat: "ತೀಕ್ಷ್ಣಗೊಳಿಸುವುದರಿಂದ ಉತ್ತಮ ಕ್ಯಾಲಿಬ್ರೇಶನ್ ಸಾಬೀತಾಗುವುದಿಲ್ಲ (held-out ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯ).",
      };
    }
    return {
      direction: "sharper",
      title: "Same winner, sharper scores",
      subtitle: `Original distribution and rescaled probabilities at T = ${formattedT} (concentrates mass on top class)`,
      explanation: `Lowering temperature below 1 (T = ${formattedT}) sharpens the distribution, pushing more probability mass onto the highest-scoring class while preserving ranking.`,
      calibrationCaveat: "Sharpening does NOT establish better calibration without held-out evaluation.",
    };
  }
  if (Math.abs(tVal - 1) <= 1e-6) {
    if (loc === "ta-IN") {
      return {
        direction: "unchanged",
        title: "அதே வெற்றியாளர், மாறாத மதிப்பெண்கள்",
        subtitle: "T = 1.0 இல் அசல் விநியோகம் (மறுஅளவீடு இல்லை)",
        explanation: "T = 1.0 இல் மறுஅளவிடப்பட்ட நிகழ்தகவுகள் அசல் விநியோகத்திற்குச் சமம். கூர்மையாக்க T < 1 அல்லது மென்மையாக்க T > 1 தேர்வு செய்யவும்.",
        calibrationCaveat: "அளவுத்திருத்தம் மேம்பட்டதா என்பதை அறிய held-out மதிப்பீடு அவசியம்.",
      };
    }
    if (loc === "hi-IN") {
      return {
        direction: "unchanged",
        title: "वही विजेता, अपरिवर्तित स्कोर",
        subtitle: "T = 1.0 पर मूल वितरण (कोई रीस्केलिंग लागू नहीं)",
        explanation: "T = 1.0 पर पुनः स्केल की गई प्रायिकताएँ मूल वितरण के ठीक बराबर होती हैं। तेज़ करने के लिए T < 1 या नरम करने के लिए T > 1 चुनें।",
        calibrationCaveat: "कैलिब्रेशन सुधार की पुष्टि के लिए held-out मूल्यांकन आवश्यक है।",
      };
    }
    if (loc === "kn-IN") {
      return {
        direction: "unchanged",
        title: "ಅದೇ ವಿಜೇತರು, ಬದಲಾಗದ ಅಂಕಗಳು",
        subtitle: "T = 1.0 ನಲ್ಲಿ ಮೂಲ ವಿತರಣೆ (ಯಾವುದೇ ಮರುಮಾಪನವಿಲ್ಲ)",
        explanation: "T = 1.0 ನಲ್ಲಿ ಮರುಮಾಪನಗೊಂಡ ಸಂಭವನೀಯತೆಗಳು ಮೂಲ ವಿತರಣೆಗೆ ಸಮನಾಗಿರುತ್ತವೆ. ತೀಕ್ಷ್ಣಗೊಳಿಸಲು T < 1 ಅಥವಾ ಮೃದುಗೊಳಿಸಲು T > 1 ಆಯ್ಕೆಮಾಡಿ.",
        calibrationCaveat: "ಕ್ಯಾಲಿಬ್ರೇಶನ್ ಸುಧಾರಣೆಯನ್ನು ನಿರ್ಧರಿಸಲು held-out ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯ.",
      };
    }
    return {
      direction: "unchanged",
      title: "Same winner, unchanged scores",
      subtitle: "Original distribution at T = 1.0 (no rescaling applied)",
      explanation: "At T = 1.0, rescaled probabilities equal the original distribution exactly. Adjust T below 1 to sharpen or above 1 to soften.",
      calibrationCaveat: "Temperature scaling requires held-out evaluation to assess whether calibration improves.",
    };
  }
  if (loc === "ta-IN") {
    return {
      direction: "softer",
      title: "அதே வெற்றியாளர், மென்மையான மதிப்பெண்கள்",
      subtitle: `T = ${formattedT} இல் மறுஅளவிடப்பட்ட நிகழ்தகவுகள் (வகுப்புகளில் பரவுகிறது)`,
      explanation: `வெப்பநிலையை 1-க்கு மேல் உயர்த்துவது (T = ${formattedT}) விநியோகத்தை மென்மையாக்குகிறது; தரவரிசை மாறாமல் பிற வகுப்புகளுக்கும் நிகழ்தகவு பரவுகிறது.`,
      calibrationCaveat: "மென்மையாக்குதல் மட்டும் அளவுத்திருத்தத்தை மேம்படுத்துகிறது என்பதற்கான சான்றல்ல (held-out மதிப்பீடு தேவை).",
    };
  }
  if (loc === "hi-IN") {
    return {
      direction: "softer",
      title: "वही विजेता, अधिक नरम (सॉफ़्टर) स्कोर",
      subtitle: `T = ${formattedT} पर पुनः स्केल की गई प्रायिकताएँ (सभी वर्गों में फैलती हैं)`,
      explanation: `तापमान को 1 से ऊपर बढ़ाना (T = ${formattedT}) वितरण को अधिक नरम बनाता है और रैंकिंग बदले बिना अन्य वर्गों में प्रायिकता फैलाता है।`,
      calibrationCaveat: "केवल नरम करने से बेहतर कैलिब्रेशन सिद्ध नहीं होता (held-out मूल्यांकन आवश्यक है)।",
    };
  }
  if (loc === "kn-IN") {
    return {
      direction: "softer",
      title: "ಅದೇ ವಿಜೇತರು, ಹೆಚ್ಚು ಮೃದುವಾದ (ಸಾಫ್ಟರ್) ಅಂಕಗಳು",
      subtitle: `T = ${formattedT} ನಲ್ಲಿ ಮರುಮಾಪನಗೊಂಡ ಸಂಭವನೀಯತೆಗಳು (ವರ್ಗಗಳಲ್ಲಿ ಹರಡುತ್ತದೆ)`,
      explanation: `ತಾಪಮಾನವನ್ನು 1 ಕ್ಕಿಂತ ಹೆಚ್ಚಿಸುವುದರಿಂದ (T = ${formattedT}) ವಿತರಣೆ ಮೃದುವಾಗುತ್ತದೆ; ಶ್ರೇಣೀಕರಣ ಬದಲಾಗದೆ ಇತರ ವರ್ಗಗಳಿಗೂ ಸಂಭವನೀಯತೆ ಹರಡುತ್ತದೆ.`,
      calibrationCaveat: "ಮೃದುಗೊಳಿಸುವುದರಿಂದ ಉತ್ತಮ ಕ್ಯಾಲಿಬ್ರೇಶನ್ ಸಾಬೀತಾಗುವುದಿಲ್ಲ (held-out ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯ).",
    };
  }
  return {
    direction: "softer",
    title: "Same winner, softer scores",
    subtitle: `Original distribution and rescaled probabilities at T = ${formattedT} (spreads mass across classes)`,
    explanation: `Raising temperature above 1 (T = ${formattedT}) softens the distribution, spreading probability mass across runner-up classes while preserving ranking.`,
    calibrationCaveat: "Softening does NOT establish better calibration without held-out evaluation.",
  };
}

export interface ConformalTargetDescription {
  targetPct: number;
  alpha: string;
  heading: string;
  summary: string;
  caveat: string;
}

/** Target-bound conformal descriptions strictly distinguishing target vs achieved coverage (D06), localized EN/TA/HI/KN. */
export function describeConformalTarget(targetCoverage: number, uiLocale = "en-US"): ConformalTargetDescription {
  const safe = Number.isFinite(targetCoverage) ? Math.min(0.99, Math.max(0.5, targetCoverage)) : 0.9;
  const targetPct = Math.round(safe * 100);
  const alpha = (1 - safe).toFixed(2);
  const loc = normalizeUiLocale(uiLocale);
  if (loc === "ta-IN") {
    return {
      targetPct,
      alpha,
      heading: `இலக்கு ${targetPct}% உள்ளடக்கம் (α = ${alpha})`,
      summary: `குழு வரம்புக்குக் கீழே அல்லது சமமாக உள்ள லேபிள்கள் தொகுப்பில் சேரும். ${targetPct}% இலக்கு (α = ${alpha}) இந்தத் தனிப்பட்ட கோரிக்கைக்கான உத்தரவாதம் அல்ல.`,
      caveat: `இலக்கு உள்ளடக்கம் (${targetPct}%) என்பதும் அனுபவப்பூர்வமாகப் பெற்ற உள்ளடக்கமும் (தற்போது கிடைக்கவில்லை) வேறுபட்டவை.`,
    };
  }
  if (loc === "hi-IN") {
    return {
      targetPct,
      alpha,
      heading: `लक्ष्य ${targetPct}% कवरेज (α = ${alpha})`,
      summary: `समूह कटऑफ के बराबर या उससे कम स्कोर वाले लेबल सेट में शामिल होते हैं। ${targetPct}% लक्ष्य (α = ${alpha}) इस एकल अनुरोध की गारंटी नहीं है।`,
      caveat: `लक्ष्य कवरेज (${targetPct}%) वास्तविक प्राप्त कवरेज से भिन्न है, जो वर्तमान में अनुपलब्ध है।`,
    };
  }
  if (loc === "kn-IN") {
    return {
      targetPct,
      alpha,
      heading: `ಗುರಿ ${targetPct}% ವ್ಯಾಪ್ತಿ (α = ${alpha})`,
      summary: `ಗುಂಪಿನ ಮಿತಿಗಿಂತ ಕಡಿಮೆ ಅಥವಾ ಸಮನಾದ ಲೇಬಲ್‌ಗಳು ಸೆಟ್‌ನಲ್ಲಿ ಸೇರುತ್ತವೆ. ${targetPct}% ಗುರಿ (α = ${alpha}) ಈ ವೈಯಕ್ತಿಕ ವಿನಂತಿಗೆ ಖಾತರಿಯಲ್ಲ.`,
      caveat: `ಗುರಿ ವ್ಯಾಪ್ತಿ (${targetPct}%) ಮತ್ತು ನಿಜವಾಗಿ ಪಡೆದ ವ್ಯಾಪ್ತಿ (ಪ್ರಸ್ತುತ ಲಭ್ಯವಿಲ್ಲ) ವಿಭಿನ್ನವಾಗಿವೆ.`,
    };
  }
  return {
    targetPct,
    alpha,
    heading: `Target ${targetPct}% coverage (α = ${alpha})`,
    summary: `Labels at or below the group cutoff enter the set. A ${targetPct}% coverage target (α = ${alpha}) is not a guarantee for this individual request.`,
    caveat: `Target coverage (${targetPct}%) is distinct from empirically achieved coverage, which is currently Unavailable (no verified evaluation run attached).`,
  };
}

/**
 * Authoritative flagship ₹10,000 Tamil transfer base distribution (D07).
 * Exactly matches `base_probs` in backend `handle_v2_lab_temperature`.
 */
export const FLAGSHIP_TRANSFER_CALIBRATION_PROBS = [
  { id: "credit_delayed", label: "Credit delayed", pct: 91, probability: 0.91, colorFront: "#2ba68f", colorTop: "#7fe9cd", colorSide: "#1e7c6d", note: "Customer checks recipient bank; delays wrongly if funds never left the sender account." },
  { id: "debit_missing", label: "Debit missing", pct: 6, probability: 0.06, colorFront: "#3f7fb5", colorTop: "#7cb4e4", colorSide: "#2a5d89", note: "Transaction failed before debiting. Sending delayed-credit guidance wastes critical time." },
  { id: "beneficiary_hold", label: "Beneficiary hold", pct: 2, probability: 0.02, colorFront: "#b5853f", colorTop: "#f2be6b", colorSide: "#825b21", note: "Recipient bank or account limit hold delays settlement." },
  { id: "other", label: "Other", pct: 1, probability: 0.01, colorFront: "#768995", colorTop: "#a4b6c1", colorSide: "#586b77", note: "Other reversal, duplicate, or account status check required." },
] as const;

/** Exact log-probability temperature scaling matching backend scale_probabilities_temperature. */
export function computeScaledTransferProbs(temperature: number): number[] {
  const tVal = Number.isFinite(temperature) && temperature > 0 ? temperature : 1.0;
  const scaledLog = FLAGSHIP_TRANSFER_CALIBRATION_PROBS.map((item) => Math.log(Math.max(item.probability, 1e-12)) / tVal);
  const maxLog = Math.max(...scaledLog);
  const exps = scaledLog.map((v) => Math.exp(v - maxLog));
  const total = exps.reduce((a, b) => a + b, 0);
  return exps.map((v) => v / total);
}
