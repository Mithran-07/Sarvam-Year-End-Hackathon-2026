import type { DecisionOutcome, ProvenanceTag } from "../types/v2";
import { PROVENANCE_LABELS } from "../lib/labMath";

/**
 * Official Viveka AI 4-facet V logo mark extracted faithfully from Figma sjMGZPICG0WJg9WKjAEK1d.
 * ViewBox 45.1 x 38.54; colors #142332 (navy), #087F70 (emerald), #54D6B5 (mint).
 */
export function VivekaMark({
  size = 45.1,
  animated = false,
  light = false,
}: {
  size?: number;
  animated?: boolean;
  light?: boolean;
}) {
  const height = (size * 38.54) / 45.1;
  return (
    <svg
      className={animated ? "brand-mark-animated" : undefined}
      width={size}
      height={height}
      viewBox="0 0 45.1 38.54"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        className="brand-facet brand-facet-1"
        d="M0 0L18.86 17.22L22.55 38.54L0 0Z"
        fill={light ? "#26435e" : "#142332"}
      />
      <path
        className="brand-facet brand-facet-2"
        d="M0 0L22.55 7.38L18.86 17.63L0 0Z"
        fill="#087F70"
      />
      <path
        className="brand-facet brand-facet-3"
        d="M45.1 0L26.24 17.22L22.55 38.54L45.1 0Z"
        fill="#087F70"
      />
      <path
        className="brand-facet brand-facet-4"
        d="M45.1 0L22.55 7.38L26.24 17.63L45.1 0Z"
        fill="#54D6B5"
      />
    </svg>
  );
}

/** Exact Figma DecisionIndicator icons (accept / clarify / escalate) */
export function DecisionIcon({ outcome, size = 20 }: { outcome: DecisionOutcome; size?: number }) {
  if (outcome === "Accept") {
    return (
      <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M17.5 10C17.5 14.1421 14.1421 17.5 10 17.5C5.85786 17.5 2.5 14.1421 2.5 10C2.5 5.85786 5.85786 2.5 10 2.5C14.1421 2.5 17.5 5.85786 17.5 10Z" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
        <path d="M6.66667 10L9.16667 12.5L13.3333 7.5" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
      </svg>
    );
  }
  if (outcome === "Clarify") {
    return (
      <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M7.91667 7.08333C7.91667 6.72822 8.00744 6.37899 8.18037 6.06882C8.3533 5.75866 8.60265 5.49784 8.90473 5.31114C9.20681 5.12445 9.5516 5.01807 9.90636 5.00211C10.2611 4.98614 10.6141 5.06113 10.9317 5.21994C11.2493 5.37876 11.5211 5.61613 11.7212 5.90951C11.9213 6.20289 12.043 6.54256 12.0749 6.89624C12.1068 7.24992 12.0478 7.60589 11.9034 7.93033C11.759 8.25477 11.5341 8.53693 11.25 8.75C10.4167 9.16667 10 9.58333 10 10.4167M10 12.9167H10.0083M17.5 9.16667C17.5 11.1558 16.7098 13.0634 15.3033 14.47C13.8968 15.8765 11.9891 16.6667 10 16.6667H3.33333L4.58333 13.3333C3.72043 12.4106 3.10459 11.2849 2.79296 10.0606C2.48133 8.83632 2.484 7.55315 2.80074 6.33017C3.11747 5.1072 3.73801 3.98404 4.60475 3.06494C5.47149 2.14584 6.55636 1.46057 7.75868 1.07272C8.96099 0.684879 10.2418 0.607028 11.4822 0.846394C12.7227 1.08576 13.8826 1.63459 14.8542 2.44194C15.8259 3.2493 16.5779 4.28903 17.0405 5.46464C17.503 6.64025 17.6611 7.91365 17.5 9.16667Z" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
      </svg>
    );
  }
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M3.33333 16.6667V15C3.53217 13.823 4.14554 12.7559 5.06256 11.9917C5.97958 11.2276 7.13975 10.8167 8.33333 10.8333H10C11.1936 10.8167 12.3537 11.2276 13.2708 11.9917C14.1878 12.7559 14.8012 13.823 15 15V16.6667M19.1667 5.83333L16.6667 3.33333L14.1667 5.83333M16.6667 3.33333V10" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
      <path d="M11.6667 5.41667C11.6667 7.25762 10.1743 8.75 8.33333 8.75C6.49238 8.75 5 7.25762 5 5.41667C5 3.57572 6.49238 2.08333 8.33333 2.08333C10.1743 2.08333 11.6667 3.57572 11.6667 5.41667Z" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
    </svg>
  );
}

/** Floating Figma DecisionIndicator (panel bg, rule border, 24px radius, soft shadow) */
export function DecisionPill({
  outcome,
  floating = false,
  label,
}: {
  outcome: DecisionOutcome;
  floating?: boolean;
  label?: string;
}) {
  const tone = outcome.toLowerCase();
  return (
    <span className={`decision-pill ${tone}${floating ? " floating" : ""}`}>
      <DecisionIcon outcome={outcome} size={floating ? 20 : 16} />
      <span>{label ?? outcome}</span>
    </span>
  );
}

export function ProvenanceBadge({ tag, label }: { tag: ProvenanceTag; label?: string }) {
  const meta = PROVENANCE_LABELS[tag] ?? { short: tag, tone: "theory" };
  return <span className={`prov-tag ${meta.tone}`}>{label ?? meta.short}</span>;
}

export function ArrowRightIcon({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M4 10H16M11 5L16 10L11 15" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ArrowUpRightIcon({ size = 15 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M4.5 11.5L11.5 4.5M6 4.5H11.5V10" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function PrismSpectrumIcon() {
  return (
    <svg width="32" height="16" viewBox="0 0 32 16" fill="none" aria-hidden="true">
      <path d="M0 8H8L12 3L17 14L22 5L25 8H32" strokeWidth="2" stroke="currentColor" />
    </svg>
  );
}

export function PlayCircleIcon({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 22 22" fill="none" aria-hidden="true">
      <circle cx="11" cy="11" r="8.25" stroke="currentColor" strokeWidth="1.6" />
      <path d="M9.2 7.8L14.4 11L9.2 14.2V7.8Z" fill="currentColor" />
    </svg>
  );
}

export function OrbitIcon({ size = 19 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="10" r="3.2" stroke="currentColor" strokeWidth="1.4" />
      <ellipse cx="10" cy="10" rx="8.5" ry="4.2" transform="rotate(-22 10 10)" stroke="currentColor" strokeWidth="1.4" />
      <circle cx="16.4" cy="7.1" r="1.2" fill="currentColor" />
    </svg>
  );
}
