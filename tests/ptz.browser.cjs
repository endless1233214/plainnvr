// Disposable browser, intercepted requests only. No camera or appliance network.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");
const root = path.join(__dirname, "..", "static");

async function main() {
  const browser = await chromium.launch({ headless: true,
    executablePath: process.env.BROWSER_PATH || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" });
  const calls = [], errors = [];
  let releaseMove = null, delayMove = false, token = 0;
  let failNextStop = false;
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("**/*", async (route) => {
      const name = new URL(route.request().url()).pathname;
      const match = name.match(/^\/api\/cameras\/([^/]+)\/ptz$/);
      if (match) {
        const body = route.request().postDataJSON();
        calls.push({ camera: match[1], ...body });
        if (body.action === "stop" && failNextStop) {
          failNextStop = false;
          return route.fulfill({ status: 503, json: { error: "Synthetic Stop failure" } });
        }
        if (body.action === "left" && delayMove) {
          delayMove = false;
          await new Promise((resolve) => { releaseMove = resolve; });
        }
        return route.fulfill({ json: body.action === "lease" ? { lease: `lease-${++token}` } : { ok: true } });
      }
      if (name === "/api/status") return route.fulfill({ json: {
        cameras: ["one", "two"].map((id) => ({ id, name: id, ptz_enabled: true,
          ptz_type: "onvif", ptz_speed: 0.5, ptz_features: ["pt", "zoom"],
          enabled: false, segment_seconds: 60, retention_days: 7 })),
        recorders: {}, relays: {}, events: [], settings: {}, users: [], disk: {},
      } });
      if (name.startsWith("/api/")) return route.fulfill({ json: { coverage: {} } });
      const asset = name === "/" ? "index.html" : name.slice(1);
      if (["index.html", "styles.css", "ptz-control.js", "app.js", "ui.js"].includes(asset)) {
        return route.fulfill({ body: fs.readFileSync(path.join(root, asset)),
          contentType: asset.endsWith(".js") ? "application/javascript" : asset.endsWith(".css") ? "text/css" : "text/html" });
      }
      return route.fulfill({ body: "", contentType: "application/javascript" });
    });
    await page.goto("http://plainnvr.invalid/");
    await page.waitForFunction(() => document.querySelectorAll("#liveCamera option").length === 2);
    async function show() {
      await page.evaluate(() => {
        plainNvrUi.navigate("live");
        document.getElementById("focusPanel").hidden = false;
        document.getElementById("liveWallPanel").hidden = true;
      });
    }
    const left = page.locator('[data-ptz="left"]');
    async function waitCall(action, from) {
      for (let n = 0; n < 100; n++) {
        if (calls.slice(from).some((x) => x.action === action)) return;
        await new Promise((resolve) => setTimeout(resolve, 10));
      }
      assert.fail(`Missing ${action}: ${JSON.stringify({ calls: calls.slice(from), errors,
        state: await page.evaluate(() => ({ active: ptzHold.active,
          button: { ...document.querySelector('[data-ptz="left"]').dataset },
          message: document.getElementById("ptzState").textContent })) })}`);
    }
    async function down() {
      await show();
      await left.hover();
      await page.mouse.down();
    }
    // A normal short click sends only finite movement and an explicit Stop.
    let from = calls.length;
    await down();
    await waitCall("left", from);
    await page.mouse.up();
    await waitCall("stop", from);
    assert.ok(calls.slice(from).filter((x) => x.action === "left").every((x) => x.duration_ms === 300));

    // Stop is observable before the unresolved movement HTTP response.
    from = calls.length;
    delayMove = true;
    await down();
    await waitCall("left", from);
    await page.mouse.up();
    await waitCall("stop", from);
    assert.ok(releaseMove);
    releaseMove();
    releaseMove = null;

    // A hold renews finite movement, then release ends renewal.
    from = calls.length;
    await down();
    for (let n = 0; n < 100 && calls.slice(from).filter((x) => x.action === "left").length < 3; n++) {
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    assert.ok(calls.slice(from).filter((x) => x.action === "left").length >= 3);
    await page.mouse.up();
    await waitCall("stop", from);

    for (const reason of ["pointercancel", "lostpointercapture", "blur", "pagehide", "hidden", "navigation", "switch"]) {
      from = calls.length;
      await down();
      await waitCall("left", from);
      await page.evaluate((reason) => {
        const button = document.querySelector('[data-ptz="left"]');
        if (reason === "pointercancel" || reason === "lostpointercapture") button.dispatchEvent(new PointerEvent(reason, { pointerId: 1 }));
        if (reason === "blur" || reason === "pagehide") window.dispatchEvent(new Event(reason));
        if (reason === "hidden") {
          Object.defineProperty(document, "hidden", { configurable: true, value: true });
          document.dispatchEvent(new Event("visibilitychange"));
          delete document.hidden;
        }
        if (reason === "navigation") plainNvrUi.navigate("settings");
        if (reason === "switch") {
          const select = document.getElementById("liveCamera");
          select.value = "two";
          select.dispatchEvent(new Event("change"));
        }
      }, reason);
      await waitCall("stop", from);
      assert.equal(calls.slice(from).find((x) => x.action === "stop").camera, "one", reason);
      await page.mouse.up();
    }
    // Explicit retry Stop must reach the motor even with digital zoom selected.
    from = calls.length;
    await show();
    await page.evaluate(() => {
      state.cameras.find((camera) => camera.id === "two").ptz_zoom_mode = "digital";
      renderPtzPanel();
    });
    await page.locator('[data-ptz="stop"]').click();
    await waitCall("stop", from);
    assert.equal(calls.slice(from).find((x) => x.action === "stop").camera, "two");
    // Failed Stop recovery keeps the original target after changing selection.
    from = calls.length;
    await down();
    await waitCall("left", from);
    failNextStop = true;
    await page.evaluate(() => {
      const select = document.getElementById("liveCamera");
      select.value = "one";
      select.dispatchEvent(new Event("change"));
    });
    await page.mouse.up();
    const retry = page.getByRole("button", { name: "Retry Stop: two", exact: true });
    await retry.waitFor({ state: "visible" });
    from = calls.length;
    await retry.click();
    await waitCall("stop", from);
    assert.deepEqual(calls.slice(from).find((x) => x.action === "stop"), { camera: "two", action: "stop" });
    await page.waitForFunction(() => document.getElementById("ptzStopFailures").hidden);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ result: "PASS", browser: browser.version(), cases: 12,
      movementCommands: calls.filter((x) => x.action === "left").length,
      stopCommands: calls.filter((x) => x.action === "stop").length }));
  } finally {
    releaseMove?.();
    await browser.close();
  }
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
