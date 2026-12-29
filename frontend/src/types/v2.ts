export type DecisionOutcome = "Accept" | "Clarify" | "Escalate";
export type ProvenanceTag =
  | "SYNTHETIC_DEMONSTRATION"
  | "OFFLINE_FIXTURE_NOT_LIVE_API"
  | "THEORETICAL_EXPLANATION"
  | "PENDING_EVALUATION"
  | "UNAVAILABLE";

export type AppRoute =
  | "/"
  | "/playground"
  | "/stories"
  | "/stories/transfer"
  | "/lab"
  | "/showcase"
  | "/voice"
  | "/languages"
  | "/research"
  | "/demo";

export interface CandidateItem {
  id: string;
  label: string;
  probability: number;
  description: string;
}

export interface PolicyEvaluation {
  policy_id: string;
  name: string;
  revision: string;
  applicability: string;
  inputs: Record<string, unknown>;
  outcome: DecisionOutcome;
  reason: string;
  evidence_provenance: ProvenanceTag;
  is_certified: boolean;
  note?: string;
}

export interface ClarificationOption {
  id: string;
  label: string;
  outcome_hint: string;
}

export interface SyntheticScenario {
  id: string;
  key: string;
  category: string;
  title: string;
  locale: string;
  language_label: string;
  native_text: string;
  english_gloss: string;
  context_note: string;
  provenance: ProvenanceTag;
  is_empirical: boolean;
  is_live: boolean;
  model_label: string;
  candidates: CandidateItem[];
  clarification_question: Record<string, string>;
  clarification_options: ClarificationOption[];
}

export interface BackendFixtureSummary {
  fixture_id: string;
  language_code: string;
  label: string;
  description: string;
  input_text: string;
  english_gloss: string;
  provenance: ProvenanceTag;
}

export interface ScenariosResponse {
  synthetic_scenarios: SyntheticScenario[];
  backend_fixtures: BackendFixtureSummary[];
  provenance_note: string;
}

export interface AnalysisSelector {
  locale: string;
  scenario_id?: string;
  fixture_id?: string;
}

export interface ReceiptEnvelope {
  body: {
    schema: string;
    stage: string;
    selector: AnalysisSelector;
    provenance: ProvenanceTag;
    analysis_sha256: string;
    backend_decision: string | null;
    primary_decision: DecisionOutcome | null;
    raw_top_probability: number | null;
    top_intent: string | null;
    is_live: boolean;
    is_empirical: boolean;
    external_action_taken: boolean;
    human_reviewer_contacted: boolean;
    can_execute_external_action: boolean;
    is_certified_accept: boolean;
    original_receipt_sha256?: string;
    choice_id?: string;
    choice_label?: string;
    confirmed?: boolean;
  };
  sha256: string;
  trust: string;
}

export interface PlaygroundAnalyzeResponse {
  status: "READY" | "UNAVAILABLE";
  mode: string;
  provenance: ProvenanceTag;
  is_empirical: boolean;
  is_live: boolean;
  selector?: AnalysisSelector;
  receipt?: ReceiptEnvelope | null;
  scenario_id?: string;
  fixture_id?: string;
  locale: string;
  input_text: string;
  english_gloss?: string;
  context_note?: string;
  model_revision?: string;
  prediction_id?: string;
  top_intent?: string;
  raw_top_probability: number | null;
  entropy_nats?: number | null;
  calibrated_available: boolean;
  candidates: CandidateItem[];
  policies: PolicyEvaluation[];
  clarification_question?: string;
  clarification_options?: ClarificationOption[];
  backend_decision?: string;
  reason_codes?: Array<{ code: string; explanation: string }>;
  primary_decision?: DecisionOutcome;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  message?: string;
}

export interface PlaygroundClarifyResponse {
  status: "RESOLVED" | "EDIT_REQUESTED";
  choice?: ClarificationOption;
  receipt?: ReceiptEnvelope | null;
  selector: AnalysisSelector;
  provenance: ProvenanceTag;
  backend_decision: string | null;
  primary_decision: DecisionOutcome | null;
  original_receipt_sha256?: string;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
}

export interface ReceiptVerifyResponse {
  valid: boolean;
  trust: string;
  provider_authenticated: boolean;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
}

export interface HistoryEntry {
  selector: AnalysisSelector;
  stage: string;
  receipt: ReceiptEnvelope;
}

export interface HistoryRestoreResponse {
  entries: HistoryEntry[];
  storage: string;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
}

export interface VoiceTranscribeResponse {
  status: "TRANSCRIPT_READY" | "UNAVAILABLE";
  sample_id?: string;
  locale?: string;
  provenance?: ProvenanceTag;
  audio_received?: boolean;
  transcript: string | null;
  audio?: null;
  message?: string;
  requires_confirmation?: boolean;
  text_fallback?: string;
  retry_allowed?: boolean;
  narration_track?: null;
  clarification_question?: string;
  clarification_options?: ClarificationOption[];
  transcript_sha256?: string;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
}

export interface VoiceRespondResponse {
  status: "RESPONDED";
  provenance: ProvenanceTag;
  locale: string;
  choice_id: string;
  transcript_sha256: string;
  response_text: string;
  response_locale: string;
  script_review: string;
  audio: null;
  audio_status: string;
  external_execution: boolean;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
}

export interface StoryState {
  story_id: string;
  scene: number;
  scene_id: string;
  duration_seconds: number;
  captions: Record<string, string>;
  narration_track: null;
  next_scene: number | null;
  decisions: DecisionOutcome[];
  kind: string;
  choice: DecisionOutcome | null;
  consequence: string | null;
  reliability_explanation: string | null;
  provenance: ProvenanceTag;
  requires_choice: boolean;
  complete: boolean;
  is_live: boolean;
  is_empirical: boolean;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
  is_certified_accept: boolean;
  state_sha256: string;
}

export interface ThresholdBin {
  bin_start: number;
  bin_end: number;
  count: number;
  accepted: boolean;
  accepted_count?: number;
}

export interface ThresholdResponse {
  experiment: "confidence_threshold";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  locale: string;
  language_label: string;
  threshold: number;
  total_items: number;
  accepted_count: number;
  withheld_count: number;
  coverage: number;
  error_count: number;
  selective_risk: number | null;
  bins: ThresholdBin[];
  note: string;
}

export interface TemperatureResponse {
  experiment: "temperature_scaling";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  method: string;
  temperature: number;
  clipped_entries: number;
  ranking_preserved: boolean;
  argmax_preserved: boolean;
  items: Array<{ label: string; before: number; after: number }>;
  metrics_note: string;
  single_item_nll_before: number;
  single_item_nll_after: number;
  single_item_brier_before: number;
  single_item_brier_after: number;
  formula: string;
}

export interface ConformalResponse {
  experiment: "conformal_prediction";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  method: string;
  target_coverage: number;
  alpha: number;
  achieved_empirical_coverage: number | null;
  synthetic_calibration_n: number;
  min_required_n: number;
  rank_k: number;
  sufficient_samples: boolean;
  q_hat_synthetic: number | null;
  candidates: Array<{ label: string; probability: number; aps_score: number; included: boolean }>;
  prediction_set: string[];
  note: string;
  guarantee_caveat: string;
}

export interface MondrianResponse {
  experiment: "mondrian_aps";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  groups: Array<{
    locale: string;
    language_label: string;
    native_label: string;
    empirical_sample_count: number | null;
    empirical_quantile: number | null;
    empirical_achieved_coverage: number | null;
    status: string;
    pooling_used: boolean;
    synthetic_illustration_n: number;
    synthetic_note: string;
  }>;
  note: string;
}

export interface RiskCoverageResponse {
  experiment: "risk_coverage";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  locale: string;
  language_label: string;
  points: Array<{ threshold: number; coverage: number; accepted: number; risk: number | null }>;
  note: string;
}

export interface PolicyCompareResponse {
  experiment: "policy_comparison";
  provenance: ProvenanceTag;
  is_empirical: boolean;
  scenario_key: string;
  scenario_title: string;
  locale: string;
  raw_top_probability: number;
  policies: PolicyEvaluation[];
  note: string;
}

export interface CoreLanguageEntry {
  code: string;
  name: string;
  native_name: string;
  tier: string;
  script_review_status: string;
  empirical_results_available: boolean;
  voice_playback_available: boolean;
  greeting: string;
  request: string;
  gloss: string;
  clarify_prompt: string;
  note: string;
}

export interface LanguagesResponse {
  core_languages: CoreLanguageEntry[];
  primary_codes: string[];
  exploratory_codes: string[];
  note: string;
}

export interface ResearchReferenceItem {
  id: string;
  topic: string;
  citation: string;
  doi: string | null;
  url: string | null;
  note: string;
}

export interface ResearchEvidenceResponse {
  provenance: ProvenanceTag;
  empirical_runs_attached: boolean;
  approved_plan_sha256: string | null;
  protocol: {
    primary_method: string;
    secondary_method: string;
    risk_target: number;
    held_out_wilson_upper: number;
    conformal_alpha: number;
    conformal_sensitivity_alpha: number;
    conformal_primary_method: string;
    conformal_comparator_method: string;
    primary_languages: string[];
    indic_languages: string[];
    partition_tier: string;
    dataset_version: string;
    model_id: string;
    hard_max_calls_pilot: number;
  };
  products: Array<{
    product_id: string;
    name: string;
    status: string;
    adapter_status: string;
    model_id: string;
    role: string;
    supported_languages: string;
    live_calls: number | null;
    note: string;
  }>;
  evidence_rows: Array<{ id: string; label: string; provenance: ProvenanceTag; detail: string }>;
  references: string[];
  reference_items?: ResearchReferenceItem[];
}

export interface CapabilitiesResponse {
  product_name: string;
  former_name: string;
  tagline: string;
  mode: string;
  live_sarvam_enabled: boolean;
  external_actions_enabled: boolean;
  empirical_runs_attached: boolean;
  scientific_certification: boolean;
  holds: Record<string, unknown>;
  classifications: Array<{ feature: string; class: string; status: string }>;
}

export interface LiveLanguageRow {
  code: string;
  name: string;
  native_name: string;
  tier: string;
  is_ui_language: boolean;
  prism_supported: boolean;
  sarvam_105b_supported: boolean;
  saaras_stt_supported: boolean;
  saaras_api_code: string;
  bulbul_tts_supported: boolean;
  bulbul_api_code: string;
  certification_eligible: boolean;
  note: string;
}

export interface LiveCapabilitiesResponse {
  api_version: string;
  live_mode_enabled: boolean;
  key_configured: boolean;
  live_ready: boolean;
  auth_required?: boolean;
  rate_limit_per_min?: number;
  max_concurrent_requests?: number;
  durable_ledger_configured?: boolean;
  ledger_backend?: "upstash_redis" | "file" | "ephemeral_memory";
  global_est_inr_reserved?: number;
  global_max_est_inr?: number | null;
  data_retention?: Record<string, unknown>;
  reason: string;
  approved_plan_sha256: string | null;
  scientific_certification: boolean;
  external_actions_enabled: boolean;
  automatic_retries: number;
  models?: Record<string, string>;
  calls_used?: Record<string, number>;
  call_limits?: Record<string, number>;
  calls_remaining?: Record<string, number>;
  product_available?: Record<string, boolean>;
  product_affordable?: Record<string, boolean>;
  ui_languages: string[];
  primary_input_languages: string[];
  exploratory_input_languages: string[];
  supported_taxonomies?: string[];
  saaras_rest_limitations?: string[];
  language_matrix: LiveLanguageRow[];
}

export interface LivePlaygroundAnalyzeResponse {
  status: "READY" | "UNAVAILABLE";
  error_code?: string;
  message?: string;
  mode?: string;
  provenance?: string;
  evidence_source_kind?: string;
  is_live: boolean;
  is_empirical: boolean;
  is_certified: boolean;
  fallback_used: boolean;
  locale: string;
  input_text?: string;
  taxonomy_id?: string;
  model_revision?: string;
  prediction_id?: string;
  top_intent?: string;
  top_intent_id?: string;
  raw_top_probability: number | null;
  top2_margin?: number;
  entropy_nats?: number;
  calibrated_available?: boolean;
  latency_s?: number;
  candidates: CandidateItem[];
  backend_decision?: string;
  primary_decision?: DecisionOutcome;
  reason_codes?: Array<{ code: string; explanation: string }>;
  clarification_question?: string | null;
  clarification_options?: ClarificationOption[] | null;
  advisory_explanation?: {
    model: string;
    text: string;
    bound_outcome: string;
    guardrail_flags: string[];
    estimated_inr: number;
    never_overrides_verdict: boolean;
  } | null;
  advisory_error?: string | null;
  receipt?: ReceiptEnvelope | null;
  external_action_taken: boolean;
  human_reviewer_contacted: boolean;
  can_execute_external_action: boolean;
}

export interface LiveVoiceTranscribeResponse {
  status: "TRANSCRIPT_READY" | "UNAVAILABLE";
  error_code?: string;
  message?: string;
  is_live: boolean;
  evidence_source_kind?: string;
  fallback_used: boolean;
  transcript: string | null;
  detected_language_code?: string | null;
  language_probability?: number | null;
  model?: string;
  audio_sha256?: string;
  request_id?: string | null;
  latency_s?: number;
  requires_user_confirmation?: boolean;
  limitations?: string[];
  transcript_sha256?: string;
}

export interface LiveVoiceSynthesizeResponse {
  status: "AUDIO_READY" | "UNAVAILABLE";
  error_code?: string;
  message?: string;
  is_live: boolean;
  evidence_source_kind?: string;
  fallback_used: boolean;
  audio_base64: string | null;
  mime_type?: string;
  codec?: string;
  audio_sha256?: string;
  char_count?: number;
  estimated_inr?: number;
  language_code?: string;
  model?: string;
  speaker?: string;
  request_id?: string | null;
  latency_s?: number;
  bound_outcome?: string;
}

export interface LiveDocumentExtractResponse {
  status: "EXTRACTED" | "UNAVAILABLE";
  error_code?: string;
  message?: string;
  is_live: boolean;
  evidence_source_kind?: string;
  fallback_used: boolean;
  model?: string;
  job_id?: string;
  filename?: string;
  language?: string;
  document_sha256?: string;
  pages_processed?: number;
  raw_text_length?: number;
  sanitized_text?: string;
  truncated?: boolean;
  injection_flags?: string[];
  trusted?: boolean;
  requires_user_confirmation?: boolean;
  estimated_inr?: number;
  latency_s?: number;
  retention?: string;
}
