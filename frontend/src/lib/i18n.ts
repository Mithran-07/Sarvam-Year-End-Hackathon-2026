export type UiLocale = "en-US" | "ta-IN" | "hi-IN" | "kn-IN";

export interface UiCopy {
  nav: {
    home: string;
    playground: string;
    stories: string;
    lab: string;
    explore: string;
    tryViveka: string;
    showcase: string;
    voice: string;
    languages: string;
    research: string;
    guidedDemo: string;
    skipToContent: string;
    interfaceLanguage: string;
    themeLight: string;
    themeDark: string;
    openMenu: string;
    closeMenu: string;
    exploreDesc: {
      showcase: string;
      voice: string;
      languages: string;
      research: string;
      guidedDemo: string;
    };
  };
  decisions: {
    Accept: string;
    Clarify: string;
    Escalate: string;
  };
  home: {
    eyebrow: string;
    heroLine1: string;
    heroWhenTo: string;
    heroAct: string;
    heroAsk: string;
    heroOr: string;
    heroEscalate: string;
    heroLead: string;
    watchDemo: string;
    guidedTour: string;
    explorePrism: string;
    sec1Kicker: string;
    sec1Heading1: string;
    sec1Heading2: string;
    tabTransfer: string;
    tabTravel: string;
    tabSupport: string;
    scenarios: {
      transfer: { request: string; reason: string; choices: [string, string, string] };
      travel: { request: string; reason: string; choices: [string, string, string] };
      support: { request: string; reason: string; choices: [string, string, string] };
    };
    sec2Kicker: string;
    sec2Title1: string;
    sec2Title2: string;
    sec2Lead: string;
    startGuidedDemo: string;
    viewPoster: string;
    filmPending: string;
    sec3Kicker: string;
    sec3Meta: string;
    sec3Title: string;
    sec3Lead: string;
    playStory: string;
    expHeading: string;
    expLabTitle: string;
    expLabSub: string;
    expLangTitle: string;
    expLangSub: string;
    pillarsHeading: string;
    pillars: Array<{ tag: string; title: string; body: string }>;
    viewResearch: string;
    footerTagline: string;
    footerSub: string;
    footerResearch: string;
  };
  playground: {
    heading: string;
    subtitle: string;
    engineOffline: string;
    engineLive: string;
    engineLiveUnavailable: string;
    engineLiveReady: string;
    modeSynthetic: string;
    modeFixture: string;
    modeVoice: string;
    docUnavailable: string;
    inputLanguageLabel: string;
    primaryGroupLabel: string;
    exploratoryGroupLabel: string;
    analyze: string;
    analyzeLive: string;
    analyzing: string;
    reset: string;
    tryAnother: string;
    offlineBanner: string;
    helperSynthetic: string;
    helperFixture: string;
    helperCustom: string;
    fixturesHeading: string;
    policyHeading: string;
    policyIndependentNote: string;
    techDetail: string;
    hideDetail: string;
    unavailableTitle: string;
    backendError: string;
    retry: string;
    placeholder: string;
    resetToSynthetic: string;
    loadSyntheticExample: string;
    loadOfflineFixture: string;
    clarificationHeading: string;
    confirmChoice: string;
    changeSelection: string;
    confirming: string;
    topCandidate: string;
    receiptHeading: string;
    verifyReceipt: string;
    verifying: string;
    downloadJson: string;
    historyHeading: string;
    historySub: string;
    clearHistory: string;
    verify: string;
    switchToOffline: string;
    syncInputToUi: string;
    liveConsentText: string;
    liveAdvisoryText: string;
  };
  lab: {
    heading: string;
    subtitle: string;
    syntheticLabel: string;
    tabs: {
      threshold: string;
      temperature: string;
      conformal: string;
      mondrian: string;
      riskCoverage: string;
      policies: string;
    };
    reset: string;
    readMethodology: string;
    languageLabel: string;
    cutoffLabel: string;
    temperatureLabel: string;
    targetCoverageLabel: string;
    scenarioLabel: string;
    showMath: string;
    hideMath: string;
    showDataTable: string;
    acceptedLabel: string;
    withheldLabel: string;
    automatedLabel: string;
    selectiveRiskLabel: string;
    undefinedZeroAccepted: string;
    achievedCoverageLabel: string;
    unavailableLabel: string;
    inSetLabel: string;
    excludedLabel: string;
    pendingEvaluation: string;
    globalPoolingLabel: string;
    noProhibited: string;
    coverageAxisLabel: string;
    riskAxisLabel: string;
    confidenceAxisLabel: string;
    countAxisLabel: string;
  };
  stories: {
    libraryHeading: string;
    librarySub: string;
    playStory: string;
    moreHeading: string;
    moreSub: string;
    plannedBadge: string;
    syntheticStory: string;
    narrationUnavailable: string;
    backToLibrary: string;
    prev: string;
    play: string;
    pause: string;
    next: string;
    restart: string;
    speed: string;
    fullscreen: string;
    captions: string;
    captionsOff: string;
    chapters: [string, string, string, string, string, string];
    storyTitle: string;
    requestMeta: string;
    chooseFirstHint: string;
    tryAnotherPath: string;
    compareEndings: string;
    openLab: string;
  };
  showcase: {
    tabs: [string, string, string, string, string];
    resetView: string;
    rotateLeft: string;
    rotateRight: string;
    zoomIn: string;
    zoomOut: string;
    view2D: string;
    view3D: string;
    nextStage: string;
    startTour: string;
    openLab: string;
    syntheticCaption: string;
    dragHint: string;
    languageLabel: string;
    stages: Array<{ title: string; copy: string }>;
  };
  languages: {
    subtitle: string;
    compareAll: string;
    comparePolicies: string;
    voicePreviewIn: string;
    reviewStatus: string;
    voiceTrack: string;
    notConnectedOffline: string;
    matrixHeading: string;
    matrixSub: string;
    cols: {
      language: string;
      code: string;
      uiLocalized: string;
      prism: string;
      saaras: string;
      bulbul: string;
      tier: string;
    };
    yes: string;
    no: string;
    inputOnly: string;
    primaryUncertified: string;
    exploratory: string;
    illustrativeBadge: string;
  };
  research: {
    eyebrow: string;
    heading: string;
    subtitle: string;
    exploreSynthetic: string;
    guidedDemo: string;
    unavailableBadge: string;
    navSections: [string, string, string, string, string];
    sec1Title: string;
    sec2Title: string;
    sec3Title: string;
    sec4Title: string;
    sec5Title: string;
    referencesSub: string;
    noCrossrefDoi: string;
    sec1Sub: string;
    theoryLabel: string;
    syntheticNote: string;
    compareInLab: string;
  };
  demo: {
    title: string;
    durationMeta: string;
    exit: string;
    previous: string;
    restart: string;
    skipToEvidence: string;
    exploreIndependently: string;
    ctas: [string, string, string, string, string, string, string];
  };
  voice: {
    heading: string;
    subtitleOffline: string;
    subtitleLive: string;
    modeOffline: string;
    modeLive: string;
    modeLiveReady: string;
    modeLiveUnavailable: string;
    startPreview: string;
    verifyAudioBlocked: string;
    switchToText: string;
    cancel: string;
    disabledBadge: string;
    previewHeading: string;
    previewBody: string;
    safeguardsEyebrow: string;
    safeguardsHeading: string;
    openPlaygroundFallback: string;
    audioPlaybackUnavailable: string;
    confirmChoicePreview: string;
    useScriptedSample: string;
    safeguards: Array<{ label: string; body: string }>;
  };
  translationReviewNote: string;
}

const EN: UiCopy = {
  nav: {
    home: "Home",
    playground: "Playground",
    stories: "Stories",
    lab: "Lab",
    explore: "Explore",
    tryViveka: "Try Viveka",
    showcase: "3D Showcase",
    voice: "Viveka Voice",
    languages: "Language Explorer",
    research: "Research & Evidence",
    guidedDemo: "Guided Judge Demo",
    skipToContent: "Skip to main content",
    interfaceLanguage: "Interface language",
    themeLight: "Switch to light theme",
    themeDark: "Switch to dark theme",
    openMenu: "Open navigation menu",
    closeMenu: "Close navigation menu",
    exploreDesc: {
      showcase: "Optical prism, probabilities & decision space",
      voice: "Gated preview & microphone permission states",
      languages: "Tamil, Hindi, Kannada & English comparison",
      research: "Protocol, references, provenance & limitations",
      guidedDemo: "2½ min interactive 7-step walkthrough",
    },
  },
  decisions: { Accept: "Accept", Clarify: "Clarify", Escalate: "Escalate" },
  home: {
    eyebrow: "MULTILINGUAL AI RELIABILITY",
    heroLine1: "AI that knows",
    heroWhenTo: "when to",
    heroAct: "act",
    heroAsk: "ask",
    heroOr: "or",
    heroEscalate: "escalate",
    heroLead:
      "Explore how AI handles uncertainty across languages through interactive stories, decision simulations and scientific visualizations.",
    watchDemo: "Watch Demo",
    guidedTour: "Guided tour",
    explorePrism: "Explore the prism",
    sec1Kicker: "01  /  TRY A DECISION  ·  SYNTHETIC SCENARIO",
    sec1Heading1: "Confidence is not the",
    sec1Heading2: "same as reliability.",
    tabTransfer: "Transfer",
    tabTravel: "Travel",
    tabSupport: "Support",
    scenarios: {
      transfer: {
        request: "“My ₹10,000 transfer is missing.”",
        reason: "The model gives a delayed credit 91%. But was the money ever deducted? Choose what to do next.",
        choices: [
          "Check the recipient’s credit first",
          "Ask whether the money was deducted",
          "Hold for human review",
        ],
      },
      travel: {
        request: "“Change tomorrow’s train or refund me.”",
        reason: "Reschedule (58%) and cancel-and-refund (34%) compete. Acting blindly risks losing the seat.",
        choices: [
          "Reschedule to the next train",
          "Confirm reschedule vs refund first",
          "Hold booking change for review",
        ],
      },
      support: {
        request: "“Charged twice and receipt won’t open.”",
        reason: "Two separate queues apply (billing 67%, app bug 27%). One-label routing drops half the issue.",
        choices: [
          "Route to billing team only",
          "Ask which issue to prioritize",
          "Flag both queues for review",
        ],
      },
    },
    sec2Kicker: "02  /  PRODUCT DEMO",
    sec2Title1: "One question.",
    sec2Title2: "Three choices.",
    sec2Lead: "Follow a missing transfer from a Tamil message to a decision, or watch the 3-minute public product film (external link).",
    startGuidedDemo: "Start guided demo",
    viewPoster: "View poster",
    filmPending: "03:00  /  16:9 · EXTERNAL FILM",
    sec3Kicker: "03  /  PLAYABLE STORY",
    sec3Meta: "02:30  /  Tamil + English",
    sec3Title: "The ₹10,000 Misunderstanding",
    sec3Lead: "A transfer is missing. The AI is confident. Would you let it act, ask a question, or call for review?",
    playStory: "Play the story",
    expHeading: "Experiment with uncertainty.",
    expLabTitle: "Interactive Lab",
    expLabSub: "Change the cutoff. See which requests are held back.",
    expLangTitle: "Language Explorer",
    expLangSub: "Read one transfer request in four languages.",
    pillarsHeading: "What makes a prediction reliable?",
    pillars: [
      { tag: "01 / MODEL", title: "Raw prediction", body: "Sarvam Prism proposes likely meanings for a request. Public demo uses fixtures & labeled synthetic data." },
      { tag: "02 / CALIBRATION", title: "Reliability analysis", body: "Calibration checks how scores relate to past outcomes without changing top-1 rankings." },
      { tag: "03 / POLICIES", title: "Policy comparison", body: "Compare a fixed cutoff, selective prediction and conformal sets independently." },
      { tag: "04 / RESPONSE", title: "Decision", body: "Proceed, ask for missing context or withhold action for review." },
    ],
    viewResearch: "View research",
    footerTagline: "Intelligence with judgment.",
    footerSub: "Viveka AI (formerly ConformaIndic) · Zero external actions",
    footerResearch: "Research & Limits",
  },
  playground: {
    heading: "What would you like to check?",
    subtitle: "See when Viveka can accept, when it asks for a missing detail, and when automation is withheld.",
    engineOffline: "Offline preview",
    engineLive: "Live Sarvam API",
    engineLiveUnavailable: "Unavailable offline",
    engineLiveReady: "Ready",
    modeSynthetic: "T · Synthetic scenarios",
    modeFixture: "Backend fixture",
    modeVoice: "Voice preview",
    docUnavailable: "Document unavailable",
    inputLanguageLabel: "Analysis language",
    primaryGroupLabel: "Primary (UI + benchmark tier)",
    exploratoryGroupLabel: "Exploratory input languages (live API)",
    analyze: "Analyze",
    analyzeLive: "Analyze live",
    analyzing: "Analyzing…",
    reset: "Reset",
    tryAnother: "TRY ANOTHER SCENARIO",
    offlineBanner: "Offline preview · No provider calls · No external actions",
    helperSynthetic: "Scripted synthetic example · No live account access",
    helperFixture: "Validated offline backend fixture · NOT live Sarvam Prism",
    helperCustom: "Custom text · Offline mode returns Unavailable unless matched to a fixture",
    fixturesHeading: "Real offline backend fixtures (curated):",
    policyHeading: "Independent policy comparison",
    policyIndependentNote: "Evaluated separately — not sequential",
    techDetail: "Technical detail",
    hideDetail: "Hide technical detail",
    unavailableTitle: "No score fabricated for unmatched input",
    backendError: "Backend unavailable",
    retry: "Retry",
    placeholder: "Select a curated scenario below or type a request...",
    resetToSynthetic: "Reset to matching synthetic scenario",
    loadSyntheticExample: "Load synthetic ₹10,000 example",
    loadOfflineFixture: "Load offline backend fixture",
    clarificationHeading: "Single clarification turn (explicit confirmation required)",
    confirmChoice: "Confirm choice & issue receipt",
    changeSelection: "Change selection",
    confirming: "Confirming…",
    topCandidate: "Top candidate",
    receiptHeading: "Offline receipt",
    verifyReceipt: "Verify receipt",
    verifying: "Verifying…",
    downloadJson: "Download JSON",
    historyHeading: "Session receipt history",
    historySub: "Verified unsigned envelopes stored in browser sessionStorage only — no server storage.",
    clearHistory: "Clear history",
    verify: "Verify",
    switchToOffline: "Switch to Offline preview",
    syncInputToUi: "Switch input example to match interface language",
    liveConsentText: "I consent to send this text to the authorized live Sarvam API (zero automatic retries).",
    liveAdvisoryText: "Include Sarvam 105B advisory explanation (never overrides verdict)",
  },
  lab: {
    heading: "Interactive Lab",
    subtitle: "Explore how cutoffs, calibration, conformal sets, and independent policies behave.",
    syntheticLabel: "Synthetic demonstration / Not measured results",
    tabs: {
      threshold: "Threshold",
      temperature: "Temperature",
      conformal: "Conformal sets",
      mondrian: "Mondrian APS",
      riskCoverage: "Risk–coverage",
      policies: "Compare policies",
    },
    reset: "Reset",
    readMethodology: "Read the methodology",
    languageLabel: "Language",
    cutoffLabel: "Confidence cutoff",
    temperatureLabel: "Temperature T (must be > 0)",
    targetCoverageLabel: "Target coverage (1 − α)",
    scenarioLabel: "Scenario",
    showMath: "Show mathematical formula",
    hideMath: "Hide math",
    showDataTable: "View accessible data table",
    acceptedLabel: "accepted",
    withheldLabel: "withheld",
    automatedLabel: "automated",
    selectiveRiskLabel: "Selective risk",
    undefinedZeroAccepted: "Undefined (0 accepted)",
    achievedCoverageLabel: "Achieved empirical coverage",
    unavailableLabel: "Unavailable",
    inSetLabel: "In set",
    excludedLabel: "Excluded",
    pendingEvaluation: "Pending evaluation",
    globalPoolingLabel: "Global pooling",
    noProhibited: "No (prohibited)",
    coverageAxisLabel: "Coverage (% accepted)",
    riskAxisLabel: "Selective risk (error % on accepted)",
    confidenceAxisLabel: "Confidence score (%)",
    countAxisLabel: "Items (count)",
  },
  stories: {
    libraryHeading: "Playable Stories",
    librarySub: "Step into a fictional dilemma. Choose how the AI responds, then compare the hypothetical consequences.",
    playStory: "Play the story",
    moreHeading: "More stories in development",
    moreSub: "Honest availability status: these previews are planned concepts — only the flagship story above is playable today.",
    plannedBadge: "Preview only · Planned",
    syntheticStory: "Synthetic story",
    narrationUnavailable: "Narration unavailable",
    backToLibrary: "Library",
    prev: "Prev",
    play: "Play",
    pause: "Pause",
    next: "Next",
    restart: "Restart",
    speed: "Speed",
    fullscreen: "Fullscreen",
    captions: "Captions",
    captionsOff: "Off",
    chapters: ["01 Request", "02 Prediction", "03 Alternatives", "04 Policies", "05 Your decision", "06 Consequences"],
    storyTitle: "The ₹10,000 Misunderstanding",
    requestMeta: "Tamil request / Illustrative scores",
    chooseFirstHint: "Choose Accept, Clarify, or Escalate at Scene 5 first",
    tryAnotherPath: "Try another path",
    compareEndings: "Compare endings",
    openLab: "Open the Lab",
  },
  showcase: {
    tabs: ["01 Prism", "02 Probabilities", "03 Calibration", "04 Prediction set", "05 Decisions"],
    resetView: "Reset view",
    rotateLeft: "Rotate −",
    rotateRight: "Rotate +",
    zoomIn: "Zoom +",
    zoomOut: "Zoom −",
    view2D: "Figma 2D study",
    view3D: "Interactive 3D orbit",
    nextStage: "Next stage",
    startTour: "Start guided tour",
    openLab: "Open Lab",
    syntheticCaption: "Synthetic example. This is not a view of neural activity.",
    dragHint: "Drag or use Left/Right keys to orbit",
    languageLabel: "Language",
    stages: [
      {
        title: "The Intelligence Prism",
        copy: "A Tamil message has more than one possible meaning. Sarvam Prism ranks the candidates. A separate policy decides how to respond.",
      },
      {
        title: "The Probability Landscape",
        copy: "Using the flagship ₹10,000 Tamil transfer (91% / 6% / 2% / 1% — identical to Stage 03), select a column to inspect each meaning.",
      },
      {
        title: "The Calibration Chamber",
        copy: "Temperature scaling rescales the same 4-class ₹10,000 distribution in log-probability space. Ranking is unchanged; calibration requires held-out evaluation.",
      },
      {
        title: "Conformal Prediction Space",
        copy: "Distinct illustrative APS nonconformity score space. Labels at or below the group cutoff enter the set. Target coverage is distinct from empirical coverage.",
      },
      {
        title: "The Decision Junction",
        copy: "Return to the flagship ₹10,000 example (91% top score). Each policy evaluates the same request independently.",
      },
    ],
  },
  languages: {
    subtitle: "Read one transfer request in four languages.",
    compareAll: "Compare all",
    comparePolicies: "Compare policies",
    voicePreviewIn: "Voice preview in",
    reviewStatus: "Review status",
    voiceTrack: "Voice audio track",
    notConnectedOffline: "Not connected offline",
    matrixHeading: "Interface languages (4) vs Backend input languages",
    matrixSub: "Full UI localization covers EN, TA, HI, and KN. Exploratory input languages are available for live API pathways only and cannot receive empirical certification.",
    cols: {
      language: "Language",
      code: "Code",
      uiLocalized: "UI Localized",
      prism: "Prism / 105B",
      saaras: "Saaras STT",
      bulbul: "Bulbul TTS",
      tier: "Tier",
    },
    yes: "Yes",
    no: "No",
    inputOnly: "Input only",
    primaryUncertified: "Primary (uncertified)",
    exploratory: "Exploratory",
    illustrativeBadge: "Illustrative wording · No ranking claimed",
  },
  research: {
    eyebrow: "ConformaIndic / Research and Evidence",
    heading: "When should AI act?",
    subtitle: "One Tamil request, three possible decisions. Compare how each independent rule treats the same prediction, then see what evidence would be needed to trust it.",
    exploreSynthetic: "Explore synthetic data",
    guidedDemo: "Guided demo",
    unavailableBadge: "Empirical results unavailable",
    navSections: ["01 Policies", "02 Protocol", "03 Evidence", "04 Inventory", "05 References"],
    sec1Title: "01 / Three independent policies",
    sec2Title: "02 / Frozen protocol parameters",
    sec3Title: "03 / Evidence & limitations",
    sec4Title: "04 / Sarvam integration inventory (sanitized)",
    sec5Title: "05 / Primary-source references",
    referencesSub: "External DOI links are passive references only — zero external requests are made at offline runtime.",
    noCrossrefDoi: "No Crossref DOI",
    sec1Sub: "Sarvam Prism supplies candidate intents and scores. Each policy evaluates the same request independently — not another policy's output.",
    theoryLabel: "Theory",
    syntheticNote: "Synthetic example / Tamil transfer",
    compareInLab: "Compare in Lab",
  },
  demo: {
    title: "Guided demo",
    durationMeta: "2½ min / Synthetic scenario",
    exit: "Exit tour",
    previous: "Previous",
    restart: "Restart",
    skipToEvidence: "Skip to evidence",
    exploreIndependently: "Explore independently",
    ctas: [
      "Read the message",
      "See raw prediction",
      "Compare policies",
      "Choose a decision",
      "See the methods",
      "Check the evidence",
      "Inspect research",
    ],
  },
  voice: {
    heading: "Viveka Voice",
    subtitleOffline: "Scripted offline preview (zero microphone bytes sent).",
    subtitleLive: "Live pipeline: Microphone → Saaras STT → Prism → Confirmation → Bulbul TTS.",
    modeOffline: "Offline preview",
    modeLive: "Live Voice (Saaras + Prism + Bulbul)",
    modeLiveReady: "Ready",
    modeLiveUnavailable: "Unavailable offline",
    startPreview: "Start preview",
    verifyAudioBlocked: "Verify raw audio blocked",
    switchToText: "Switch to text",
    cancel: "Cancel / Reset",
    disabledBadge: "Live mic upload disabled offline",
    previewHeading: "Preview a scripted voice exchange",
    previewBody: "Viveka never activates your microphone automatically and rejects raw audio uploads in offline public mode.",
    safeguardsEyebrow: "Voice safeguards",
    safeguardsHeading: "Honest voice boundaries",
    openPlaygroundFallback: "Open in Playground (text fallback)",
    audioPlaybackUnavailable: "Audio playback unavailable offline · No external action taken",
    confirmChoicePreview: "Confirm choice & preview reply",
    useScriptedSample: "Use scripted sample",
    safeguards: [
      { label: "Server-side credentials only", body: "live service keys are never exposed to the browser." },
      { label: "Zero silent fallbacks", body: "failed live calls report unavailable rather than substituting scripted text or synthetic audio." },
      { label: "Human-in-the-loop", body: "transcripts must be reviewed and confirmed before intent analysis runs." },
      { label: "Approved speech only", body: "spoken replies use validated advisory scripts with no unverified claims." },
      { label: "Recording limits", body: "voice clips are capped at 30 seconds in REST mode." },
    ],
  },
  translationReviewNote: "English reference copy.",
};

const TA: UiCopy = {
  nav: {
    home: "முகப்பு",
    playground: "ஆய்வுக்களம்",
    stories: "கதைகள்",
    lab: "ஆய்வகம்",
    explore: "ஆராய்க",
    tryViveka: "முயல்க",
    showcase: "3D காட்சி",
    voice: "குரல்",
    languages: "மொழிகள்",
    research: "ஆய்வு & ஆதாரம்",
    guidedDemo: "வழிகாட்டி அறிமுகம்",
    skipToContent: "முக்கிய உள்ளடக்கத்திற்குச் செல்க",
    interfaceLanguage: "இடைமுக மொழி",
    themeLight: "வெளிச்ச பயன்முறைக்கு மாறு",
    themeDark: "இருள் பயன்முறைக்கு மாறு",
    openMenu: "வழிசெலுத்தல் மெனுவைத் திற",
    closeMenu: "மெனுவை மூடு",
    exploreDesc: {
      showcase: "ஒளியியல் முப்பட்டகம், நிகழ்தகவுகள் மற்றும் முடிவு வெளி",
      voice: "பாதுகாக்கப்பட்ட முன்னோட்டம் மற்றும் மைக்ரோஃபோன் நிலைகள்",
      languages: "தமிழ், இந்தி, கன்னடம் மற்றும் ஆங்கில ஒப்பீடு",
      research: "நெறிமுறை, குறிப்புகள், ஆதாரம் மற்றும் வரம்புகள்",
      guidedDemo: "2½ நிமிட ஊடாடும் 7-படி பயணம்",
    },
  },
  decisions: { Accept: "ஏற்றுக்கொள்", Clarify: "தெளிவுபடுத்து", Escalate: "மேலாய்வு" },
  home: {
    eyebrow: "பன்மொழி AI நம்பகத்தன்மை",
    heroLine1: "எப்போது",
    heroWhenTo: "",
    heroAct: "செயல்பட",
    heroAsk: "கேட்க",
    heroOr: "அல்லது",
    heroEscalate: "மேலாய்வு செய்ய",
    heroLead:
      "ஊடாடும் கதைகள், முடிவு உருவகப்படுத்துதல்கள் மற்றும் அறிவியல் காட்சிகள் மூலம் பன்மொழி AI நிச்சயமற்ற தன்மையை எவ்வாறு கையாளுகிறது என்பதை அறியுங்கள்.",
    watchDemo: "அறிமுகம் காண்க",
    guidedTour: "வழிகாட்டி பயணம்",
    explorePrism: "முப்பட்டகத்தை ஆராய்க",
    sec1Kicker: "01  /  முடிவு தேர்வு  ·  கற்பனை எடுத்துக்காட்டு",
    sec1Heading1: "நம்பிக்கை என்பது",
    sec1Heading2: "நம்பகத்தன்மை அல்ல.",
    tabTransfer: "பரிமாற்றம்",
    tabTravel: "பயணம்",
    tabSupport: "உதவி",
    scenarios: {
      transfer: {
        request: "“நான் அனுப்பிய ₹10,000 இன்னும் வரவில்லை.”",
        reason: "மாதிரி தாமதமான வரவுக்கு 91% அளிக்கிறது. ஆனால் பணம் கழிக்கப்பட்டதா? அடுத்த படியைத் தேர்வு செய்யவும்.",
        choices: [
          "முதலில் பெறுநர் வரவைச் சரிபார்க்கவும்",
          "பணம் கழிக்கப்பட்டதா என்று கேட்கவும்",
          "மனித மேலாய்வுக்கு நிறுத்தி வைக்கவும்",
        ],
      },
      travel: {
        request: "“நாளைய ரயிலை மாற்றுங்கள் அல்லது பணத்தைத் திருப்புங்கள்.”",
        reason: "மாற்றம் (58%) மற்றும் ரத்து (34%) போட்டியிடுகின்றன. நேரடியாக செயல்படுவது இருக்கையை இழக்கச் செய்யலாம்.",
        choices: [
          "அடுத்த ரயிலுக்கு மாற்றவும்",
          "முதலில் மாற்றமா ரத்தா என்று உறுதிப்படுத்தவும்",
          "ஆய்வுக்காக மாற்றத்தை நிறுத்தவும்",
        ],
      },
      support: {
        request: "“இரண்டு முறை கட்டணம் வசூலிக்கப்பட்டது; ரசீது திறக்கவில்லை.”",
        reason: "இரு பிரிவுகள் தொடர்புடையவை (கட்டணம் 67%, செயலி பிழை 27%). ஒரு பிரிவு மட்டும் பாதியை விட்டுவிடும்.",
        choices: [
          "கட்டணப் பிரிவுக்கு மட்டும் அனுப்பவும்",
          "எந்த சிக்கலுக்கு முன்னுரிமை என்று கேட்கவும்",
          "இரு பிரிவுகளையும் ஆய்வுக்கு அனுப்பவும்",
        ],
      },
    },
    sec2Kicker: "02  /  தயாரிப்பு அறிமுகம்",
    sec2Title1: "ஒரு கேள்வி.",
    sec2Title2: "மூன்று தேர்வுகள்.",
    sec2Lead: "ஒரு தமிழ் செய்தியில் இருந்து முடிவு வரை காணுங்கள், அல்லது 3 நிமிட பொது அறிமுகக் காணொளியைப் (வெளிப்புற இணைப்பு) பாருங்கள்.",
    startGuidedDemo: "வழிகாட்டி அறிமுகம்",
    viewPoster: "சுவரொட்டி காண்க",
    filmPending: "03:00  /  16:9 · வெளிப்புற காணொளி",
    sec3Kicker: "03  /  விளையாடும் கதை",
    sec3Meta: "02:30  /  தமிழ் + ஆங்கிலம்",
    sec3Title: "₹10,000 தவறான புரிதல்",
    sec3Lead: "பணப் பரிமாற்றம் வரவில்லை. AI 91% உறுதியாக உள்ளது. அதை செயல்பட விடுவீர்களா, கேள்வி கேட்பீர்களா, அல்லது மேலாய்வுக்கு அனுப்புவீர்களா?",
    playStory: "கதையைத் தொடங்கு",
    expHeading: "நிச்சயமற்ற தன்மையை ஆராயுங்கள்.",
    expLabTitle: "ஊடாடும் ஆய்வகம்",
    expLabSub: "வரம்பை மாற்றி எந்த கோரிக்கைகள் நிறுத்தப்படுகின்றன என்பதைப் பாருங்கள்.",
    expLangTitle: "மொழி ஆராய்ச்சி",
    expLangSub: "ஒரே கோரிக்கையை நான்கு மொழிகளில் ஒப்பிடுங்கள்.",
    pillarsHeading: "ஒரு கணிப்பை நம்பகமானதாக்குவது எது?",
    pillars: [
      { tag: "01 / மாதிரி", title: "அடிப்படை கணிப்பு", body: "Sarvam Prism சாத்தியமான அர்த்தங்களை முன்வைக்கிறது. பொது டெமோ கற்பனை மற்றும் ஆஃப்லைன் தரவைப் பயன்படுத்துகிறது." },
      { tag: "02 / அளவீடு", title: "நம்பகத்தன்மை பகுப்பாய்வு", body: "வரிசை மாற்றாமல் மதிப்பெண்கள் கடந்த முடிவுகளுடன் எவ்வாறு பொருந்துகின்றன என்பதைச் சரிபார்க்கிறது." },
      { tag: "03 / கொள்கைகள்", title: "கொள்கை ஒப்பீடு", body: "நிலையான வரம்பு, தேர்ந்தெடுக்கப்பட்ட கணிப்பு மற்றும் கன்ஃபார்மல் தொகுப்புகளை தனித்தனியாக ஒப்பிடுகிறது." },
      { tag: "04 / பதில்", title: "முடிவு", body: "முன்னேறு, விவரம் கேள், அல்லது மேலாய்வுக்கு நிறுத்தி வை." },
    ],
    viewResearch: "ஆய்வைக் காண்க",
    footerTagline: "தீர்வுத்திறனுடன் கூடிய நுண்ணறிவு.",
    footerSub: "Viveka AI (முன்பு ConformaIndic) · வெளிப்புற செயல் இல்லை",
    footerResearch: "ஆய்வு & வரம்புகள்",
  },
  playground: {
    heading: "எதைச் சரிபார்க்க விரும்புகிறீர்கள்?",
    subtitle: "Viveka எப்போது ஏற்கிறது, எப்போது கேள்வி கேட்கிறது, எப்போது தானியங்கி செயலை நிறுத்துகிறது என்பதைக் காணுங்கள்.",
    engineOffline: "ஆஃப்லைன் முன்னோட்டம்",
    engineLive: "நேரடி Sarvam API",
    engineLiveUnavailable: "ஆஃப்லைனில் இல்லை",
    engineLiveReady: "தயார்",
    modeSynthetic: "T · கற்பனை எடுத்துக்காட்டு",
    modeFixture: "பின்தள தரவு",
    modeVoice: "குரல் முன்னோட்டம்",
    docUnavailable: "ஆவணம் இல்லை",
    inputLanguageLabel: "பகுப்பாய்வு மொழி",
    primaryGroupLabel: "முதன்மை மொழிகள்",
    exploratoryGroupLabel: "ஆய்வு உள்ளீட்டு மொழிகள் (நேரடி API)",
    analyze: "பகுப்பாய்வு செய்க",
    analyzeLive: "நேரடி பகுப்பாய்வு",
    analyzing: "பகுப்பாய்வு நடைபெறுகிறது…",
    reset: "மீட்டமை",
    tryAnother: "வேறொரு எடுத்துக்காட்டு",
    offlineBanner: "ஆஃப்லைன் முன்னோட்டம் · நேரடி API அழைப்புகள் இல்லை",
    helperSynthetic: "கற்பனை எடுத்துக்காட்டு · நேரடி கணக்கு அணுகல் இல்லை",
    helperFixture: "சரிபார்க்கப்பட்ட ஆஃப்லைன் தரவு · நேரடி Sarvam Prism அல்ல",
    helperCustom: "தனிப்பயன் உரை · பொருந்தாத உள்ளீட்டிற்கு ஆஃப்லைனில் கிடைக்காது",
    fixturesHeading: "ஆஃப்லைன் பின்தள எடுத்துக்காட்டுகள்:",
    policyHeading: "சுயாதீனக் கொள்கை ஒப்பீடு",
    policyIndependentNote: "தனித்தனியாக மதிப்பிடப்பட்டது — தொடர் அல்ல",
    techDetail: "தொழில்நுட்ப விவரம்",
    hideDetail: "விவரத்தை மறை",
    unavailableTitle: "பொருந்தாத உள்ளீட்டிற்கு மதிப்பு உருவாக்கப்படவில்லை",
    backendError: "பின்தளம் கிடைக்கவில்லை",
    retry: "மீண்டும் முயற்சி",
    placeholder: "கீழே உள்ள எடுத்துக்காட்டைத் தேர்வு செய்யவும் அல்லது உரையை உள்ளிடவும்...",
    resetToSynthetic: "பொருந்தும் எடுத்துக்காட்டிற்கு மீட்டமை",
    loadSyntheticExample: "கற்பனை ₹10,000 எடுத்துக்காட்டு",
    loadOfflineFixture: "ஆஃப்லைன் தரவை ஏற்று",
    clarificationHeading: "ஒரே தெளிவுபடுத்தல் கேள்வி (உறுதிப்படுத்தல் தேவை)",
    confirmChoice: "தேர்வை உறுதிப்படுத்தி ரசீது பெறு",
    changeSelection: "தேர்வை மாற்று",
    confirming: "உறுதிப்படுத்தப்படுகிறது…",
    topCandidate: "முதன்மை கணிப்பு",
    receiptHeading: "ஆஃப்லைன் ரசீது",
    verifyReceipt: "ரசீதைச் சரிபார்",
    verifying: "சரிபார்க்கப்படுகிறது…",
    downloadJson: "JSON பதிவிறக்கு",
    historyHeading: "அமர்வு ரசீது வரலாறு",
    historySub: "உலாவியின் sessionStorage-இல் மட்டும் சேமிக்கப்படுகிறது.",
    clearHistory: "வரலாற்றை அழி",
    verify: "சரிபார்",
    switchToOffline: "ஆஃப்லைன் முன்னோட்டத்திற்கு மாறு",
    syncInputToUi: "இடைமுக மொழிக்கான எடுத்துக்காட்டை ஏற்று",
    liveConsentText: "இந்த உரையை அங்கீகரிக்கப்பட்ட நேரடி Sarvam API-க்கு அனுப்ப ஒப்புக்கொள்கிறேன்.",
    liveAdvisoryText: "Sarvam 105B விளக்கத்தைச் சேர் (முடிவை மாற்றாது)",
  },
  lab: {
    heading: "ஊடாடும் ஆய்வகம்",
    subtitle: "நம்பிக்கை வரம்புகள், அளவீட்டு சீரமைப்பு, கன்ஃபார்மல் தொகுப்புகள் மற்றும் கொள்கைகளை ஆராயுங்கள்.",
    syntheticLabel: "கற்பனை செயல்விளக்கம் / அளவிடப்பட்ட முடிவு அல்ல",
    tabs: {
      threshold: "வரம்பு",
      temperature: "வெப்பநிலை",
      conformal: "கன்ஃபார்மல்",
      mondrian: "மாண்ட்ரியன் APS",
      riskCoverage: "இடர்–உள்ளடக்கம்",
      policies: "கொள்கை ஒப்பீடு",
    },
    reset: "மீட்டமை",
    readMethodology: "முறைமையைப் படிக்க",
    languageLabel: "மொழி",
    cutoffLabel: "நம்பிக்கை வரம்பு",
    temperatureLabel: "வெப்பநிலை T (> 0)",
    targetCoverageLabel: "இலக்கு உள்ளடக்கம் (1 − α)",
    scenarioLabel: "சூழல்",
    showMath: "கணித சூத்திரத்தைக் காட்டு",
    hideMath: "சூத்திரத்தை மறை",
    showDataTable: "அணுகக்கூடிய தரவு அட்டவணை",
    acceptedLabel: "ஏற்கப்பட்டது",
    withheldLabel: "நிறுத்தப்பட்டது",
    automatedLabel: "தானியங்கி",
    selectiveRiskLabel: "தேர்ந்தெடுக்கப்பட்ட இடர்",
    undefinedZeroAccepted: "வரையறுக்கப்படவில்லை (0 ஏற்கப்பட்டது)",
    achievedCoverageLabel: "பெறப்பட்ட அனுபவ உள்ளடக்கம்",
    unavailableLabel: "கிடைக்கவில்லை",
    inSetLabel: "தொகுப்பில் உள்ளது",
    excludedLabel: "விலக்கப்பட்டது",
    pendingEvaluation: "மதிப்பீடு நிலுவையில்",
    globalPoolingLabel: "உலகளாவிய சேர்க்கை",
    noProhibited: "இல்லை (தடை செய்யப்பட்டது)",
    coverageAxisLabel: "உள்ளடக்கம் (% ஏற்கப்பட்டது)",
    riskAxisLabel: "தேர்ந்தெடுக்கப்பட்ட இடர் (%)",
    confidenceAxisLabel: "நம்பிக்கை மதிப்பெண் (%)",
    countAxisLabel: "எண்ணிக்கை",
  },
  stories: {
    libraryHeading: "விளையாடும் கதைகள்",
    librarySub: "ஒரு கற்பனை சிக்கலுக்குள் சென்று AI எவ்வாறு பதிலளிக்க வேண்டும் என்பதைத் தேர்வு செய்யுங்கள்.",
    playStory: "கதையைத் தொடங்கு",
    moreHeading: "உருவாக்கத்தில் உள்ள கதைகள்",
    moreSub: "இவை திட்டமிடப்பட்ட முன்னோட்டங்கள் மட்டுமே — மேலே உள்ள முதன்மைக் கதை மட்டுமே தற்போது இயக்கக்கூடியது.",
    plannedBadge: "முன்னோட்டம் · திட்டமிடப்பட்டது",
    syntheticStory: "கற்பனைக் கதை",
    narrationUnavailable: "குரல் விவரணை இல்லை",
    backToLibrary: "நூலகம்",
    prev: "முந்தையது",
    play: "இயக்கு",
    pause: "நிறுத்து",
    next: "அடுத்தது",
    restart: "மீண்டும்",
    speed: "வேகம்",
    fullscreen: "முழுத்திரை",
    captions: "வசனம்",
    captionsOff: "நிறுத்து",
    chapters: ["01 கோரிக்கை", "02 கணிப்பு", "03 மாற்றுகள்", "04 கொள்கைகள்", "05 உங்கள் முடிவு", "06 விளைவுகள்"],
    storyTitle: "₹10,000 தவறான புரிதல்",
    requestMeta: "தமிழ் கோரிக்கை / கற்பனை மதிப்பெண்கள்",
    chooseFirstHint: "முதலில் காட்சி 5-இல் ஒரு முடிவைத் தேர்வு செய்யவும்",
    tryAnotherPath: "வேறொரு பாதையை முயற்சிக்கவும்",
    compareEndings: "முடிவுகளை ஒப்பிடு",
    openLab: "ஆய்வகத்தைத் திற",
  },
  showcase: {
    tabs: ["01 முப்பட்டகம்", "02 நிகழ்தகவுகள்", "03 அளவீட்டு சீரமைப்பு", "04 கணிப்புத் தொகுப்பு", "05 முடிவுகள்"],
    resetView: "காட்சியை மீட்டமை",
    rotateLeft: "சுழற்று −",
    rotateRight: "சுழற்று +",
    zoomIn: "பெரிதாக்கு +",
    zoomOut: "சிறிதாக்கு −",
    view2D: "Figma 2D காட்சி",
    view3D: "ஊடாடும் 3D சுழற்சி",
    nextStage: "அடுத்த நிலை",
    startTour: "வழிகாட்டி பயணம்",
    openLab: "ஆய்வகம் திற",
    syntheticCaption: "கற்பனை எடுத்துக்காட்டு. இது நரம்பியல் செயல்பாட்டின் காட்சி அல்ல.",
    dragHint: "சுழற்ற இழுக்கவும் அல்லது அம்பு விசைகளைப் பயன்படுத்தவும்",
    languageLabel: "மொழி",
    stages: [
      { title: "நுண்ணறிவு முப்பட்டகம்", copy: "ஒரு தமிழ் செய்திக்கு பல சாத்தியமான அர்த்தங்கள் இருக்கலாம். Sarvam Prism அவற்றை வரிசைப்படுத்துகிறது." },
      { title: "நிகழ்தகவு நிலப்பரப்பு", copy: "முதன்மை ₹10,000 தமிழ் பரிமாற்ற எடுத்துக்காட்டு (91% / 6% / 2% / 1% — நிலை 03 உடன் ஒத்திசைந்தது)." },
      { title: "அளவீட்டு சீரமைப்பு அறை", copy: "வெப்பநிலை அளவீடு அதே 4-வகுப்பு ₹10,000 பகிர்வை மாற்றுகிறது. வரிசை மாறாது." },
      { title: "கன்ஃபார்மல் கணிப்பு வெளி", copy: "தனி கற்பனை APS மதிப்பெண் வெளி. இலக்கு உள்ளடக்கம் அனுபவ உள்ளடக்கத்திலிருந்து வேறுபட்டது." },
      { title: "முடிவு சந்திப்பு", copy: "₹10,000 எடுத்துக்காட்டு (91%). மூன்று கொள்கைகளும் சுயாதீனமாக மதிப்பிடுகின்றன." },
    ],
  },
  languages: {
    subtitle: "ஒரே கோரிக்கையை நான்கு மொழிகளில் ஒப்பிடுங்கள்.",
    compareAll: "அனைத்தையும் ஒப்பிடு",
    comparePolicies: "கொள்கைகளை ஒப்பிடு",
    voicePreviewIn: "குரல் முன்னோட்டம்:",
    reviewStatus: "மதிப்பாய்வு நிலை",
    voiceTrack: "குரல் ஒலித்தடம்",
    notConnectedOffline: "ஆஃப்லைனில் இணைக்கப்படவில்லை",
    matrixHeading: "இடைமுக மொழிகள் (4) vs உள்ளீட்டு மொழிகள்",
    matrixSub: "முழு இடைமுக மொழிபெயர்ப்பு EN, TA, HI, KN ஆகியவற்றை மட்டுமே உள்ளடக்கும்.",
    cols: {
      language: "மொழி",
      code: "குறியீடு",
      uiLocalized: "இடைமுகம்",
      prism: "Prism / 105B",
      saaras: "Saaras STT",
      bulbul: "Bulbul TTS",
      tier: "நிலை",
    },
    yes: "ஆம்",
    no: "இல்லை",
    inputOnly: "உள்ளீடு மட்டும்",
    primaryUncertified: "முதன்மை (சான்றளிக்கப்படவில்லை)",
    exploratory: "ஆய்வு நிலை",
    illustrativeBadge: "விளக்க உரை · தரவரிசை உரிமைகோரல் இல்லை",
  },
  research: {
    eyebrow: "ConformaIndic / ஆய்வு மற்றும் ஆதாரம்",
    heading: "AI எப்போது செயல்பட வேண்டும்?",
    subtitle: "ஒரே தமிழ் கோரிக்கை, மூன்று சாத்தியமான முடிவுகள். சுயாதீனக் கொள்கைகள் எவ்வாறு செயல்படுகின்றன என்பதை ஒப்பிடுங்கள்.",
    exploreSynthetic: "கற்பனைத் தரவை ஆராய்க",
    guidedDemo: "வழிகாட்டி அறிமுகம்",
    unavailableBadge: "அனுபவ முடிவுகள் இல்லை",
    navSections: ["01 கொள்கைகள்", "02 நெறிமுறை", "03 ஆதாரம்", "04 பட்டியல்", "05 குறிப்புகள்"],
    sec1Title: "01 / மூன்று சுயாதீனக் கொள்கைகள்",
    sec2Title: "02 / உறைந்த நெறிமுறை அளவுருக்கள்",
    sec3Title: "03 / ஆதாரம் மற்றும் வரம்புகள்",
    sec4Title: "04 / Sarvam ஒருங்கிணைப்புப் பட்டியல்",
    sec5Title: "05 / முதன்மை ஆதாரக் குறிப்புகள்",
    referencesSub: "DOI இணைப்புகள் செயலற்ற குறிப்புகள் மட்டுமே — ஆஃப்லைனில் வெளிப்புற கோரிக்கைகள் இல்லை.",
    noCrossrefDoi: "Crossref DOI இல்லை",
    sec1Sub: "Sarvam Prism சாத்தியமான நோக்கங்களையும் மதிப்பெண்களையும் வழங்குகிறது. ஒவ்வொரு கொள்கையும் ஒரே கோரிக்கையைச் சுயாதீனமாக மதிப்பிடுகிறது.",
    theoryLabel: "கோட்பாடு",
    syntheticNote: "கற்பனை எடுத்துக்காட்டு / தமிழ் பரிமாற்றம்",
    compareInLab: "ஆய்வகத்தில் ஒப்பிடு",
  },
  demo: {
    title: "வழிகாட்டி அறிமுகம்",
    durationMeta: "2½ நிமிடம் / கற்பனை சூழல்",
    exit: "வெளியேறு",
    previous: "முந்தையது",
    restart: "மீண்டும்",
    skipToEvidence: "ஆதாரத்திற்குச் செல்",
    exploreIndependently: "தனித்தனியாக ஆராய்க",
    ctas: ["செய்தியைப் படி", "கணிப்பைக் காண்", "கொள்கைகளை ஒப்பிடு", "முடிவைத் தேர்வு செய்", "முறைமைகளைக் காண்", "ஆதாரத்தைச் சரிபார்", "ஆய்வைப் பார்"],
  },
  voice: {
    heading: "Viveka குரல்",
    subtitleOffline: "எழுதப்பட்ட ஆஃப்லைன் முன்னோட்டம் (மைக்ரோஃபோன் பதிவு இல்லை).",
    subtitleLive: "நேரடி ஓட்டம்: மைக் → Saaras STT → Prism → உறுதிப்படுத்தல் → Bulbul TTS.",
    modeOffline: "ஆஃப்லைன் முன்னோட்டம்",
    modeLive: "நேரடி குரல்",
    modeLiveReady: "தயார்",
    modeLiveUnavailable: "ஆஃப்லைனில் இல்லை",
    startPreview: "முன்னோட்டம் தொடங்கு",
    verifyAudioBlocked: "ஒலித் தடையைச் சரிபார்",
    switchToText: "உரைக்கு மாறு",
    cancel: "ரத்து / மீட்டமை",
    disabledBadge: "ஆஃப்லைனில் ஒலிப் பதிவு முடக்கப்பட்டுள்ளது",
    previewHeading: "எழுதப்பட்ட குரல் உரையாடல் முன்னோட்டம்",
    previewBody: "Viveka உங்கள் மைக்ரோஃபோனைத் தானாக இயக்காது; ஆஃப்லைனில் ஒலி பதிவேற்றத்தை நிராகரிக்கிறது.",
    safeguardsEyebrow: "குரல் பாதுகாப்புகள்",
    safeguardsHeading: "நேர்மையான குரல் வரம்புகள்",
    openPlaygroundFallback: "ஆய்வுக்களத்தில் திற (உரை மாற்று)",
    audioPlaybackUnavailable: "ஆஃப்லைனில் ஒலி இயக்கம் இல்லை · வெளிப்புற செயல் இல்லை",
    confirmChoicePreview: "தேர்வை உறுதிப்படுத்தி பதிலைக் காண்",
    useScriptedSample: "எழுதப்பட்ட மாதிரியைப் பயன்படுத்து",
    safeguards: [
      { label: "சேவையகத்தில் மட்டுமே சான்றுகள்", body: "நேரடி சேவை விசைகள் உலாவியில் வெளிப்படுத்தப்படாது." },
      { label: "மௌன மாற்று இல்லை", body: "தோல்வியுற்ற நேரடி அழைப்புகள் கிடைக்கவில்லை என்று அறிவிக்கப்படும்; போலியான உரை/ஒலி மாற்றப்படாது." },
      { label: "மனித சரிபார்ப்பு", body: "நோக்கப் பகுப்பாய்விற்கு முன் எழுத்துப்படிவத்தைச் சரிபார்த்து உறுதிசெய்ய வேண்டும்." },
      { label: "அனுமதிக்கப்பட்ட உரை மட்டுமே", body: "பேசப்படும் பதில்கள் சரிபார்க்கப்பட்ட ஆலோசனை உரைகளை மட்டுமே பயன்படுத்தும்." },
      { label: "பதிவு வரம்பு", body: "REST பயன்முறையில் குரல் பதிவுகள் 30 வினாடிகளுக்குள் வரையறுக்கப்பட்டுள்ளன." },
    ],
  },
  translationReviewNote: "Draft Tamil UI localization — pending native-speaker review.",
};

const HI: UiCopy = {
  nav: {
    home: "होम",
    playground: "प्लेग्राउंड",
    stories: "कहानियाँ",
    lab: "प्रयोगशाला",
    explore: "खोजें",
    tryViveka: "आज़माएँ",
    showcase: "3D शोकेस",
    voice: "आवाज़",
    languages: "भाषाएँ",
    research: "शोध व साक्ष्य",
    guidedDemo: "गाइडेड डेमो",
    skipToContent: "मुख्य सामग्री पर जाएँ",
    interfaceLanguage: "इंटरफ़ेस भाषा",
    themeLight: "लाइट थीम पर जाएँ",
    themeDark: "डार्क थीम पर जाएँ",
    openMenu: "नेविगेशन मेनू खोलें",
    closeMenu: "मेनू बंद करें",
    exploreDesc: {
      showcase: "ऑप्टिकल प्रिज़्म, संभावनाएँ और निर्णय स्थान",
      voice: "सीमित प्रीव्यू और माइक्रोफ़ोन अनुमति स्थितियाँ",
      languages: "तमिल, हिन्दी, कन्नड़ और अंग्रेज़ी तुलना",
      research: "प्रोटोकॉल, संदर्भ, स्रोत और सीमाएँ",
      guidedDemo: "2½ मिनट का 7-चरणीय इंटरैक्टिव डेमो",
    },
  },
  decisions: { Accept: "स्वीकारें", Clarify: "स्पष्ट करें", Escalate: "समीक्षा हेतु भेजें" },
  home: {
    eyebrow: "बहुभाषी AI विश्वसनीयता",
    heroLine1: "ऐसा AI जो जाने",
    heroWhenTo: "कब",
    heroAct: "काम करे",
    heroAsk: "पूछे",
    heroOr: "या",
    heroEscalate: "आगे भेजे",
    heroLead:
      "इंटरैक्टिव कहानियों, निर्णय सिमुलेशन और वैज्ञानिक विज़ुअलाइज़ेशन के ज़रिए समझें कि AI अलग-अलग भाषाओं में अनिश्चितता कैसे सँभालता है।",
    watchDemo: "डेमो देखें",
    guidedTour: "गाइडेड टूर",
    explorePrism: "प्रिज़्म देखें",
    sec1Kicker: "01  /  निर्णय आज़माएँ  ·  सिंथेटिक परिदृश्य",
    sec1Heading1: "आत्मविश्वास का अर्थ",
    sec1Heading2: "विश्वसनीयता नहीं है।",
    tabTransfer: "ट्रांसफर",
    tabTravel: "यात्रा",
    tabSupport: "सहायता",
    scenarios: {
      transfer: {
        request: "“मेरा ₹10,000 ट्रांसफर गायब है।”",
        reason: "मॉडल विलंबित क्रेडिट को 91% देता है। पर क्या पैसे कटे थे? अगला कदम चुनें।",
        choices: [
          "पहले प्राप्तकर्ता का क्रेडिट जाँचें",
          "पूछें कि क्या पैसे खाते से कटे थे",
          "मानव समीक्षा के लिए रोकें",
        ],
      },
      travel: {
        request: "“कल की ट्रेन बदल दें या पैसे वापस करें।”",
        reason: "बदलना (58%) और रद्द करना (34%) दोनों संभावित हैं। सीधे कार्रवाई से सीट जा सकती है।",
        choices: [
          "अगली ट्रेन में बदल दें",
          "पहले बदलना या रिफंड स्पष्ट करें",
          "समीक्षा के लिए रोकें",
        ],
      },
      support: {
        request: "“दो बार शुल्क कटा और रसीद नहीं खुल रही।”",
        reason: "दो अलग विभाग लागू हैं (बिलिंग 67%, ऐप बग 27%)। एक लेबल आधी समस्या छोड़ देता है।",
        choices: [
          "केवल बिलिंग टीम को भेजें",
          "पूछें कि पहले किसे हल करें",
          "दोनों विभागों की समीक्षा करें",
        ],
      },
    },
    sec2Kicker: "02  /  उत्पाद डेमो",
    sec2Title1: "एक प्रश्न।",
    sec2Title2: "तीन विकल्प।",
    sec2Lead: "एक तमिल संदेश से निर्णय तक की यात्रा देखें, या 3 मिनट की सार्वजनिक उत्पाद फ़िल्म (बाहरी लिंक) देखें।",
    startGuidedDemo: "गाइडेड डेमो शुरू करें",
    viewPoster: "पोस्टर देखें",
    filmPending: "03:00  /  16:9 · बाहरी फ़िल्म",
    sec3Kicker: "03  /  इंटरैक्टिव कहानी",
    sec3Meta: "02:30  /  तमिल + अंग्रेज़ी",
    sec3Title: "₹10,000 की गलतफहमी",
    sec3Lead: "ट्रांसफर गायब है। AI 91% आश्वस्त है। क्या आप इसे काम करने देंगे, प्रश्न पूछेंगे, या समीक्षा के लिए भेजेंगे?",
    playStory: "कहानी शुरू करें",
    expHeading: "अनिश्चितता के साथ प्रयोग करें।",
    expLabTitle: "इंटरैक्टिव प्रयोगशाला",
    expLabSub: "सीमा बदलें और देखें कौन से अनुरोध रोके जाते हैं।",
    expLangTitle: "भाषा एक्सप्लोरर",
    expLangSub: "एक ही ट्रांसफर अनुरोध को चार भाषाओं में पढ़ें।",
    pillarsHeading: "किसी अनुमान को विश्वसनीय क्या बनाता है?",
    pillars: [
      { tag: "01 / मॉडल", title: "कच्चा अनुमान", body: "Sarvam Prism संभावित अर्थ सुझाता है। सार्वजनिक डेमो ऑफ़लाइन व सिंथेटिक डेटा का उपयोग करता है।" },
      { tag: "02 / कैलिब्रेशन", title: "विश्वसनीयता विश्लेषण", body: "रैंकिंग बदले बिना जाँचता है कि स्कोर पिछले परिणामों से कैसे मिलते हैं।" },
      { tag: "03 / नीतियाँ", title: "नीति तुलना", body: "स्थिर सीमा, चयनात्मक अनुमान और कन्फ़ॉर्मल सेट की स्वतंत्र तुलना।" },
      { tag: "04 / प्रतिक्रिया", title: "निर्णय", body: "आगे बढ़ें, प्रश्न पूछें, या समीक्षा के लिए रोकें।" },
    ],
    viewResearch: "शोध देखें",
    footerTagline: "विवेकपूर्ण बुद्धिमत्ता।",
    footerSub: "Viveka AI (पूर्व में ConformaIndic) · कोई बाहरी कार्रवाई नहीं",
    footerResearch: "शोध व सीमाएँ",
  },
  playground: {
    heading: "आप क्या जाँचना चाहेंगे?",
    subtitle: "देखें Viveka कब स्वीकार करता है, कब प्रश्न पूछता है, और कब स्वचालन रोकता है।",
    engineOffline: "ऑफ़लाइन प्रीव्यू",
    engineLive: "लाइव Sarvam API",
    engineLiveUnavailable: "ऑफ़लाइन उपलब्ध नहीं",
    engineLiveReady: "तैयार",
    modeSynthetic: "T · सिंथेटिक उदाहरण",
    modeFixture: "बैकएंड फ़िक्सचर",
    modeVoice: "वॉइस प्रीव्यू",
    docUnavailable: "दस्तावेज़ उपलब्ध नहीं",
    inputLanguageLabel: "विश्लेषण भाषा",
    primaryGroupLabel: "प्रमुख भाषाएँ",
    exploratoryGroupLabel: "अन्वेषणात्मक इनपुट भाषाएँ (लाइव API)",
    analyze: "विश्लेषण करें",
    analyzeLive: "लाइव विश्लेषण",
    analyzing: "विश्लेषण जारी…",
    reset: "रीसेट",
    tryAnother: "अन्य परिदृश्य आज़माएँ",
    offlineBanner: "ऑफ़लाइन प्रीव्यू · कोई लाइव API कॉल नहीं",
    helperSynthetic: "सिंथेटिक उदाहरण · कोई लाइव खाता एक्सेस नहीं",
    helperFixture: "सत्यापित ऑफ़लाइन फ़िक्सचर · लाइव Sarvam Prism नहीं",
    helperCustom: "कस्टम टेक्स्ट · ऑफ़लाइन में असंबद्ध इनपुट पर उपलब्ध नहीं",
    fixturesHeading: "ऑफ़लाइन बैकएंड फ़िक्सचर:",
    policyHeading: "स्वतंत्र नीति तुलना",
    policyIndependentNote: "अलग-अलग मूल्यांकित — क्रमिक नहीं",
    techDetail: "तकनीकी विवरण",
    hideDetail: "विवरण छिपाएँ",
    unavailableTitle: "असंबद्ध इनपुट के लिए कोई स्कोर नहीं बनाया गया",
    backendError: "बैकएंड उपलब्ध नहीं",
    retry: "पुनः प्रयास करें",
    placeholder: "नीचे दिया गया परिदृश्य चुनें या कोई अनुरोध लिखें...",
    resetToSynthetic: "सही सिंथेटिक उदाहरण लोड करें",
    loadSyntheticExample: "सिंथेटिक ₹10,000 उदाहरण लोड करें",
    loadOfflineFixture: "ऑफ़लाइन बैकएंड फ़िक्सचर लोड करें",
    clarificationHeading: "एक स्पष्टीकरण प्रश्न (पुष्टि आवश्यक)",
    confirmChoice: "विकल्प की पुष्टि करें व रसीद बनाएँ",
    changeSelection: "विकल्प बदलें",
    confirming: "पुष्टि हो रही है…",
    topCandidate: "शीर्ष अनुमान",
    receiptHeading: "ऑफ़लाइन रसीद",
    verifyReceipt: "रसीद सत्यापित करें",
    verifying: "सत्यापन जारी…",
    downloadJson: "JSON डाउनलोड",
    historyHeading: "सत्र रसीद इतिहास",
    historySub: "केवल ब्राउज़र sessionStorage में संग्रहीत।",
    clearHistory: "इतिहास साफ़ करें",
    verify: "सत्यापित करें",
    switchToOffline: "ऑफ़लाइन प्रीव्यू पर जाएँ",
    syncInputToUi: "इंटरफ़ेस भाषा का उदाहरण लोड करें",
    liveConsentText: "मैं इस टेक्स्ट को अधिकृत लाइव Sarvam API पर भेजने की सहमति देता/देती हूँ।",
    liveAdvisoryText: "Sarvam 105B व्याख्या जोड़ें (निर्णय नहीं बदलता)",
  },
  lab: {
    heading: "इंटरैक्टिव प्रयोगशाला",
    subtitle: "देखें सीमा, कैलिब्रेशन, कन्फ़ॉर्मल सेट और स्वतंत्र नीतियाँ कैसे काम करती हैं।",
    syntheticLabel: "सिंथेटिक प्रदर्शन / मापे गए परिणाम नहीं",
    tabs: {
      threshold: "सीमा",
      temperature: "तापमान",
      conformal: "कन्फ़ॉर्मल सेट",
      mondrian: "मॉन्ड्रियन APS",
      riskCoverage: "जोखिम–कवरेज",
      policies: "नीति तुलना",
    },
    reset: "रीसेट",
    readMethodology: "कार्यप्रणाली पढ़ें",
    languageLabel: "भाषा",
    cutoffLabel: "विश्वास सीमा",
    temperatureLabel: "तापमान T (> 0)",
    targetCoverageLabel: "लक्षित कवरेज (1 − α)",
    scenarioLabel: "परिदृश्य",
    showMath: "गणितीय सूत्र दिखाएँ",
    hideMath: "सूत्र छिपाएँ",
    showDataTable: "सुलभ डेटा तालिका देखें",
    acceptedLabel: "स्वीकृत",
    withheldLabel: "रोके गए",
    automatedLabel: "स्वचालित",
    selectiveRiskLabel: "चयनात्मक जोखिम",
    undefinedZeroAccepted: "अपरिभाषित (0 स्वीकृत)",
    achievedCoverageLabel: "प्राप्त प्रायोगिक कवरेज",
    unavailableLabel: "उपलब्ध नहीं",
    inSetLabel: "सेट में",
    excludedLabel: "बाहर",
    pendingEvaluation: "मूल्यांकन लंबित",
    globalPoolingLabel: "वैश्विक पूलिंग",
    noProhibited: "नहीं (वर्जित)",
    coverageAxisLabel: "कवरेज (% स्वीकृत)",
    riskAxisLabel: "चयनात्मक जोखिम (%)",
    confidenceAxisLabel: "विश्वास स्कोर (%)",
    countAxisLabel: "संख्या",
  },
  stories: {
    libraryHeading: "इंटरैक्टिव कहानियाँ",
    librarySub: "एक काल्पनिक स्थिति में उतरें। तय करें AI कैसे जवाब दे और परिणामों की तुलना करें।",
    playStory: "कहानी शुरू करें",
    moreHeading: "विकास में अन्य कहानियाँ",
    moreSub: "ये केवल योजनाबद्ध प्रीव्यू हैं — अभी केवल मुख्य कहानी चलाने योग्य है।",
    plannedBadge: "प्रीव्यू · योजनाबद्ध",
    syntheticStory: "काल्पनिक कहानी",
    narrationUnavailable: "ऑडियो वर्णन उपलब्ध नहीं",
    backToLibrary: "लाइब्रेरी",
    prev: "पिछला",
    play: "चलाएँ",
    pause: "रोकें",
    next: "अगला",
    restart: "फिर से शुरू",
    speed: "गति",
    fullscreen: "फ़ुलस्क्रीन",
    captions: "कैप्शन",
    captionsOff: "बंद",
    chapters: ["01 अनुरोध", "02 अनुमान", "03 विकल्प", "04 नीतियाँ", "05 आपका निर्णय", "06 परिणाम"],
    storyTitle: "₹10,000 की गलतफहमी",
    requestMeta: "तमिल अनुरोध / सिंथेटिक स्कोर",
    chooseFirstHint: "पहले दृश्य 5 में निर्णय चुनें",
    tryAnotherPath: "अन्य मार्ग आज़माएँ",
    compareEndings: "परिणामों की तुलना करें",
    openLab: "प्रयोगशाला खोलें",
  },
  showcase: {
    tabs: ["01 प्रिज़्म", "02 संभावनाएँ", "03 कैलिब्रेशन", "04 कन्फ़ॉर्मल सेट", "05 निर्णय"],
    resetView: "दृश्य रीसेट करें",
    rotateLeft: "घुमाएँ −",
    rotateRight: "घुमाएँ +",
    zoomIn: "ज़ूम +",
    zoomOut: "ज़ूम −",
    view2D: "Figma 2D दृश्य",
    view3D: "इंटरैक्टिव 3D ऑर्बिट",
    nextStage: "अगला चरण",
    startTour: "गाइडेड टूर शुरू करें",
    openLab: "प्रयोगशाला खोलें",
    syntheticCaption: "सिंथेटिक उदाहरण। यह न्यूरल गतिविधि का दृश्य नहीं है।",
    dragHint: "घुमाने के लिए ड्रैग करें या बायाँ/दायाँ तीर दबाएँ",
    languageLabel: "भाषा",
    stages: [
      { title: "इंटेलिजेंस प्रिज़्म", copy: "एक तमिल संदेश के कई संभावित अर्थ हो सकते हैं। Sarvam Prism उन्हें रैंक करता है।" },
      { title: "संभावना परिदृश्य", copy: "मुख्य ₹10,000 तमिल ट्रांसफर (91% / 6% / 2% / 1% — चरण 03 के समान)।" },
      { title: "कैलिब्रेशन कक्ष", copy: "तापमान स्केलिंग उसी 4-वर्ग वितरण को पुनर्वितरित करती है। रैंकिंग नहीं बदलती।" },
      { title: "कन्फ़ॉर्मल अनुमान स्थान", copy: "अलग सिंथेटिक APS स्कोर उदाहरण। लक्षित कवरेज प्रायोगिक कवरेज से भिन्न है।" },
      { title: "निर्णय जंक्शन", copy: "मुख्य ₹10,000 उदाहरण (91%)। तीनों नीतियाँ स्वतंत्र रूप से निर्णय लेती हैं।" },
    ],
  },
  languages: {
    subtitle: "एक ही ट्रांसफर अनुरोध को चार भाषाओं में पढ़ें।",
    compareAll: "सभी की तुलना करें",
    comparePolicies: "नीतियों की तुलना करें",
    voicePreviewIn: "वॉइस प्रीव्यू:",
    reviewStatus: "समीक्षा स्थिति",
    voiceTrack: "ऑडियो ट्रैक",
    notConnectedOffline: "ऑफ़लाइन जुड़ा नहीं",
    matrixHeading: "इंटरफ़ेस भाषाएँ (4) बनाम इनपुट भाषाएँ",
    matrixSub: "पूर्ण UI अनुवाद EN, TA, HI और KN के लिए है।",
    cols: {
      language: "भाषा",
      code: "कोड",
      uiLocalized: "UI अनुवादित",
      prism: "Prism / 105B",
      saaras: "Saaras STT",
      bulbul: "Bulbul TTS",
      tier: "स्तर",
    },
    yes: "हाँ",
    no: "नहीं",
    inputOnly: "केवल इनपुट",
    primaryUncertified: "प्रमुख (अप्रमाणित)",
    exploratory: "अन्वेषणात्मक",
    illustrativeBadge: "उदाहरण पाठ · कोई रैंकिंग दावा नहीं",
  },
  research: {
    eyebrow: "ConformaIndic / शोध व साक्ष्य",
    heading: "AI को कब काम करना चाहिए?",
    subtitle: "एक तमिल अनुरोध, तीन संभावित निर्णय। स्वतंत्र नीतियों की तुलना करें और सीमाएँ समझें।",
    exploreSynthetic: "सिंथेटिक डेटा देखें",
    guidedDemo: "गाइडेड डेमो",
    unavailableBadge: "प्रायोगिक परिणाम उपलब्ध नहीं",
    navSections: ["01 नीतियाँ", "02 प्रोटोकॉल", "03 साक्ष्य", "04 सूची", "05 संदर्भ"],
    sec1Title: "01 / तीन स्वतंत्र नीतियाँ",
    sec2Title: "02 / स्थिर प्रोटोकॉल पैरामीटर",
    sec3Title: "03 / साक्ष्य व सीमाएँ",
    sec4Title: "04 / Sarvam एकीकरण सूची",
    sec5Title: "05 / प्राथमिक स्रोत संदर्भ",
    referencesSub: "DOI लिंक केवल निष्क्रिय संदर्भ हैं — ऑफ़लाइन रनटाइम में कोई बाहरी अनुरोध नहीं।",
    noCrossrefDoi: "Crossref DOI नहीं है",
    sec1Sub: "Sarvam Prism संभावित आशय और स्कोर देता है। प्रत्येक नीति एक ही अनुरोध का स्वतंत्र रूप से मूल्यांकन करती है।",
    theoryLabel: "सिद्धांत",
    syntheticNote: "सिंथेटिक उदाहरण / तमिल ट्रांसफर",
    compareInLab: "प्रयोगशाला में तुलना करें",
  },
  demo: {
    title: "गाइडेड डेमो",
    durationMeta: "2½ मिनट / सिंथेटिक परिदृश्य",
    exit: "टूर बंद करें",
    previous: "पिछला",
    restart: "पुनः शुरू",
    skipToEvidence: "साक्ष्य पर जाएँ",
    exploreIndependently: "स्वतंत्र रूप से देखें",
    ctas: ["संदेश पढ़ें", "अनुमान देखें", "नीतियाँ तुलना करें", "निर्णय चुनें", "विधियाँ देखें", "साक्ष्य जाँचें", "शोध देखें"],
  },
  voice: {
    heading: "Viveka वॉइस",
    subtitleOffline: "स्क्रिप्टेड ऑफ़लाइन प्रीव्यू (कोई माइक्रोफ़ोन डेटा नहीं भेजा जाता)।",
    subtitleLive: "लाइव पाइपलाइन: माइक → Saaras STT → Prism → पुष्टि → Bulbul TTS।",
    modeOffline: "ऑफ़लाइन प्रीव्यू",
    modeLive: "लाइव वॉइस",
    modeLiveReady: "तैयार",
    modeLiveUnavailable: "ऑफ़लाइन उपलब्ध नहीं",
    startPreview: "प्रीव्यू शुरू करें",
    verifyAudioBlocked: "ऑडियो रोक जाँचें",
    switchToText: "टेक्स्ट पर जाएँ",
    cancel: "रद्द / रीसेट",
    disabledBadge: "ऑफ़लाइन मोड में माइक्रोफ़ोन अपलोड बंद है",
    previewHeading: "स्क्रिप्टेड वॉइस संवाद प्रीव्यू करें",
    previewBody: "Viveka कभी अपने आप माइक्रोफ़ोन चालू नहीं करता और ऑफ़लाइन मोड में ऑडियो अपलोड अस्वीकार करता है।",
    safeguardsEyebrow: "वॉइस सुरक्षाएँ",
    safeguardsHeading: "ईमानदार वॉइस सीमाएँ",
    openPlaygroundFallback: "प्लेग्राउंड में खोलें (टेक्स्ट विकल्प)",
    audioPlaybackUnavailable: "ऑफ़लाइन ऑडियो प्लेबैक उपलब्ध नहीं",
    confirmChoicePreview: "विकल्प की पुष्टि करें व उत्तर देखें",
    useScriptedSample: "स्क्रिप्टेड नमूना उपयोग करें",
    safeguards: [
      { label: "केवल सर्वर-साइड क्रेडेंशियल", body: "लाइव सेवा कुंजियाँ कभी ब्राउज़र को नहीं भेजी जातीं।" },
      { label: "कोई मौन फ़ॉलबैक नहीं", body: "विफल लाइव कॉल अनुपलब्ध बताती हैं; नकली टेक्स्ट या ऑडियो नहीं दिखातीं।" },
      { label: "मानव-इन-द-लूप", body: "आशय विश्लेषण से पहले ट्रांसक्रिप्ट की समीक्षा और पुष्टि आवश्यक है।" },
      { label: "केवल स्वीकृत वाणी", body: "बोले गए उत्तर केवल सत्यापित सलाहकार स्क्रिप्ट का उपयोग करते हैं।" },
      { label: "रिकॉर्डिंग सीमा", body: "REST मोड में वॉइस क्लिप अधिकतम 30 सेकंड की होती हैं।" },
    ],
  },
  translationReviewNote: "Draft Hindi UI localization — pending native-speaker review.",
};

const KN: UiCopy = {
  nav: {
    home: "ಮುಖಪುಟ",
    playground: "ಪ್ಲೇಗ್ರೌಂಡ್",
    stories: "ಕಥೆಗಳು",
    lab: "ಪ್ರಯೋಗಾಲಯ",
    explore: "ಅನ್ವೇಷಿಸಿ",
    tryViveka: "ಪ್ರಯತ್ನಿಸಿ",
    showcase: "3D ಪ್ರದರ್ಶನ",
    voice: "ಧ್ವನಿ",
    languages: "ಭಾಷೆಗಳು",
    research: "ಸಂಶೋಧನೆ",
    guidedDemo: "ಮಾರ್ಗದರ್ಶಿ ಡೆಮೊ",
    skipToContent: "ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ತೆರಳಿ",
    interfaceLanguage: "ಇಂಟರ್‌ಫೇಸ್ ಭಾಷೆ",
    themeLight: "ಬೆಳಕಿನ ಥೀಮ್‌ಗೆ ಬದಲಿಸಿ",
    themeDark: "ಕತ್ತಲ ಥೀಮ್‌ಗೆ ಬದಲಿಸಿ",
    openMenu: "ನ್ಯಾವಿಗೇಶನ್ ಮೆನು ತೆರೆಯಿರಿ",
    closeMenu: "ಮೆನು ಮುಚ್ಚಿ",
    exploreDesc: {
      showcase: "ಆಪ್ಟಿಕಲ್ ಪ್ರಿಸ್ಮ್, ಸಂಭವನೀಯತೆ ಮತ್ತು ನಿರ್ಧಾರ ಸ್ಥಳ",
      voice: "ಸೀಮಿತ ಪೂರ್ವವೀಕ್ಷಣೆ ಮತ್ತು ಮೈಕ್ರೋಫೋನ್ ಅನುಮತಿ ಸ್ಥಿತಿಗಳು",
      languages: "ತಮಿಳು, ಹಿಂದಿ, ಕನ್ನಡ ಮತ್ತು ಇಂಗ್ಲಿಷ್ ಹೋಲಿಕೆ",
      research: "ನಿಯಮಾವಳಿ, ಉಲ್ಲೇಖಗಳು, ಮೂಲ ಮತ್ತು ಮಿತಿಗಳು",
      guidedDemo: "2½ ನಿಮಿಷದ 7-ಹಂತದ ಸಂವಾದಾತ್ಮಕ ಡೆಮೊ",
    },
  },
  decisions: { Accept: "ಒಪ್ಪಿಕೊಳ್ಳಿ", Clarify: "ಸ್ಪಷ್ಟಪಡಿಸಿ", Escalate: "ಪರಿಶೀಲನೆಗೆ ಕಳುಹಿಸಿ" },
  home: {
    eyebrow: "ಬಹುಭಾಷಾ AI ವಿಶ್ವಾಸಾರ್ಹತೆ",
    heroLine1: "ಯಾವಾಗ",
    heroWhenTo: "",
    heroAct: "ಕಾರ್ಯನಿರ್ವಹಿಸಬೇಕು",
    heroAsk: "ಕೇಳಬೇಕು",
    heroOr: "ಅಥವಾ",
    heroEscalate: "ಪರಿಶೀಲಿಸಬೇಕು",
    heroLead:
      "ಸಂವಾದಾತ್ಮಕ ಕಥೆಗಳು, ನಿರ್ಧಾರ ಸಿಮ್ಯುಲೇಶನ್ ಮತ್ತು ವೈಜ್ಞಾನಿಕ ಚಿತ್ರಣಗಳ ಮೂಲಕ AI ಅನಿಶ್ಚಿತತೆಯನ್ನು ಹೇಗೆ ನಿಭಾಯಿಸುತ್ತದೆ ಎಂಬುದನ್ನು ಅನ್ವೇಷಿಸಿ.",
    watchDemo: "ಡೆಮೊ ನೋಡಿ",
    guidedTour: "ಮಾರ್ಗದರ್ಶಿ ಪ್ರವಾಸ",
    explorePrism: "ಪ್ರಿಸ್ಮ್ ಅನ್ವೇಷಿಸಿ",
    sec1Kicker: "01  /  ನಿರ್ಧಾರ ಪ್ರಯತ್ನಿಸಿ  ·  ಕೃತಕ ಉದಾಹರಣೆ",
    sec1Heading1: "ಆತ್ಮವಿಶ್ವಾಸ ಎಂದರೆ",
    sec1Heading2: "ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಲ್ಲ.",
    tabTransfer: "ವರ್ಗಾವಣೆ",
    tabTravel: "ಪ್ರಯಾಣ",
    tabSupport: "ಸಹಾಯ",
    scenarios: {
      transfer: {
        request: "“ನನ್ನ ₹10,000 ವರ್ಗಾವಣೆ ಬಂದಿಲ್ಲ.”",
        reason: "ಮಾದರಿ ವಿಳಂಬಿತ ಜಮೆಗೆ 91% ನೀಡುತ್ತದೆ. ಆದರೆ ಹಣ ಕಡಿತವಾಗಿದೆಯೇ? ಮುಂದಿನ ಹಂತ ಆರಿಸಿ.",
        choices: [
          "ಮೊದಲು ಸ್ವೀಕರಿಸುವವರ ಜಮೆಯನ್ನು ಪರಿಶೀಲಿಸಿ",
          "ಹಣ ಕಡಿತವಾಗಿದೆಯೇ ಎಂದು ಕೇಳಿ",
          "ಮಾನವ ಪರಿಶೀಲನೆಗೆ ಕಾಯ್ದಿರಿಸಿ",
        ],
      },
      travel: {
        request: "“ನಾಳಿನ ರೈಲು ಬದಲಾಯಿಸಿ ಅಥವಾ ಹಣ ಮರುಪಾವತಿಸಿ.”",
        reason: "ಬದಲಾವಣೆ (58%) ಮತ್ತು ರದ್ದು (34%) ಸ್ಪರ್ಧಿಸುತ್ತಿವೆ. ತಕ್ಷಣ ಕ್ರಮಿಸಿದರೆ ಸೀಟು ಕಳೆದುಕೊಳ್ಳುವ ಅಪಾಯವಿದೆ.",
        choices: [
          "ಮುಂದಿನ ರೈಲಿಗೆ ಬದಲಾಯಿಸಿ",
          "ಮೊದಲು ಬದಲಾವಣೆ ಅಥವಾ ಮರುಪಾವತಿ ಖಚಿತಪಡಿಸಿ",
          "ಪರಿಶೀಲನೆಗಾಗಿ ತಡೆಹಿಡಿಯಿರಿ",
        ],
      },
      support: {
        request: "“ಎರಡು ಬಾರಿ ಶುಲ್ಕ ಕಡಿತವಾಗಿದೆ, ರಸೀದಿ ತೆರೆಯುತ್ತಿಲ್ಲ.”",
        reason: "ಎರಡು ವಿಭಾಗಗಳು ಅನ್ವಯಿಸುತ್ತವೆ (ಬಿಲ್ಲಿಂಗ್ 67%, ಆಪ್ ದೋಷ 27%).",
        choices: [
          "ಬಿಲ್ಲಿಂಗ್ ತಂಡಕ್ಕೆ ಮಾತ್ರ ಕಳುಹಿಸಿ",
          "ಯಾವ ಸಮಸ್ಯೆಗೆ ಆದ್ಯತೆ ಎಂದು ಕೇಳಿ",
          "ಎರಡನ್ನೂ ಪರಿಶೀಲನೆಗೆ ಕಳುಹಿಸಿ",
        ],
      },
    },
    sec2Kicker: "02  /  ಉತ್ಪನ್ನ ಡೆಮೊ",
    sec2Title1: "ಒಂದು ಪ್ರಶ್ನೆ.",
    sec2Title2: "ಮೂರು ಆಯ್ಕೆಗಳು.",
    sec2Lead: "ತಮಿಳು ಸಂದೇಶದಿಂದ ನಿರ್ಧಾರದವರೆಗಿನ ಹಾದಿಯನ್ನು ನೋಡಿ, ಅಥವಾ 3 ನಿಮಿಷದ ಸಾರ್ವಜನಿಕ ಉತ್ಪನ್ನ ವೀಡಿಯೊ (ಬಾಹ್ಯ ಲಿಂಕ್) ನೋಡಿ.",
    startGuidedDemo: "ಮಾರ್ಗದರ್ಶಿ ಡೆಮೊ",
    viewPoster: "ಪೋಸ್ಟರ್ ನೋಡಿ",
    filmPending: "03:00  /  16:9 · ಬಾಹ್ಯ ವೀಡಿಯೊ",
    sec3Kicker: "03  /  ಆಡುವ ಕಥೆ",
    sec3Meta: "02:30  /  ತಮಿಳು + ಇಂಗ್ಲಿಷ್",
    sec3Title: "₹10,000 ತಪ್ಪು ತಿಳುವಳಿಕೆ",
    sec3Lead: "ವರ್ಗಾವಣೆ ಬಂದಿಲ್ಲ. AI 91% ಖಚಿತವಾಗಿದೆ. ನೀವು ಅದನ್ನು ಕಾರ್ಯನಿರ್ವಹಿಸಲು ಬಿಡುತ್ತೀರಾ, ಪ್ರಶ್ನೆ ಕೇಳುತ್ತೀರಾ ಅಥವಾ ಪರಿಶೀಲನೆಗೆ ಕಳುಹಿಸುತ್ತೀರಾ?",
    playStory: "ಕಥೆ ಪ್ರಾರಂಭಿಸಿ",
    expHeading: "ಅನಿಶ್ಚಿತತೆಯೊಂದಿಗೆ ಪ್ರಯೋಗ ಮಾಡಿ.",
    expLabTitle: "ಪ್ರಯೋಗಾಲಯ",
    expLabSub: "ಮಿತಿಯನ್ನು ಬದಲಾಯಿಸಿ ಯಾವ ವಿನಂತಿಗಳನ್ನು ತಡೆಹಿಡಿಯಲಾಗುತ್ತದೆ ನೋಡಿ.",
    expLangTitle: "ಭಾಷಾ ಅನ್ವೇಷಕ",
    expLangSub: "ಒಂದೇ ವಿನಂತಿಯನ್ನು ನಾಲ್ಕು ಭಾಷೆಗಳಲ್ಲಿ ಹೋಲಿಸಿ.",
    pillarsHeading: "ಭವಿಷ್ಯವಾಣಿಯನ್ನು ವಿಶ್ವಾಸಾರ್ಹಗೊಳಿಸುವುದು ಏನು?",
    pillars: [
      { tag: "01 / ಮಾದರಿ", title: "ಕಚ್ಚಾ ಭವಿಷ್ಯವಾಣಿ", body: "Sarvam Prism ಸಂಭವನೀಯ ಅರ್ಥಗಳನ್ನು ಸೂಚಿಸುತ್ತದೆ. ಸಾರ್ವಜನಿಕ ಡೆಮೊ ಆಫ್‌ಲೈನ್ ಮತ್ತು ಕೃತಕ ಡೇಟಾ ಬಳಸುತ್ತದೆ." },
      { tag: "02 / ಕ್ಯಾಲಿಬ್ರೇಶನ್", title: "ವಿಶ್ವಾಸಾರ್ಹತೆ ವಿಶ್ಲೇಷಣೆ", body: "ಶ್ರೇಣಿಯನ್ನು ಬದಲಾಯಿಸದೆ ಸ್ಕೋರ್‌ಗಳು ಹಿಂದಿನ ಫಲಿತಾಂಶಗಳಿಗೆ ಹೇಗೆ ಹೊಂದುತ್ತವೆ ಎಂದು ಪರಿಶೀಲಿಸುತ್ತದೆ." },
      { tag: "03 / ನೀತಿಗಳು", title: "ನೀತಿ ಹೋಲಿಕೆ", body: "ಸ್ಥಿರ ಮಿತಿ, ಆಯ್ಕೆ ಭವಿಷ್ಯವಾಣಿ ಮತ್ತು ಕನ್ಫಾರ್ಮಲ್ ಸೆಟ್‌ಗಳನ್ನು ಸ್ವತಂತ್ರವಾಗಿ ಹೋಲಿಸಿ." },
      { tag: "04 / ಪ್ರತಿಕ್ರಿಯೆ", title: "ನಿರ್ಧಾರ", body: "ಮುಂದುವರಿಯಿರಿ, ಪ್ರಶ್ನೆ ಕೇಳಿ, ಅಥವಾ ಪರಿಶೀಲನೆಗೆ ಕಳುಹಿಸಿ." },
    ],
    viewResearch: "ಸಂಶೋಧನೆ ನೋಡಿ",
    footerTagline: "ವಿವೇಚನೆಯೊಂದಿಗೆ ಬುದ್ಧಿವಂತಿಕೆ.",
    footerSub: "Viveka AI (ಹಿಂದೆ ConformaIndic) · ಬಾಹ್ಯ ಕ್ರಿಯೆ ಇಲ್ಲ",
    footerResearch: "ಸಂಶೋಧನೆ & ಮಿತಿಗಳು",
  },
  playground: {
    heading: "ನೀವು ಏನನ್ನು ಪರಿಶೀಲಿಸಲು ಬಯಸುತ್ತೀರಿ?",
    subtitle: "Viveka ಯಾವಾಗ ಒಪ್ಪುತ್ತದೆ, ಯಾವಾಗ ಪ್ರಶ್ನೆ ಕೇಳುತ್ತದೆ ಮತ್ತು ಯಾವಾಗ ಸ್ವಯಂಚಾಲನೆಯನ್ನು ತಡೆಯುತ್ತದೆ ಎಂಬುದನ್ನು ನೋಡಿ.",
    engineOffline: "ಆಫ್‌ಲೈನ್ ಪೂರ್ವವೀಕ್ಷಣೆ",
    engineLive: "ಲೈವ್ Sarvam API",
    engineLiveUnavailable: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ",
    engineLiveReady: "ಸಿದ್ಧವಾಗಿದೆ",
    modeSynthetic: "T · ಕೃತಕ ಉದಾಹರಣೆ",
    modeFixture: "ಬ್ಯಾಕೆಂಡ್ ಡೇಟಾ",
    modeVoice: "ಧ್ವನಿ ಪೂರ್ವವೀಕ್ಷಣೆ",
    docUnavailable: "ದಾಖಲೆ ಲಭ್ಯವಿಲ್ಲ",
    inputLanguageLabel: "ವಿಶ್ಲೇಷಣಾ ಭಾಷೆ",
    primaryGroupLabel: "ಪ್ರಮುಖ ಭಾಷೆಗಳು",
    exploratoryGroupLabel: "ಪರೀಕ್ಷಾರ್ಥ ಇನ್‌ಪುಟ್ ಭಾಷೆಗಳು (ಲೈವ್ API)",
    analyze: "ವಿಶ್ಲೇಷಿಸಿ",
    analyzeLive: "ಲೈವ್ ವಿಶ್ಲೇಷಣೆ",
    analyzing: "ವಿಶ್ಲೇಷಣೆ ನಡೆಯುತ್ತಿದೆ…",
    reset: "ಮರುಹೊಂದಿಸಿ",
    tryAnother: "ಮತ್ತೊಂದು ಉದಾಹರಣೆ",
    offlineBanner: "ಆಫ್‌ಲೈನ್ ಪೂರ್ವವೀಕ್ಷಣೆ · ಲೈವ್ API ಕರೆಗಳಿಲ್ಲ",
    helperSynthetic: "ಕೃತಕ ಉದಾಹರಣೆ · ಲೈವ್ ಖಾತೆ ಪ್ರವೇಶವಿಲ್ಲ",
    helperFixture: "ಪರಿಶೀಲಿತ ಆಫ್‌ಲೈನ್ ಡೇಟಾ · ಲೈವ್ Sarvam Prism ಅಲ್ಲ",
    helperCustom: "ಕಸ್ಟಮ್ ಪಠ್ಯ · ಹೊಂದಿಕೆಯಾಗದಿದ್ದರೆ ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ",
    fixturesHeading: "ಆಫ್‌ಲೈನ್ ಬ್ಯಾಕೆಂಡ್ ಉದಾಹರಣೆಗಳು:",
    policyHeading: "ಸ್ವತಂತ್ರ ನೀತಿ ಹೋಲಿಕೆ",
    policyIndependentNote: "ಪ್ರತ್ಯೇಕವಾಗಿ ಮೌಲ್ಯಮಾಪನ — ಕ್ರಮಬದ್ಧವಲ್ಲ",
    techDetail: "ತಾಂತ್ರಿಕ ವಿವರ",
    hideDetail: "ವಿವರ ಮರೆಮಾಡಿ",
    unavailableTitle: "ಹೊಂದಾಣಿಕೆಯಾಗದ ಇನ್‌ಪುಟ್‌ಗೆ ಸ್ಕೋರ್ ರಚಿಸಲಾಗಿಲ್ಲ",
    backendError: "ಬ್ಯಾಕೆಂಡ್ ಲಭ್ಯವಿಲ್ಲ",
    retry: "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
    placeholder: "ಕೆಳಗಿನ ಉದಾಹರಣೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ವಿನಂತಿಯನ್ನು ಟೈಪ್ ಮಾಡಿ...",
    resetToSynthetic: "ಸರಿಹೊಂದುವ ಉದಾಹರಣೆಗೆ ಮರುಹೊಂದಿಸಿ",
    loadSyntheticExample: "ಕೃತಕ ₹10,000 ಉದಾಹರಣೆ ಲೋಡ್ ಮಾಡಿ",
    loadOfflineFixture: "ಆಫ್‌ಲೈನ್ ಡೇಟಾ ಲೋಡ್ ಮಾಡಿ",
    clarificationHeading: "ಒಂದು ಸ್ಪಷ್ಟೀಕರಣ ಪ್ರಶ್ನೆ (ಖಚಿತೀಕರಣ ಅಗತ್ಯ)",
    confirmChoice: "ಆಯ್ಕೆಯನ್ನು ಖಚಿತಪಡಿಸಿ ಮತ್ತು ರಸೀದಿ ಪಡೆಯಿರಿ",
    changeSelection: "ಆಯ್ಕೆ ಬದಲಿಸಿ",
    confirming: "ಖಚಿತೀಕರಿಸಲಾಗುತ್ತಿದೆ…",
    topCandidate: "ಅಗ್ರ ಭವಿಷ್ಯವಾಣಿ",
    receiptHeading: "ಆಫ್‌ಲೈನ್ ರಸೀದಿ",
    verifyReceipt: "ರಸೀದಿ ಪರಿಶೀಲಿಸಿ",
    verifying: "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…",
    downloadJson: "JSON ಡೌನ್‌ಲೋಡ್",
    historyHeading: "ಅಧಿವೇಶನ ರಸೀದಿ ಇತಿಹಾಸ",
    historySub: "ಬ್ರೌಸರ್ sessionStorage ನಲ್ಲಿ ಮಾತ್ರ ಸಂಗ್ರಹಿಸಲಾಗಿದೆ.",
    clearHistory: "ಇತಿಹಾಸ ಅಳಿಸಿ",
    verify: "ಪರಿಶೀಲಿಸಿ",
    switchToOffline: "ಆಫ್‌ಲೈನ್ ಪೂರ್ವವೀಕ್ಷಣೆಗೆ ಬದಲಿಸಿ",
    syncInputToUi: "ಇಂಟರ್‌ಫೇಸ್ ಭಾಷೆಯ ಉದಾಹರಣೆ ಲೋಡ್ ಮಾಡಿ",
    liveConsentText: "ಈ ಪಠ್ಯವನ್ನು ಅಧಿಕೃತ ಲೈವ್ Sarvam API ಗೆ ಕಳುಹಿಸಲು ನಾನು ಒಪ್ಪುತ್ತೇನೆ.",
    liveAdvisoryText: "Sarvam 105B ವಿವರಣೆ ಸೇರಿಸಿ (ನಿರ್ಧಾರವನ್ನು ಬದಲಾಯಿಸುವುದಿಲ್ಲ)",
  },
  lab: {
    heading: "ಸಂವಾದಾತ್ಮಕ ಪ್ರಯೋಗಾಲಯ",
    subtitle: "ಮಿತಿಗಳು, ಕ್ಯಾಲಿಬ್ರೇಶನ್, ಕನ್ಫಾರ್ಮಲ್ ಸೆಟ್‌ಗಳು ಮತ್ತು ಸ್ವತಂತ್ರ ನೀತಿಗಳನ್ನು ಅನ್ವೇಷಿಸಿ.",
    syntheticLabel: "ಕೃತಕ ಪ್ರದರ್ಶನ / ಅಳತೆ ಮಾಡಿದ ಫಲಿತಾಂಶಗಳಲ್ಲ",
    tabs: {
      threshold: "ಮಿತಿ",
      temperature: "ತಾಪಮಾನ",
      conformal: "ಕನ್ಫಾರ್ಮಲ್",
      mondrian: "ಮಾಂಡ್ರಿಯನ್ APS",
      riskCoverage: "ಅಪಾಯ–ವ್ಯಾಪ್ತಿ",
      policies: "ನೀತಿ ಹೋಲಿಕೆ",
    },
    reset: "ಮರುಹೊಂದಿಸಿ",
    readMethodology: "ವಿಧಾನ ಓದಿ",
    languageLabel: "ಭಾಷೆ",
    cutoffLabel: "ವಿಶ್ವಾಸ ಮಿತಿ",
    temperatureLabel: "ತಾಪಮಾನ T (> 0)",
    targetCoverageLabel: "ಗುರಿ ವ್ಯಾಪ್ತಿ (1 − α)",
    scenarioLabel: "ಸನ್ನಿವೇಶ",
    showMath: "ಗಣಿತ ಸೂತ್ರ ತೋರಿಸಿ",
    hideMath: "ಸೂತ್ರ ಮರೆಮಾಡಿ",
    showDataTable: "ಸುಲಭ ಡೇಟಾ ಕೋಷ್ಟಕ ನೋಡಿ",
    acceptedLabel: "ಸ್ವೀಕರಿಸಲಾಗಿದೆ",
    withheldLabel: "ತಡೆಹಿಡಿಯಲಾಗಿದೆ",
    automatedLabel: "ಸ್ವಯಂಚಾಲಿತ",
    selectiveRiskLabel: "ಆಯ್ಕೆ ಅಪಾಯ",
    undefinedZeroAccepted: "ವ್ಯಾಖ್ಯಾನಿಸಲಾಗಿಲ್ಲ (0 ಸ್ವೀಕರಿಸಲಾಗಿದೆ)",
    achievedCoverageLabel: "ಸಾಧಿಸಿದ ಅನುಭವಜನ್ಯ ವ್ಯಾಪ್ತಿ",
    unavailableLabel: "ಲಭ್ಯವಿಲ್ಲ",
    inSetLabel: "ಸೆಟ್‌ನಲ್ಲಿದೆ",
    excludedLabel: "ಹೊರಗಿಡಲಾಗಿದೆ",
    pendingEvaluation: "ಮೌಲ್ಯಮಾಪನ ಬಾಕಿ",
    globalPoolingLabel: "ಜಾಗತಿಕ ಪೂಲಿಂಗ್",
    noProhibited: "ಇಲ್ಲ (ನಿಷೇಧಿಸಲಾಗಿದೆ)",
    coverageAxisLabel: "ವ್ಯಾಪ್ತಿ (% ಸ್ವೀಕರಿಸಲಾಗಿದೆ)",
    riskAxisLabel: "ಆಯ್ಕೆ ಅಪಾಯ (%)",
    confidenceAxisLabel: "ವಿಶ್ವಾಸ ಸ್ಕೋರ್ (%)",
    countAxisLabel: "ಸಂಖ್ಯೆ",
  },
  stories: {
    libraryHeading: "ಆಡುವ ಕಥೆಗಳು",
    librarySub: "ಒಂದು ಕಾಲ್ಪನಿಕ ಸನ್ನಿವೇಶದಲ್ಲಿ AI ಹೇಗೆ ಪ್ರತಿಕ್ರಿಯಿಸಬೇಕು ಎಂದು ಆರಿಸಿ ಫಲಿತಾಂಶಗಳನ್ನು ಹೋಲಿಸಿ.",
    playStory: "ಕಥೆ ಪ್ರಾರಂಭಿಸಿ",
    moreHeading: "ಅಭಿವೃದ್ಧಿಯಲ್ಲಿರುವ ಕಥೆಗಳು",
    moreSub: "ಇವು ಯೋಜಿತ ಪೂರ್ವವೀಕ್ಷಣೆಗಳು ಮಾತ್ರ — ಮೇಲಿನ ಪ್ರಮುಖ ಕಥೆ ಮಾತ್ರ ಈಗ ಆಡಬಹುದು.",
    plannedBadge: "ಪೂರ್ವವೀಕ್ಷಣೆ · ಯೋಜಿತ",
    syntheticStory: "ಕಾಲ್ಪನಿಕ ಕಥೆ",
    narrationUnavailable: "ಧ್ವನಿ ವಿವರಣೆ ಲಭ್ಯವಿಲ್ಲ",
    backToLibrary: "ಗ್ರಂಥಾಲಯ",
    prev: "ಹಿಂದಿನದು",
    play: "ಚಾಲನೆ",
    pause: "ವಿರಾಮ",
    next: "ಮುಂದಿನದು",
    restart: "ಮರುಪ್ರಾರಂಭ",
    speed: "ವೇಗ",
    fullscreen: "ಪೂರ್ಣಪರದೆ",
    captions: "ಶೀರ್ಷಿಕೆ",
    captionsOff: "ಆಫ್",
    chapters: ["01 ವಿನಂತಿ", "02 ಭವಿಷ್ಯವಾಣಿ", "03 ಪರ್ಯಾಯಗಳು", "04 ನೀತಿಗಳು", "05 ನಿಮ್ಮ ನಿರ್ಧಾರ", "06 ಪರಿಣಾಮಗಳು"],
    storyTitle: "₹10,000 ತಪ್ಪು ತಿಳುವಳಿಕೆ",
    requestMeta: "ತಮಿಳು ವಿನಂತಿ / ಕೃತಕ ಸ್ಕೋರ್‌ಗಳು",
    chooseFirstHint: "ಮೊದಲು ದೃಶ್ಯ 5 ರಲ್ಲಿ ನಿರ್ಧಾರ ಆರಿಸಿ",
    tryAnotherPath: "ಬೇರೆ ಮಾರ್ಗ ಪ್ರಯತ್ನಿಸಿ",
    compareEndings: "ಅಂತ್ಯಗಳನ್ನು ಹೋಲಿಸಿ",
    openLab: "ಪ್ರಯೋಗಾಲಯ ತೆರೆಯಿರಿ",
  },
  showcase: {
    tabs: ["01 ಪ್ರಿಸ್ಮ್", "02 ಸಂಭವನೀಯತೆ", "03 ಕ್ಯಾಲಿಬ್ರೇಶನ್", "04 ಭವಿಷ್ಯ ಸೆಟ್", "05 ನಿರ್ಧಾರಗಳು"],
    resetView: "ನೋಟ ಮರುಹೊಂದಿಸಿ",
    rotateLeft: "ತಿರುಗಿಸಿ −",
    rotateRight: "ತಿರುಗಿಸಿ +",
    zoomIn: "ಜೂಮ್ +",
    zoomOut: "ಜೂಮ್ −",
    view2D: "Figma 2D ನೋಟ",
    view3D: "ಸಂವಾದಾತ್ಮಕ 3D ಆರ್ಬಿಟ್",
    nextStage: "ಮುಂದಿನ ಹಂತ",
    startTour: "ಮಾರ್ಗದರ್ಶಿ ಪ್ರವಾಸ",
    openLab: "ಪ್ರಯೋಗಾಲಯ ತೆರೆಯಿರಿ",
    syntheticCaption: "ಕೃತಕ ಉದಾಹರಣೆ. ಇದು ನ್ಯೂರಲ್ ಚಟುವಟಿಕೆಯ ನೋಟವಲ್ಲ.",
    dragHint: "ತಿರುಗಿಸಲು ಎಳೆಯಿರಿ ಅಥವಾ ಎಡ/ಬಲ ಕೀಗಳನ್ನು ಬಳಸಿ",
    languageLabel: "ಭಾಷೆ",
    stages: [
      { title: "ಬುದ್ಧಿವಂತಿಕೆಯ ಪ್ರಿಸ್ಮ್", copy: "ಒಂದು ತಮಿಳು ಸಂದೇಶಕ್ಕೆ ಹಲವು ಅರ್ಥಗಳಿರಬಹುದು. Sarvam Prism ಅವುಗಳನ್ನು ಶ್ರೇಣೀಕರಿಸುತ್ತದೆ." },
      { title: "ಸಂಭವನೀಯತೆ ದೃಶ್ಯ", copy: "ಪ್ರಮುಖ ₹10,000 ತಮಿಳು ವರ್ಗಾವಣೆ (91% / 6% / 2% / 1% — ಹಂತ 03 ರಂತೆಯೇ)." },
      { title: "ಕ್ಯಾಲಿಬ್ರೇಶನ್ ಕೋಣೆ", copy: "ತಾಪಮಾನ ಸ್ಕೇಲಿಂಗ್ ಅದೇ 4-ವರ್ಗ ವಿತರಣೆಯನ್ನು ಬದಲಾಯಿಸುತ್ತದೆ. ಶ್ರೇಣಿ ಬದಲಾಗುವುದಿಲ್ಲ." },
      { title: "ಕನ್ಫಾರ್ಮಲ್ ಭವಿಷ್ಯ ಸ್ಥಳ", copy: "ಪ್ರತ್ಯೇಕ ಕೃತಕ APS ಸ್ಕೋರ್ ಉದಾಹರಣೆ. ಗುರಿ ವ್ಯಾಪ್ತಿ ಅನುಭವಜನ್ಯ ವ್ಯಾಪ್ತಿಯಿಂದ ಭಿನ್ನವಾಗಿದೆ." },
      { title: "ನಿರ್ಧಾರ ಜಂಕ್ಷನ್", copy: "ಪ್ರಮುಖ ₹10,000 ಉದಾಹರಣೆ (91%). ಮೂರೂ ನೀತಿಗಳು ಸ್ವತಂತ್ರವಾಗಿ ಮೌಲ್ಯಮಾಪನ ಮಾಡುತ್ತವೆ." },
    ],
  },
  languages: {
    subtitle: "ಒಂದೇ ವಿನಂತಿಯನ್ನು ನಾಲ್ಕು ಭಾಷೆಗಳಲ್ಲಿ ಹೋಲಿಸಿ.",
    compareAll: "ಎಲ್ಲವನ್ನು ಹೋಲಿಸಿ",
    comparePolicies: "ನೀತಿಗಳನ್ನು ಹೋಲಿಸಿ",
    voicePreviewIn: "ಧ್ವನಿ ಪೂರ್ವವೀಕ್ಷಣೆ:",
    reviewStatus: "ಪರಿಶೀಲನಾ ಸ್ಥಿತಿ",
    voiceTrack: "ಧ್ವನಿ ಆಡಿಯೊ ಟ್ರ್ಯಾಕ್",
    notConnectedOffline: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಸಂಪರ್ಕಗೊಂಡಿಲ್ಲ",
    matrixHeading: "ಇಂಟರ್‌ಫೇಸ್ ಭಾಷೆಗಳು (4) vs ಇನ್‌ಪುಟ್ ಭಾಷೆಗಳು",
    matrixSub: "ಪೂರ್ಣ UI ಅನುವಾದ EN, TA, HI ಮತ್ತು KN ಗೆ ಮಾತ್ರ.",
    cols: {
      language: "ಭಾಷೆ",
      code: "ಕೋಡ್",
      uiLocalized: "UI ಅನುವಾದ",
      prism: "Prism / 105B",
      saaras: "Saaras STT",
      bulbul: "Bulbul TTS",
      tier: "ಹಂತ",
    },
    yes: "ಹೌದು",
    no: "ಇಲ್ಲ",
    inputOnly: "ಇನ್‌ಪುಟ್ ಮಾತ್ರ",
    primaryUncertified: "ಪ್ರಮುಖ (ಪ್ರಮಾಣೀಕರಿಸದ)",
    exploratory: "ಪರೀಕ್ಷಾರ್ಥ",
    illustrativeBadge: "ವಿವರಣಾ ಪಠ್ಯ · ಶ್ರೇಣಿ ಹಕ್ಕು ಇಲ್ಲ",
  },
  research: {
    eyebrow: "ConformaIndic / ಸಂಶೋಧನೆ ಮತ್ತು ಸಾಕ್ಷ್ಯ",
    heading: "AI ಯಾವಾಗ ಕಾರ್ಯನಿರ್ವಹಿಸಬೇಕು?",
    subtitle: "ಒಂದೇ ತಮಿಳು ವಿನಂತಿ, ಮೂರು ಸಾಧ್ಯ ನಿರ್ಧಾರಗಳು. ಸ್ವತಂತ್ರ ನೀತಿಗಳನ್ನು ಹೋಲಿಸಿ ಮತ್ತು ಮಿತಿಗಳನ್ನು ತಿಳಿಯಿರಿ.",
    exploreSynthetic: "ಕೃತಕ ಡೇಟಾ ಅನ್ವೇಷಿಸಿ",
    guidedDemo: "ಮಾರ್ಗದರ್ಶಿ ಡೆಮೊ",
    unavailableBadge: "ಅನುಭವಜನ್ಯ ಫಲಿತಾಂಶ ಲಭ್ಯವಿಲ್ಲ",
    navSections: ["01 ನೀತಿಗಳು", "02 ನಿಯಮಾವಳಿ", "03 ಸಾಕ್ಷ್ಯ", "04 ಪಟ್ಟಿ", "05 ಉಲ್ಲೇಖಗಳು"],
    sec1Title: "01 / ಮೂರು ಸ್ವತಂತ್ರ ನೀತಿಗಳು",
    sec2Title: "02 / ಸ್ಥಿರ ನಿಯಮಾವಳಿ ಮಾನದಂಡಗಳು",
    sec3Title: "03 / ಸಾಕ್ಷ್ಯ ಮತ್ತು ಮಿತಿಗಳು",
    sec4Title: "04 / Sarvam ಏಕೀಕರಣ ಪಟ್ಟಿ",
    sec5Title: "05 / ಪ್ರಾಥಮಿಕ ಮೂಲ ಉಲ್ಲೇಖಗಳು",
    referencesSub: "DOI ಲಿಂಕ್‌ಗಳು ನಿಷ್ಕ್ರಿಯ ಉಲ್ಲೇಖಗಳು ಮಾತ್ರ — ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಬಾಹ್ಯ ವಿನಂತಿಗಳಿಲ್ಲ.",
    noCrossrefDoi: "Crossref DOI ಇಲ್ಲ",
    sec1Sub: "Sarvam Prism ಸಂಭವನೀಯ ಉದ್ದೇಶಗಳು ಮತ್ತು ಅಂಕಗಳನ್ನು ನೀಡುತ್ತದೆ. ಪ್ರತಿ ನೀತಿಯೂ ಒಂದೇ ವಿನಂತಿಯನ್ನು ಸ್ವತಂತ್ರವಾಗಿ ಮೌಲ್ಯಮಾಪನ ಮಾಡುತ್ತದೆ.",
    theoryLabel: "ಸಿದ್ಧಾಂತ",
    syntheticNote: "ಕೃತಕ ಉದಾಹರಣೆ / ತಮಿಳು ವರ್ಗಾವಣೆ",
    compareInLab: "ಪ್ರಯೋಗಾಲಯದಲ್ಲಿ ಹೋಲಿಸಿ",
  },
  demo: {
    title: "ಮಾರ್ಗದರ್ಶಿ ಡೆಮೊ",
    durationMeta: "2½ ನಿಮಿಷ / ಕೃತಕ ಸನ್ನಿವೇಶ",
    exit: "ನಿರ್ಗಮಿಸಿ",
    previous: "ಹಿಂದಿನದು",
    restart: "ಮರುಪ್ರಾರಂಭ",
    skipToEvidence: "ಸಾಕ್ಷ್ಯಕ್ಕೆ ತೆರಳಿ",
    exploreIndependently: "ಸ್ವತಂತ್ರವಾಗಿ ನೋಡಿ",
    ctas: ["ಸಂದೇಶ ಓದಿ", "ಭವಿಷ್ಯವಾಣಿ ನೋಡಿ", "ನೀತಿಗಳನ್ನು ಹೋಲಿಸಿ", "ನಿರ್ಧಾರ ಆರಿಸಿ", "ವಿಧಾನ ನೋಡಿ", "ಸಾಕ್ಷ್ಯ ಪರಿಶೀಲಿಸಿ", "ಸಂಶೋಧನೆ ನೋಡಿ"],
  },
  voice: {
    heading: "Viveka ಧ್ವನಿ",
    subtitleOffline: "ಸ್ಕ್ರಿಪ್ಟೆಡ್ ಆಫ್‌ಲೈನ್ ಪೂರ್ವವೀಕ್ಷಣೆ (ಮೈಕ್ರೋಫೋನ್ ಡೇಟಾ ಕಳುಹಿಸಿಲ್ಲ).",
    subtitleLive: "ಲೈವ್ ಪೈಪ್‌ಲೈನ್: ಮೈಕ್ → Saaras STT → Prism → ಖಚಿತೀಕರಣ → Bulbul TTS.",
    modeOffline: "ಆಫ್‌ಲೈನ್ ಪೂರ್ವವೀಕ್ಷಣೆ",
    modeLive: "ಲೈವ್ ಧ್ವನಿ",
    modeLiveReady: "ಸಿದ್ಧವಾಗಿದೆ",
    modeLiveUnavailable: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ",
    startPreview: "ಪೂರ್ವವೀಕ್ಷಣೆ ಪ್ರಾರಂಭಿಸಿ",
    verifyAudioBlocked: "ಆಡಿಯೊ ತಡೆ ಪರಿಶೀಲಿಸಿ",
    switchToText: "ಪಠ್ಯಕ್ಕೆ ಬದಲಿಸಿ",
    cancel: "ರದ್ದು / ಮರುಹೊಂದಿಸಿ",
    disabledBadge: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಮೈಕ್ ಅಪ್‌ಲೋಡ್ ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ",
    previewHeading: "ಸ್ಕ್ರಿಪ್ಟೆಡ್ ಧ್ವನಿ ಸಂವಾದ ಪೂರ್ವವೀಕ್ಷಿಸಿ",
    previewBody: "Viveka ಎಂದಿಗೂ ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಮೈಕ್ರೋಫೋನ್ ಆನ್ ಮಾಡುವುದಿಲ್ಲ.",
    safeguardsEyebrow: "ಧ್ವನಿ ರಕ್ಷಣೆಗಳು",
    safeguardsHeading: "ಪ್ರಾಮಾಣಿಕ ಧ್ವನಿ ಮಿತಿಗಳು",
    openPlaygroundFallback: "ಪ್ಲೇಗ್ರೌಂಡ್‌ನಲ್ಲಿ ತೆರೆಯಿರಿ (ಪಠ್ಯ ಆಯ್ಕೆ)",
    audioPlaybackUnavailable: "ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿ ಆಡಿಯೊ ಪ್ಲೇಬ್ಯಾಕ್ ಲಭ್ಯವಿಲ್ಲ",
    confirmChoicePreview: "ಆಯ್ಕೆ ಖಚಿತಪಡಿಸಿ ಮತ್ತು ಉತ್ತರ ನೋಡಿ",
    useScriptedSample: "ಸ್ಕ್ರಿಪ್ಟೆಡ್ ಮಾದರಿ ಬಳಸಿ",
    safeguards: [
      { label: "ಸರ್ವರ್-ಸೈಡ್ ರುಜುವಾತುಗಳು ಮಾತ್ರ", body: "ಲೈವ್ ಸೇವಾ ಕೀಗಳನ್ನು ಬ್ರೌಸರ್‌ಗೆ ಎಂದಿಗೂ ಬಹಿರಂಗಪಡಿಸಲಾಗುವುದಿಲ್ಲ." },
      { label: "ಮೌನ ಪರ್ಯಾಯವಿಲ್ಲ", body: "ವಿಫಲವಾದ ಲೈವ್ ಕರೆಗಳು ಲಭ್ಯವಿಲ್ಲ ಎಂದು ತಿಳಿಸುತ್ತವೆ; ನಕಲಿ ಪಠ್ಯ/ಆಡಿಯೊ ಬದಲಿಸುವುದಿಲ್ಲ." },
      { label: "ಮಾನವ ಪರಿಶೀಲನೆ", body: "ಉದ್ದೇಶ ವಿಶ್ಲೇಷಣೆಯ ಮೊದಲು ಟ್ರಾನ್ಸ್‌ಕ್ರಿಪ್ಟ್ ಪರಿಶೀಲಿಸಿ ದೃಢಪಡಿಸಬೇಕು." },
      { label: "ಅನುಮೋದಿತ ಮಾತು ಮಾತ್ರ", body: "ಮಾತನಾಡುವ ಉತ್ತರಗಳು ಪರಿಶೀಲಿಸಿದ ಸಲಹಾ ಸ್ಕ್ರಿಪ್ಟ್‌ಗಳನ್ನು ಮಾತ್ರ ಬಳಸುತ್ತವೆ." },
      { label: "ರೆಕಾರ್ಡಿಂಗ್ ಮಿತಿ", body: "REST ಮೋಡ್‌ನಲ್ಲಿ ಧ್ವನಿ ಕ್ಲಿಪ್‌ಗಳು 30 ಸೆಕೆಂಡುಗಳಿಗೆ ಸೀಮಿತವಾಗಿವೆ." },
    ],
  },
  translationReviewNote: "Draft Kannada UI localization — pending native-speaker review.",
};

export const UI_COPY: Record<UiLocale, UiCopy> = {
  "en-US": EN,
  "ta-IN": TA,
  "hi-IN": HI,
  "kn-IN": KN,
};

export function getUiCopy(locale: string): UiCopy {
  if (locale === "ta-IN" || locale === "hi-IN" || locale === "kn-IN" || locale === "en-US") {
    return UI_COPY[locale];
  }
  return EN;
}
