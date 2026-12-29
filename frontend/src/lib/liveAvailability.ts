import type { LiveCapabilitiesResponse } from "../types/v2";

type Product = "prism" | "sarvam_105b" | "saaras" | "bulbul" | "doc_ai";

export function canUse(caps: LiveCapabilitiesResponse | null, product: Product): boolean {
  if (!caps || (caps.calls_remaining?.[product] ?? 0) <= 0) return false;
  return caps.product_available?.[product] ?? caps.live_ready;
}

export function availability(caps: LiveCapabilitiesResponse | null, product: Product, state: string): string {
  if (state === "loading") return "Checking live availability…";
  if (!caps || state === "error") return "Live status unavailable";
  if (caps.reason === "API_KEY_UNCONFIGURED") return "Server credentials missing";
  if (caps.reason === "AUTHORIZATION_EXPIRED") return "Live authorization expired";
  if (!caps.live_mode_enabled) return "Offline preview only";
  if ((caps.calls_remaining?.[product] ?? 0) <= 0) return "Call limit reached";
  if (caps.product_affordable?.[product] === false || caps.reason === "BUDGET_EXHAUSTED") {
    return "Estimated spending limit reached";
  }
  return canUse(caps, product) ? "Ready" : "Live processing unavailable";
}
