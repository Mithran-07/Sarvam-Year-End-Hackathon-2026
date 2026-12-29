/** Pure, mathematically sound client-side helpers (mirrors Python backend invariants). */

export function formatPct(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "Unavailable";
  }
  return `${(value * 100).toFixed(digits)}%`;
}

export function softmaxTemperatureLogits(logits: number[], temperature: number): number[] {
  if (!Number.isFinite(temperature) || temperature <= 0) {
    throw new Error("Temperature T must be a positive finite number.");
  }
  if (logits.length === 0) {
    return [];
  }
  const scaled = logits.map((z) => z / temperature);
  const maxVal = Math.max(...scaled);
  const exps = scaled.map((z) => Math.exp(z - maxVal));
  const denom = exps.reduce((a, b) => a + b, 0);
  return exps.map((e) => e / denom);
}

export function computeSelectiveRisk(errorCount: number, acceptedCount: number): number | null {
  if (acceptedCount <= 0) {
    return null; // Undefined risk is NEVER reported as 0.0
  }
  return errorCount / acceptedCount;
}

export function detectWebGLSupport(): boolean {
  if (typeof document === "undefined") {
    return false;
  }
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl") || canvas.getContext("experimental-webgl")),
    );
  } catch {
    return false;
  }
}

export function clamp(val: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, val));
}

export const PROVENANCE_LABELS: Record<string, { short: string; tone: string }> = {
  SYNTHETIC_DEMONSTRATION: { short: "Synthetic demonstration", tone: "synthetic" },
  OFFLINE_FIXTURE_NOT_LIVE_API: { short: "Offline fixture · Not live API", tone: "fixture" },
  THEORETICAL_EXPLANATION: { short: "Theory", tone: "theory" },
  PENDING_EVALUATION: { short: "Pending evaluation", tone: "pending" },
  UNAVAILABLE: { short: "Unavailable", tone: "unavailable" },
};
