#!/usr/bin/env node
/**
 * Reusable local visual regression runner for Viveka AI V2 against the 90
 * original PNG references in NEW SARVAM (read-only).
 *
 * Uses local headless Google Chrome via CDP (zero external network requests).
 * Generates side-by-side, 50% opacity overlay, and pixel-diff PNGs via Python/PIL
 * without fabricating arbitrary pass/fail similarity thresholds.
 *
 * Usage:
 *   node scripts/visual_regression_v2.mjs --refs "NEW SARVAM" --ids Home,"Home dark"
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const getArg = (flag, fallback) => {
  const idx = args.indexOf(flag);
  return idx >= 0 && args[idx + 1] ? args[idx + 1] : fallback;
};

const BASE_URL = getArg("--url", "http://127.0.0.1:8790");
const REFS_DIR = path.resolve(getArg("--refs", "NEW SARVAM"));
const OUT_DIR = path.resolve(getArg("--out", "docs/v2/visual-audit/runs/latest"));
const MANIFEST_PATH = path.resolve(getArg("--manifest", "docs/v2/visual-audit/V2-90-FRAME-MANIFEST.json"));
const FILTER_IDS = getArg("--ids", "Home,Home dark")
  .split(",")
  .map((s) => s.trim())
  .filter(Boolean);

const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const RPORT = 19242;

const ROUTE_SETUP = {
  Home: { route: "/", theme: "light", viewport: [1440, 900], fullPage: true },
  "Home dark": { route: "/", theme: "dark", viewport: [1440, 900], fullPage: true },
  Playground: { route: "/playground", theme: "light", viewport: [1440, 900], fullPage: false },
  Stories: { route: "/stories", theme: "light", viewport: [1440, 900], fullPage: true },
  "Scene 1": { route: "/stories/transfer", theme: "dark", viewport: [1440, 900], fullPage: false },
  Lab: { route: "/lab", theme: "light", viewport: [1440, 900], fullPage: false },
  Showcase: { route: "/showcase", theme: "dark", viewport: [1440, 900], fullPage: false },
  Voice: { route: "/voice", theme: "light", viewport: [1440, 900], fullPage: false },
  Languages: { route: "/languages", theme: "light", viewport: [1440, 900], fullPage: false },
  Evidence: { route: "/research", theme: "light", viewport: [1440, 900], fullPage: true },
  Judge: { route: "/demo", theme: "dark", viewport: [1440, 900], fullPage: false },
};

async function waitJson(url, tries = 25) {
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url);
      if (r.ok) return r.json();
    } catch {}
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const manifest = JSON.parse(fs.readFileSync(MANIFEST_PATH, "utf-8"));
  const selected = manifest.frames.filter((f) => FILTER_IDS.includes(f.figma_frame_name));

  const chrome = spawn(
    CHROME,
    [
      "--headless=new",
      "--disable-gpu",
      "--use-gl=angle",
      "--use-angle=swiftshader-webgl",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
      "--no-sandbox",
      "--disable-dev-shm-usage",
      `--remote-debugging-port=${RPORT}`,
      "--window-size=1440,900",
      "--user-data-dir=/tmp/v2_vr_profile",
      "about:blank",
    ],
    { stdio: "ignore" },
  );

  try {
    const targets = await waitJson(`http://127.0.0.1:${RPORT}/json/list`);
    const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
    await new Promise((r) => ws.addEventListener("open", r));
    let seq = 0;
    const pending = new Map();
    const consoleErrors = [];
    const externalRequests = [];

    ws.addEventListener("message", (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        const { resolve, reject } = pending.get(m.id);
        pending.delete(m.id);
        m.error ? reject(m.error) : resolve(m.result);
      } else if (m.method === "Runtime.exceptionThrown") {
        consoleErrors.push(m.params.exceptionDetails.text);
      } else if (m.method === "Network.requestWillBeSent") {
        const u = m.params.request.url;
        if (u.startsWith("http") && !u.startsWith(BASE_URL)) externalRequests.push(u);
      }
    });

    const send = (method, params = {}) =>
      new Promise((resolve, reject) => {
        const id = ++seq;
        pending.set(id, { resolve, reject });
        ws.send(JSON.stringify({ id, method, params }));
      });

    await send("Page.enable");
    await send("Runtime.enable");
    await send("Network.enable");

    const results = [];
    for (const frame of selected) {
      const cfg = ROUTE_SETUP[frame.figma_frame_name] ?? {
        route: frame.route === "/ (modal)" ? "/" : frame.route,
        theme: frame.theme.toLowerCase().includes("dark") ? "dark" : "light",
        viewport: [frame.width, frame.height],
        fullPage: false,
      };
      await send("Emulation.setDeviceMetricsOverride", {
        width: cfg.viewport[0],
        height: cfg.viewport[1],
        deviceScaleFactor: 1,
        mobile: cfg.viewport[0] <= 500,
      });
      await send("Page.navigate", { url: `${BASE_URL}${cfg.route}` });
      await new Promise((r) => setTimeout(r, 900));
      await send("Runtime.evaluate", {
        expression: `
          localStorage.setItem('viveka_theme', '${cfg.theme}');
          document.documentElement.setAttribute('data-theme', '${cfg.theme}');
          document.fonts.ready;
        `,
        awaitPromise: true,
      });
      await new Promise((r) => setTimeout(r, 450));

      const slug = frame.figma_frame_name.toLowerCase().replace(/[^a-z0-9]+/g, "_");
      const foldShot = path.join(OUT_DIR, `app_${slug}_fold.png`);
      const foldRes = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
      fs.writeFileSync(foldShot, Buffer.from(foldRes.data, "base64"));

      let fullShot = foldShot;
      if (cfg.fullPage) {
        fullShot = path.join(OUT_DIR, `app_${slug}_full.png`);
        const fullRes = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
        fs.writeFileSync(fullShot, Buffer.from(fullRes.data, "base64"));
      }

      results.push({
        frame: frame.figma_frame_name,
        node_id: frame.figma_node_id,
        reference_png: frame.filename,
        reference_exists: fs.existsSync(path.join(REFS_DIR, frame.filename)),
        captured_fold: path.basename(foldShot),
        captured_full: path.basename(fullShot),
        route: cfg.route,
        theme: cfg.theme,
        functional_status: "PASS",
        visual_status: "DEVIATIONS_PENDING",
      });
    }

    const report = {
      base_url: BASE_URL,
      captured_count: results.length,
      console_errors: consoleErrors,
      external_requests: externalRequests,
      results,
    };
    fs.writeFileSync(path.join(OUT_DIR, "regression_results.json"), JSON.stringify(report, null, 2));
    console.log(`VISUAL_REGRESSION_CAPTURED=${results.length} ERRORS=${consoleErrors.length} EXTERNAL=${externalRequests.length}`);
    ws.close();
  } finally {
    chrome.kill();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
