// Run with PLAYWRIGHT_CORE_PATH pointing at a local playwright-core install.
// This serves the shipped HTML, CSS, and UI controller with synthetic camera state.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const playwright = require(process.env.PLAYWRIGHT_CORE_PATH || "playwright-core");
const root = path.join(__dirname, "..", "static");
const executablePath = process.env.BROWSER_PATH || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";

const fixture = `
window.state = { cameras: [], recorders: {}, relays: {}, go2rtc: {running: true},
  events: [], disk: {}, liveActive: false, liveCameraId: "" };
window.metrics = { starts: 0, stops: 0, connects: 0, disconnects: 0 };
class FixturePlayer extends HTMLElement {
  connectedCallback() { metrics.connects++; }
  disconnectedCallback() { metrics.disconnects++; if (this.active) this.stop(); }
  start(stream) { if (this.active) this.stop(); this.active = true; this.hidden = false;
    this.stream = stream; metrics.starts++;
    this.socket = new WebSocket("ws://plainnvr.invalid/go2rtc/api/ws?src=" + encodeURIComponent(stream)); }
  stop() { if (this.active) metrics.stops++; this.active = false; this.hidden = true;
    this.socket?.close(); this.socket = null; }
}
customElements.define("plainnvr-live-player", FixturePlayer);
function escapeHtml(value) { return String(value).replaceAll("<", "&lt;"); }
function formatBytes(value) { return String(value); }
function formatTime(value) { return String(value); }
function applyMediaViewTransform() {}
function maskRtspUrl() {}
function editCamera() {}
function startLive() {
  const selected = document.getElementById("liveCamera").value;
  const camera = state.cameras.find((item) => item.id === selected);
  if (!camera) return stopLive();
  const player = document.getElementById("go2rtcLive");
  if (state.liveActive) player.stop();
  state.liveCameraId = selected;
  state.liveActive = true;
  player.start(state.relays[selected].stream);
}
function stopLive() {
  state.liveActive = false;
  document.getElementById("go2rtcLive").stop();
}
`;

async function snapshot(page) {
  return page.evaluate(() => {
    const wall = document.getElementById("liveWall");
    const tiles = [...wall.querySelectorAll(".wall-tile")];
    return {
      ids: tiles.map((tile) => tile.dataset.cameraId || ""),
      empty: wall.querySelectorAll(".wall-empty").length,
      columns: getComputedStyle(wall).gridTemplateColumns.split(" ").length,
      positions: tiles.map((tile) => {
        const rect = tile.getBoundingClientRect();
        return [Math.round(rect.x), Math.round(rect.y), Math.round(rect.width), Math.round(rect.height)];
      }),
      active: document.querySelectorAll("plainnvr-live-player").length &&
        [...document.querySelectorAll("plainnvr-live-player")].filter((player) => player.active).length,
      metrics: { ...window.metrics },
      focusHidden: document.getElementById("focusPanel").hidden,
      wallHidden: document.getElementById("liveWallPanel").hidden,
    };
  });
}

async function main() {
  const browser = await playwright.chromium.launch({ executablePath, headless: true,
    args: ["--no-sandbox", "--disable-gpu"] });
  try {
    const page = await browser.newPage({ viewport: { width: 1800, height: 1100 } });
    const sockets = { active: 0, opened: 0, closed: 0 };
    await page.routeWebSocket("**/go2rtc/api/ws?src=*", (socket) => {
      sockets.active++;
      sockets.opened++;
      socket.onClose(() => { sockets.active--; sockets.closed++; });
    });
    async function expectSockets(expected) {
      for (let attempt = 0; attempt < 30 && sockets.active !== expected; attempt++) {
        await page.waitForTimeout(20);
      }
      assert.equal(sockets.active, expected, "active browser WebSocket consumers");
    }
    await page.route("**/*", async (route) => {
      const name = new URL(route.request().url()).pathname;
      if (name === "/") return route.fulfill({ contentType: "text/html", body: fs.readFileSync(path.join(root, "index.html")) });
      if (name === "/styles.css") return route.fulfill({ contentType: "text/css", body: fs.readFileSync(path.join(root, "styles.css")) });
      if (name === "/ui.js") return route.fulfill({ contentType: "application/javascript", body: fs.readFileSync(path.join(root, "ui.js")) });
      if (name === "/app.js") return route.fulfill({ contentType: "application/javascript", body: fixture });
      if (name === "/go2rtc-player.js") return route.fulfill({ contentType: "application/javascript", body: "" });
      return route.fulfill({ status: 404, body: "" });
    });
    await page.goto("http://plainnvr.invalid/");
    await page.evaluate(() => { document.getElementById("wallLayout").value = "auto";
      plainNvrUi.navigate("live"); });
    let view = await snapshot(page);
    assert.deepEqual(view.ids, []);
    assert.equal(view.empty, 1);
    assert.equal(view.active, 0);
    await expectSockets(0);

    for (const count of [1, 2, 4, 6, 9]) {
      await page.evaluate((count) => {
        state.cameras = Array.from({ length: count }, (_, index) => ({
          id: `camera-${index + 1}`, name: `Camera ${index + 1}`, enabled: true,
          segment_seconds: 60, retention_days: 7,
        }));
        state.relays = Object.fromEntries(state.cameras.map((camera) =>
          [camera.id, { stream: camera.id, running: true, available: true, backend: "go2rtc" }]));
        localStorage.removeItem("plainnvr-live-wall-cameras");
        document.getElementById("liveCamera").innerHTML = state.cameras.map((camera) =>
          `<option value="${camera.id}">${camera.name}</option>`).join("");
        plainNvrUi.render();
      }, count);
      view = await snapshot(page);
      assert.equal(view.ids.length, count, `Auto tile count for ${count}`);
      assert.equal(new Set(view.ids).size, count, "Auto has no duplicates");
      assert.equal(view.empty, 0, "initial loading tile removed");
      assert.equal(view.active, count, "one live player per selected camera");
      await expectSockets(count);
      assert.equal(view.columns, count <= 1 ? 1 : count <= 4 ? 2 : 3);
      assert.equal(new Set(view.positions.map((position) => position[1])).size,
        Math.ceil(count / view.columns), "Auto has only occupied rows");
      if (count >= 2) {
        assert.equal(view.positions[0][1], view.positions[1][1], "first row aligned");
        assert.ok(view.positions[0][0] < view.positions[1][0], "cameras side by side");
      }
      for (const [, , width, height] of view.positions) {
        assert.ok(Math.abs(width / height - 16 / 9) < 0.05, "video aspect ratio");
      }
    }

    const beforeRefresh = await snapshot(page);
    await page.evaluate(() => { window.fixturePicker =
      document.querySelector('select[aria-label="Camera for position 1"]'); });
    await page.evaluate(() => { state.recorders["camera-1"] = { running: true }; plainNvrUi.render(); });
    view = await snapshot(page);
    assert.deepEqual(view.metrics, beforeRefresh.metrics, "status refresh retains player DOM and connections");
    assert.equal(await page.evaluate(() => window.fixturePicker ===
      document.querySelector('select[aria-label="Camera for position 1"]')), true,
      "status refresh preserves an open camera picker");
    await expectSockets(9);

    await page.locator('.camera-picker summary').click();
    await page.locator('select[aria-label="Camera for position 1"]').selectOption("camera-3");
    view = await snapshot(page);
    assert.equal(view.ids.length, 8, "duplicate selection does not leave an empty Auto row");
    assert.equal(new Set(view.ids).size, 8, "duplicate selection creates no second player");
    assert.equal(view.ids[0], "camera-3", "selected camera stays in chosen position");
    assert.equal(view.active, 8);
    await expectSockets(8);
    await page.evaluate(() => { localStorage.removeItem("plainnvr-live-wall-cameras"); plainNvrUi.render(); });
    view = await snapshot(page);
    assert.equal(view.ids.length, 9);
    await expectSockets(9);
    await page.locator('.camera-picker summary').click();

    await page.locator('.wall-tile[data-camera-id="camera-3"] [data-focus]').click();
    view = await snapshot(page);
    assert.equal(view.active, 1, "Focus has exactly one consumer");
    assert.equal(view.focusHidden, false);
    assert.equal(view.wallHidden, true);
    await expectSockets(1);
    const beforeFocusRefresh = view.metrics;
    await page.evaluate(() => plainNvrUi.render());
    view = await snapshot(page);
    assert.deepEqual(view.metrics, beforeFocusRefresh, "refresh does not restart suspended wall");
    await expectSockets(1);

    for (let pass = 0; pass < 3; pass++) {
      await page.locator("#backToCameras").click();
      view = await snapshot(page);
      assert.equal(view.active, 9, "Back restores wall selection");
      assert.equal(view.focusHidden, true);
      await expectSockets(9);
      await page.locator('.wall-tile[data-camera-id="camera-3"] [data-focus]').click();
      view = await snapshot(page);
      assert.equal(view.active, 1, "repeated Focus remains exclusive");
      await expectSockets(1);
    }
    await page.locator("#backToCameras").click();
    await page.locator("#wallLayout").selectOption("4");
    view = await snapshot(page);
    assert.equal(view.ids.length, 4);
    assert.equal(view.active, 4);
    await expectSockets(4);
    await page.locator("#wallLayout").selectOption("auto");
    view = await snapshot(page);
    assert.equal(view.ids.length, 9);
    await expectSockets(9);
    await page.setViewportSize({ width: 700, height: 1100 });
    view = await snapshot(page);
    assert.equal(view.columns, 1, "mobile responsive wall");

    console.log("PASS: browser wall 0/1/2/4/6/9, layout, refresh, Focus/Back, connection counts, responsive geometry");
  } finally {
    await browser.close();
  }
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
