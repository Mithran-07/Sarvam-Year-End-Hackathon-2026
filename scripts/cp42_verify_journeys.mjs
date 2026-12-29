#!/usr/bin/env node
/**
 * CP42 End-to-End Browser Verification via local headless Google Chrome CDP.
 * Exercises real user interactions for D01–D09, zero external network requests,
 * console errors, and responsive overflow checks at 1440, 1280, 768, and 390px.
 */
import { spawn } from "node:child_process";
import assert from "node:assert/strict";

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:8790";
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const RPORT = 19249;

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

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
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
      "--user-data-dir=/tmp/cp42_chrome_profile",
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
        if (u.startsWith("http") && !u.startsWith(BASE_URL)) {
          externalRequests.push(u);
        }
      }
    });

    const send = (method, params = {}) =>
      new Promise((resolve, reject) => {
        const id = ++seq;
        pending.set(id, { resolve, reject });
        ws.send(JSON.stringify({ id, method, params }));
      });

    const evalJs = async (expression) => {
      const res = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
      if (res.exceptionDetails) {
        throw new Error(`JS error: ${JSON.stringify(res.exceptionDetails)}`);
      }
      return res.result?.value;
    };

    const goto = async (route, width = 1440, height = 900) => {
      await send("Emulation.setDeviceMetricsOverride", {
        width,
        height,
        deviceScaleFactor: 1,
        mobile: width <= 500,
      });
      await send("Page.navigate", { url: `${BASE_URL}${route}` });
      await sleep(700);
      await evalJs("document.fonts.ready");
    };

    await send("Page.enable");
    await send("Runtime.enable");
    await send("Network.enable");

    const results = [];

    // D02: Locale persistence across refresh
    await goto("/");
    await evalJs(`localStorage.setItem('viveka_ui_locale', 'kn-IN');`);
    await send("Page.reload", { ignoreCache: true });
    await sleep(700);
    const homeAfterReload = await evalJs(`({
      lang: document.documentElement.lang,
      stored: localStorage.getItem('viveka_ui_locale'),
      bodySample: document.body.innerText.slice(0, 300),
    })`);
    assert.equal(homeAfterReload.lang, "kn", "Expected html lang=kn after reload");
    assert.equal(homeAfterReload.stored, "kn-IN", "Expected persisted kn-IN locale");
    assert.match(homeAfterReload.bodySample, /[\u0C80-\u0CFF]/, "Expected Kannada script rendered after reload");
    results.push("PASS D02: Locale kn-IN persists across hard refresh");

    // D01: Kannada UI -> Playground input matches Kannada script and kn-IN selector
    await goto("/playground");
    const pgKn = await evalJs(`({
      locale: document.querySelector('select')?.value,
      text: document.querySelector('#playground-input')?.value,
      heading: document.querySelector('h1')?.innerText,
    })`);
    assert.equal(pgKn.locale, "kn-IN", "Expected Kannada input locale selected");
    assert.match(pgKn.text, /[\u0C80-\u0CFF]/, "Expected Kannada prefilled text");
    assert.doesNotMatch(pgKn.text, /[\u0B80-\u0BFF]/, "Must NOT contain Tamil text when Kannada selected");
    assert.match(pgKn.heading, /[\u0C80-\u0CFF]/, "Expected Kannada Playground heading");
    results.push("PASS D01: Kannada UI produces Kannada prefilled Playground input & kn-IN selector");

    // D03: Verify TA, HI, EN also translate cleanly on Home & Playground
    for (const [code, regex] of [
      ["ta-IN", /[\u0B80-\u0BFF]/],
      ["hi-IN", /[\u0900-\u097F]/],
      ["en-US", /What would you like to check/],
    ]) {
      await evalJs(`localStorage.setItem('viveka_ui_locale', '${code}');`);
      await goto("/playground");
      const snap = await evalJs(`({
        lang: document.documentElement.lang,
        locale: document.querySelector('select')?.value,
        text: document.querySelector('#playground-input')?.value,
        h1: document.querySelector('h1')?.innerText,
      })`);
      assert.equal(snap.locale, code, `Expected input locale ${code}`);
      assert.match(snap.h1, regex, `Expected localized heading for ${code}`);
      assert.match(snap.text, code === "en-US" ? /[A-Za-z]/ : regex, `Expected matching input text for ${code}`);
    }
    results.push("PASS D03: EN, TA, HI, KN localized headings & synced Playground defaults verified");

    // Reset to English for remaining scientific/playback assertions
    await evalJs(`localStorage.setItem('viveka_ui_locale', 'en-US');`);

    // D04: Real-time 1x story playback clock (~5 real seconds should show 00:04..00:06, NOT 00:50!)
    await goto("/stories/transfer");
    await sleep(500);
    const clockStart = await evalJs(`document.querySelector('[data-testid="story-clock"]')?.innerText`);
    assert.equal(clockStart, "00:00 / 02:30", `Expected clock 00:00 / 02:30 at start, got ${clockStart}`);
    await evalJs(`
      const btn = Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'Play');
      if (!btn) throw new Error('Play button not found');
      btn.click();
    `);
    await sleep(4500);
    const clockAfter4s = await evalJs(`document.querySelector('[data-testid="story-clock"]')?.innerText`);
    const match = clockAfter4s?.match(/^00:(\d{2}) \/ 02:30$/);
    assert.ok(match, `Unexpected clock format: ${clockAfter4s}`);
    const secNum = Number(match[1]);
    assert.ok(secNum >= 2 && secNum <= 7, `Expected ~4s real elapsed at 1x speed, got ${secNum}s (${clockAfter4s})`);
    results.push(`PASS D04: Story clock at 1x advances in real time (4.5s wait -> ${clockAfter4s})`);

    // D04 extra: Pause, jump to chapter 05, choose Accept, verify dedicated outcome view & Compare endings
    await evalJs(`
      Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'Pause')?.click();
    `);
    await sleep(300);
    await evalJs(`
      Array.from(document.querySelectorAll('[role="tab"]'))[4]?.click();
    `);
    await sleep(700);
    const scene5Heading = await evalJs(`document.querySelector('h1')?.innerText`);
    assert.match(scene5Heading, /What would you do/i);
    await evalJs(`
      Array.from(document.querySelectorAll('.story-decision-row'))[0]?.click();
    `);
    await sleep(500);
    const acceptOutcomeHeading = await evalJs(`document.querySelector('h1')?.innerText`);
    assert.match(acceptOutcomeHeading, /Check the recipient/i, `Expected Accept outcome view, got: ${acceptOutcomeHeading}`);
    // Test Try another path -> Clarify -> sample reply -> Try another path -> Escalate -> Restart
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Try another path'))?.click();`);
    await sleep(450);
    await evalJs(`Array.from(document.querySelectorAll('.story-decision-row'))[1]?.click();`);
    await sleep(450);
    const clarifyHeading = await evalJs(`document.querySelector('h1')?.innerText`);
    assert.match(clarifyHeading, /Ask one focused question/i);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Try another path'))?.click();`);
    await sleep(450);
    await evalJs(`Array.from(document.querySelectorAll('.story-decision-row'))[2]?.click();`);
    await sleep(450);
    const escalateHeading = await evalJs(`document.querySelector('h1')?.innerText`);
    assert.match(escalateHeading, /Hold for human review/i);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'Restart')?.click();`);
    await sleep(450);
    const clockReset = await evalJs(`document.querySelector('[data-testid="story-clock"]')?.innerText`);
    assert.equal(clockReset, "00:00 / 02:30", `Expected clock reset to 00:00 / 02:30, got ${clockReset}`);
    // Test 2x speed vs pause freeze
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === '2×')?.click();`);
    await sleep(100);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'Play')?.click();`);
    await sleep(3000);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'Pause')?.click();`);
    const clock2x = await evalJs(`document.querySelector('[data-testid="story-clock"]')?.innerText`);
    const sec2x = Number(clock2x?.match(/^00:(\d{2})/)?.[1] ?? 0);
    assert.ok(sec2x >= 4 && sec2x <= 8, `Expected ~6s elapsed at 2x over 3s real wait, got ${clock2x}`);
    await sleep(1200);
    const clockFrozen = await evalJs(`document.querySelector('[data-testid="story-clock"]')?.innerText`);
    assert.equal(clockFrozen, clock2x, `Expected paused clock to stay frozen at ${clock2x}, got ${clockFrozen}`);
    results.push(`PASS D04b/c: Chapter jump, Accept/Clarify/Escalate outcomes, Restart, 2x (${clock2x}), & Pause freeze verified`);

    // D05, D06, D07: Showcase stages 02, 03 (T=0.5/1/2), 04 (target 95%), 05
    await goto("/showcase");
    // Stage 02 Probabilities should show 91% / 6% / 2% / 1%
    await evalJs(`document.querySelectorAll('[role="tab"]')[1]?.click();`);
    await sleep(400);
    const stage2Text = await evalJs(`document.body.innerText`);
    assert.match(stage2Text, /91%/);
    assert.match(stage2Text, /6%/);
    assert.match(stage2Text, /2%/);
    assert.match(stage2Text, /1%/);
    assert.doesNotMatch(stage2Text, /70%/, "Stale 70% distribution should be gone");
    results.push("PASS D07: Showcase Stage 02 synchronized to 91/6/2/1% flagship distribution");

    // Stage 03 Calibration: T = 0.5 -> sharper, T = 1 -> unchanged, T = 2 -> softer
    await evalJs(`document.querySelectorAll('[role="tab"]')[2]?.click();`);
    await sleep(500);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'T = 0.5')?.click();`);
    await sleep(500);
    const t05Text = await evalJs(`document.querySelector('.showcase-dark-panel')?.innerText`);
    assert.match(t05Text, /sharper/i, "T = 0.5 must say sharper");
    assert.doesNotMatch(t05Text, /softer/i, "T = 0.5 must NOT say softer");
    assert.match(t05Text, /99\.5%/, "Expected ~99.5% at T=0.5");

    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'T = 1')?.click();`);
    await sleep(400);
    const t1Text = await evalJs(`document.querySelector('.showcase-dark-panel')?.innerText`);
    assert.match(t1Text, /unchanged/i, "T = 1 must say unchanged");

    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'T = 2')?.click();`);
    await sleep(400);
    const t2Text = await evalJs(`document.querySelector('.showcase-dark-panel')?.innerText`);
    assert.match(t2Text, /softer/i, "T = 2 must say softer");
    results.push("PASS D05: Showcase Calibration direction-aware for T=0.5 (sharper), T=1 (unchanged), T=2 (softer)");

    // Stage 04 Conformal: 95% target updates right-hand description (no stale 90% copy!)
    await evalJs(`document.querySelectorAll('[role="tab"]')[3]?.click();`);
    await sleep(450);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === '95%')?.click();`);
    await sleep(450);
    const confMeta = await evalJs(`document.querySelector('.showcase-meta')?.innerText`);
    assert.match(confMeta, /95%/, "Conformal description must mention 95%");
    assert.doesNotMatch(confMeta, /90%/, "Conformal description must NOT retain stale 90%");
    assert.match(confMeta, /Unavailable/i, "Must distinguish target vs Unavailable empirical coverage");
    results.push("PASS D06: Showcase Conformal description strictly binds to 95% target");

    // D08: Scientific Lab axes, legends & accessible data tables + Lab D05/D06 + Undefined (null)
    await goto("/lab");
    await sleep(500);
    assert.ok(await evalJs(`document.querySelectorAll('details summary').length >= 1`), "Expected accessible data table toggle in Lab");
    await evalJs(`document.querySelectorAll('[role="tab"]')[1]?.click();`); // Temperature
    await sleep(400);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'T = 0.5')?.click();`);
    await sleep(400);
    assert.match(await evalJs(`document.querySelector('.stage-card')?.innerText`), /sharper/i);
    await evalJs(`document.querySelectorAll('[role="tab"]')[2]?.click();`); // Conformal
    await sleep(400);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === '95%')?.click();`);
    await sleep(400);
    const labConfText = await evalJs(`document.querySelector('main')?.innerText`);
    assert.match(labConfText, /Target coverage:\s*95%/i);
    assert.doesNotMatch(labConfText, /A 90% coverage target/i);
    await evalJs(`document.querySelectorAll('[role="tab"]')[4]?.click();`); // Risk-coverage
    await sleep(500);
    await evalJs(`document.querySelector('.stage-card details summary')?.click();`);
    await sleep(200);
    const rcText = await evalJs(`document.querySelector('.stage-card')?.innerText`);
    assert.match(rcText, /Coverage/i);
    assert.match(rcText, /Risk/i);
    assert.match(rcText, /Undefined \(null\)/i, "Expected risk: null row labeled Undefined (null)");
    results.push("PASS D08/Lab: Axes, legends, accessible tables, Lab D05/D06 & Undefined (null) verified");

    // D03b: Kannada localized Voice safeguards, Lab Temperature, and Research DOI note
    await evalJs(`localStorage.setItem('viveka_ui_locale', 'kn-IN');`);
    await goto("/voice");
    await sleep(400);
    assert.match(await evalJs(`document.querySelector('main')?.innerText`), /ಸರ್ವರ್-ಸೈಡ್/);
    await goto("/lab");
    await sleep(400);
    await evalJs(`document.querySelectorAll('[role="tab"]')[1]?.click();`);
    await sleep(400);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.trim() === 'T = 0.5')?.click();`);
    await sleep(400);
    assert.match(await evalJs(`document.querySelector('.stage-card')?.innerText`), /ತೀಕ್ಷ್ಣ/);
    await evalJs(`localStorage.setItem('viveka_ui_locale', 'en-US');`);
    results.push("PASS D03b: Kannada Voice safeguards & Lab T=0.5 localized text verified");

    // D09: Research primary-source references with passive DOI links
    await goto("/research");
    await sleep(600);
    const doiLinks = await evalJs(`Array.from(document.querySelectorAll('#research-references a')).map(a => a.href)`);
    assert.ok(doiLinks.length >= 5, `Expected >=5 DOI links, got ${doiLinks.length}`);
    assert.ok(doiLinks.every((h) => h.startsWith("https://doi.org/")), "All reference links should be verified DOI URLs");
    results.push(`PASS D09: Research displays ${doiLinks.length} passive DOI primary-source links`);

    // Languages -> Voice preselection flow
    await goto("/languages");
    await sleep(500);
    await evalJs(`Array.from(document.querySelectorAll('[role="tab"]')).find(b => b.innerText.includes('Kannada'))?.click();`);
    await sleep(300);
    await evalJs(`Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Voice preview in Kannada'))?.click();`);
    await sleep(500);
    const voiceSel = await evalJs(`document.querySelector('select')?.value`);
    assert.equal(voiceSel, "kn-IN", `Expected Voice to open preselected to kn-IN, got ${voiceSel}`);
    results.push("PASS Partial-Voice: Language Explorer passes selected locale (kn-IN) into Voice preview");

    // Responsive overflow check at 1440, 1280, 768, 390px across key routes
    const routes = ["/", "/playground", "/lab", "/showcase", "/research", "/languages", "/voice"];
    const widths = [1440, 1280, 768, 390];
    const overflows = [];
    for (const r of routes) {
      for (const w of widths) {
        await goto(r, w, 900);
        const info = await evalJs(`({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })`);
        if (info.sw > info.iw + 2) {
          overflows.push(`${r} @ ${w}px: scrollWidth=${info.sw} > innerWidth=${info.iw}`);
        }
      }
    }
    assert.deepEqual(overflows, [], `Horizontal overflow detected: ${overflows.join("; ")}`);
    results.push("PASS Responsive: Zero horizontal overflow across 7 routes x 4 viewports (1440/1280/768/390px)");

    assert.equal(consoleErrors.length, 0, `Runtime console errors: ${consoleErrors.join(" | ")}`);
    assert.equal(externalRequests.length, 0, `External network requests made: ${externalRequests.join(" | ")}`);
    results.push("PASS Offline & Runtime: 0 console errors, 0 external network requests");

    console.log(results.join("\n"));
    ws.close();
  } finally {
    chrome.kill();
  }
}

main().catch((err) => {
  console.error("CP42_VERIFY_FAILED:", err);
  process.exit(1);
});
