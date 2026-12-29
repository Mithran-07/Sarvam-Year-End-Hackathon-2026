import { useEffect, useState } from "react";
import { getUiCopy } from "../lib/i18n";
import type { AppRoute } from "../types/v2";
import { ArrowRightIcon, VivekaMark } from "./Primitives";

interface AppShellProps {
  route: AppRoute;
  theme: "light" | "dark";
  uiLocale: string;
  immersive?: boolean;
  onNavigate: (r: AppRoute) => void;
  onToggleTheme: () => void;
  onChangeLocale: (loc: string) => void;
  children: React.ReactNode;
}

const LANG_OPTIONS: Array<{ code: string; short: string; label: string }> = [
  { code: "en-US", short: "EN", label: "English" },
  { code: "ta-IN", short: "TA", label: "தமிழ் · Tamil" },
  { code: "hi-IN", short: "HI", label: "हिन्दी · Hindi" },
  { code: "kn-IN", short: "KN", label: "ಕನ್ನಡ · Kannada" },
];

export function AppShell({
  route,
  theme,
  uiLocale,
  immersive = false,
  onNavigate,
  onToggleTheme,
  onChangeLocale,
  children,
}: AppShellProps) {
  const [exploreOpen, setExploreOpen] = useState(false);
  const [langOpen, setLangOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const copy = getUiCopy(uiLocale);
  const t = copy.nav;

  const exploreItems: Array<{ route: AppRoute; title: string; desc: string }> = [
    { route: "/showcase", title: t.showcase, desc: t.exploreDesc.showcase },
    { route: "/voice", title: t.voice, desc: t.exploreDesc.voice },
    { route: "/languages", title: t.languages, desc: t.exploreDesc.languages },
    { route: "/research", title: t.research, desc: t.exploreDesc.research },
    { route: "/demo", title: t.guidedDemo, desc: t.exploreDesc.guidedDemo },
  ];

  useEffect(() => {
    setExploreOpen(false);
    setLangOpen(false);
    setMobileOpen(false);
  }, [route]);

  const isExploreActive = ["/showcase", "/voice", "/languages", "/research", "/demo"].includes(route);
  const activeLang = LANG_OPTIONS.find((l) => l.code === uiLocale) ?? LANG_OPTIONS[0];

  const go = (r: AppRoute) => {
    setExploreOpen(false);
    setLangOpen(false);
    setMobileOpen(false);
    onNavigate(r);
  };

  return (
    <div className="app-root">
      <a className="skip-link" href="#main-content">
        {t.skipToContent}
      </a>

      {!immersive && (
        <header className="site-header">
          <div className="container site-header-inner">
            <button
              type="button"
              className="brand-lockup"
              onClick={() => go("/")}
              aria-label="Viveka AI — Go to Home"
            >
              <span className="brand-mark-wrap">
                <VivekaMark size={45.1} light={theme === "dark"} />
              </span>
              <span className="brand-wordmark">
                <strong>Viveka AI</strong>
                <span>{copy.home.footerTagline}</span>
              </span>
            </button>

            <nav className="nav-primary" aria-label="Primary navigation">
              <button
                type="button"
                className={`nav-link${route === "/" ? " active" : ""}`}
                aria-current={route === "/" ? "page" : undefined}
                onClick={() => go("/")}
              >
                {t.home}
              </button>
              <button
                type="button"
                className={`nav-link${route === "/playground" ? " active" : ""}`}
                aria-current={route === "/playground" ? "page" : undefined}
                onClick={() => go("/playground")}
              >
                {t.playground}
              </button>
              <button
                type="button"
                className={`nav-link${route.startsWith("/stories") ? " active" : ""}`}
                aria-current={route.startsWith("/stories") ? "page" : undefined}
                onClick={() => go("/stories")}
              >
                {t.stories}
              </button>
              <button
                type="button"
                className={`nav-link${route === "/lab" ? " active" : ""}`}
                aria-current={route === "/lab" ? "page" : undefined}
                onClick={() => go("/lab")}
              >
                {t.lab}
              </button>

              <div className="nav-dropdown-wrap">
                <button
                  type="button"
                  className={`nav-link${isExploreActive ? " active" : ""}`}
                  aria-expanded={exploreOpen}
                  aria-haspopup="menu"
                  onClick={() => {
                    setLangOpen(false);
                    setExploreOpen((prev) => !prev);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Escape") setExploreOpen(false);
                  }}
                >
                  {t.explore}
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                    <path d="M4 6L8 10L12 6" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </button>
                {exploreOpen && (
                  <div className="nav-dropdown" role="menu">
                    {exploreItems.map((item) => (
                      <button
                        key={item.route}
                        type="button"
                        role="menuitem"
                        className="nav-dropdown-item"
                        onClick={() => go(item.route)}
                      >
                        <strong>{item.title}</strong>
                        <small>{item.desc}</small>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </nav>

            <div className="header-actions">
              <div className="nav-dropdown-wrap hide-mobile">
                <button
                  type="button"
                  className="header-lang-trigger"
                  aria-expanded={langOpen}
                  aria-haspopup="menu"
                  aria-label={`${t.interfaceLanguage}: ${activeLang.label}`}
                  onClick={() => {
                    setExploreOpen(false);
                    setLangOpen((v) => !v);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Escape") setLangOpen(false);
                  }}
                >
                  <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                    <path d="M17.5 10C17.5 14.1421 14.1421 17.5 10 17.5C5.85786 17.5 2.5 14.1421 2.5 10C2.5 5.85786 5.85786 2.5 10 2.5C14.1421 2.5 17.5 5.85786 17.5 10Z" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
                    <path d="M13.3333 10C13.3333 14.1421 11.8409 17.5 10 17.5C8.15905 17.5 6.66667 14.1421 6.66667 10C6.66667 5.85786 8.15905 2.5 10 2.5C11.8409 2.5 13.3333 5.85786 13.3333 10Z" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
                    <path d="M2.5 10H17.5" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
                  </svg>
                  <span>{activeLang.short}</span>
                  <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                    <path d="M3.5 5.25L7 8.75L10.5 5.25" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </button>
                {langOpen && (
                  <div className="nav-dropdown" style={{ right: 0, left: "auto", minWidth: 185 }} role="menu">
                    {LANG_OPTIONS.map((opt) => (
                      <button
                        key={opt.code}
                        type="button"
                        role="menuitemradio"
                        aria-checked={uiLocale === opt.code}
                        className="nav-dropdown-item"
                        onClick={() => {
                          onChangeLocale(opt.code);
                          setLangOpen(false);
                        }}
                      >
                        <strong style={{ color: uiLocale === opt.code ? "var(--accept)" : undefined }}>
                          {opt.label}
                        </strong>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <button
                type="button"
                className="header-theme-btn"
                onClick={onToggleTheme}
                aria-label={theme === "light" ? t.themeDark : t.themeLight}
                title={`Theme: ${theme}`}
              >
                {theme === "light" ? (
                  <svg width="21" height="21" viewBox="0 0 21 21" fill="none" aria-hidden="true">
                    <path d="M17.9375 12.25C16.6797 12.485 15.3835 12.41 14.1612 12.0315C12.9389 11.6529 11.8273 10.9822 10.9225 10.0775C10.0177 9.17266 9.34702 8.06102 8.96847 6.83872C8.58993 5.61643 8.51492 4.3203 8.74996 3.0625C7.34051 3.32587 6.02972 3.96905 4.95897 4.92266C3.88821 5.87627 3.09813 7.10412 2.67395 8.47378C2.24976 9.84343 2.20757 11.3029 2.55192 12.6948C2.89627 14.0867 3.6141 15.3581 4.62798 16.372C5.64185 17.3859 6.9133 18.1037 8.30517 18.448C9.69705 18.7924 11.1565 18.7502 12.5262 18.326C13.8958 17.9018 15.1237 17.1117 16.0773 16.041C17.0309 14.9702 17.6741 13.6594 17.9375 12.25Z" strokeWidth="1.575" strokeLinecap="round" strokeLinejoin="round" stroke="currentColor" />
                  </svg>
                ) : (
                  <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
                    <circle cx="12" cy="12" r="4.8" />
                    <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" strokeLinecap="round" />
                  </svg>
                )}
              </button>

              <button
                type="button"
                className="btn btn-primary header-cta hide-mobile"
                onClick={() => go("/playground")}
              >
                {t.tryViveka} <ArrowRightIcon size={18} />
              </button>

              <button
                type="button"
                className="header-theme-btn mobile-menu-btn"
                aria-label={t.openMenu}
                aria-expanded={mobileOpen}
                onClick={() => setMobileOpen(true)}
              >
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" aria-hidden="true">
                  <path d="M3 6h18M3 12h18M3 18h18" strokeLinecap="round" />
                </svg>
              </button>
            </div>
          </div>
        </header>
      )}

      {mobileOpen && (
        <div className="mobile-drawer" role="dialog" aria-modal="true" aria-label="Navigation menu" onClick={() => setMobileOpen(false)}>
          <div className="mobile-drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <strong>Viveka AI</strong>
              <button type="button" className="header-theme-btn" onClick={() => setMobileOpen(false)} aria-label={t.closeMenu}>
                ✕
              </button>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", paddingBottom: 10, borderBottom: "1px solid var(--rule)" }}>
              {LANG_OPTIONS.map((opt) => (
                <button
                  key={opt.code}
                  type="button"
                  className={`chip-btn${uiLocale === opt.code ? " active" : ""}`}
                  style={{ minHeight: 34, padding: "0 11px", fontSize: 12.5 }}
                  onClick={() => onChangeLocale(opt.code)}
                >
                  {opt.short}
                </button>
              ))}
            </div>
            {(
              [
                ["/", t.home],
                ["/playground", t.playground],
                ["/stories", t.stories],
                ["/stories/transfer", copy.home.sec3Title],
                ["/lab", t.lab],
                ["/showcase", t.showcase],
                ["/voice", t.voice],
                ["/languages", t.languages],
                ["/research", t.research],
                ["/demo", t.guidedDemo],
              ] as Array<[AppRoute, string]>
            ).map(([r, label]) => (
              <button
                key={r}
                type="button"
                className={`mobile-drawer-item${route === r ? " active" : ""}`}
                onClick={() => go(r)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div id="main-content" tabIndex={-1}>
        {children}
      </div>

      {!immersive && (
        <footer className="site-footer">
          <div className="container footer-inner">
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <VivekaMark size={34} light />
              <div>
                <strong style={{ display: "block", fontSize: 24, fontWeight: 600, letterSpacing: "-0.03em" }}>
                  {copy.home.footerTagline}
                </strong>
                <span style={{ fontSize: 12.5, color: "#b6c7cf" }}>
                  {copy.home.footerSub}
                  {uiLocale !== "en-US" ? ` · ${copy.translationReviewNote}` : ""}
                </span>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
              <button type="button" className="btn btn-ghost btn-sm" style={{ color: "#d7e3e8" }} onClick={() => go("/research")}>
                {copy.home.footerResearch}
              </button>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => go("/playground")}>
                {t.tryViveka} <ArrowRightIcon size={15} />
              </button>
            </div>
          </div>
        </footer>
      )}
    </div>
  );
}
