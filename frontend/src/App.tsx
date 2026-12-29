import { useCallback, useEffect, useState } from "react";
import { AppShell } from "./components/AppShell";
import { DemoPosterModal } from "./components/DemoPosterModal";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { GuidedDemoScreen } from "./screens/GuidedDemoScreen";
import { HomeScreen } from "./screens/HomeScreen";
import { LabScreen } from "./screens/LabScreen";
import { LanguagesScreen } from "./screens/LanguagesScreen";
import { PlaygroundScreen } from "./screens/PlaygroundScreen";
import { ResearchScreen } from "./screens/ResearchScreen";
import { ShowcaseScreen } from "./screens/ShowcaseScreen";
import { FlagshipStoryScreen, StoriesLibraryScreen } from "./screens/StoriesScreen";
import { VoiceScreen } from "./screens/VoiceScreen";
import { loadStoredLocale, saveStoredLocale } from "./lib/scientificHelpers";
import type { AppRoute } from "./types/v2";

const VALID_ROUTES: AppRoute[] = [
  "/",
  "/playground",
  "/stories",
  "/stories/transfer",
  "/lab",
  "/showcase",
  "/voice",
  "/languages",
  "/research",
  "/demo",
];

const ROUTE_TITLES: Record<AppRoute, string> = {
  "/": "Viveka AI — Intelligence with judgment.",
  "/playground": "Playground — Viveka AI",
  "/stories": "Playable Stories — Viveka AI",
  "/stories/transfer": "The ₹10,000 Misunderstanding — Viveka AI",
  "/lab": "Interactive Lab — Viveka AI",
  "/showcase": "3D Showcase — Viveka AI",
  "/voice": "Viveka Voice — Viveka AI",
  "/languages": "Language Explorer — Viveka AI",
  "/research": "Research & Evidence — Viveka AI",
  "/demo": "Guided Judge Demo — Viveka AI",
};

function parseRoute(pathname: string): AppRoute {
  const clean = pathname.replace(/\/+$/, "") || "/";
  return VALID_ROUTES.includes(clean as AppRoute) ? (clean as AppRoute) : "/";
}

export default function App() {
  const [route, setRoute] = useState<AppRoute>(() => parseRoute(window.location.pathname));
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    window.localStorage?.getItem("viveka_theme") === "dark" ? "dark" : "light",
  );
  const [uiLocale, setUiLocale] = useState<string>(() => loadStoredLocale(window.localStorage));
  const [liveAccessToken, setLiveAccessToken] = useState("");
  const [posterOpen, setPosterOpen] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      window.localStorage.setItem("viveka_theme", theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    document.title = ROUTE_TITLES[route];
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [route]);

  useEffect(() => {
    document.documentElement.lang = uiLocale.split("-")[0] || "en";
    saveStoredLocale(uiLocale, window.localStorage);
  }, [uiLocale]);

  useEffect(() => {
    const onPop = () => setRoute(parseRoute(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const navigate = useCallback(
    (next: AppRoute) => {
      if (next !== route) {
        window.history.pushState({}, "", next);
        setRoute(next);
      }
    },
    [route],
  );

  const isImmersive = route === "/stories/transfer" || route === "/demo";

  return (
    <AppShell
      route={route}
      theme={theme}
      uiLocale={uiLocale}
      immersive={isImmersive}
      onNavigate={navigate}
      onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
      onChangeLocale={setUiLocale}
    >
      <ErrorBoundary onHome={() => navigate("/")}>
        {route === "/" && (
          <HomeScreen
            uiLocale={uiLocale}
            onChangeLocale={setUiLocale}
            onNavigate={navigate}
            onOpenPoster={() => setPosterOpen(true)}
          />
        )}
        {route === "/playground" && (
          <PlaygroundScreen
            uiLocale={uiLocale}
            onNavigate={navigate}
            liveAccessToken={liveAccessToken}
            onChangeLiveAccessToken={setLiveAccessToken}
          />
        )}
        {route === "/stories" && <StoriesLibraryScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/stories/transfer" && <FlagshipStoryScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/lab" && <LabScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/showcase" && <ShowcaseScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/voice" && (
          <VoiceScreen
            uiLocale={uiLocale}
            onNavigate={navigate}
            liveAccessToken={liveAccessToken}
            onChangeLiveAccessToken={setLiveAccessToken}
          />
        )}
        {route === "/languages" && <LanguagesScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/research" && <ResearchScreen uiLocale={uiLocale} onNavigate={navigate} />}
        {route === "/demo" && <GuidedDemoScreen uiLocale={uiLocale} onNavigate={navigate} />}
      </ErrorBoundary>

      <DemoPosterModal
        open={posterOpen}
        onClose={() => setPosterOpen(false)}
        onStartGuidedDemo={() => navigate("/demo")}
      />
    </AppShell>
  );
}
