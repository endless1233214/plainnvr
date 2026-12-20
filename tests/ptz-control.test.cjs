const test = require("node:test");
const assert = require("node:assert/strict");
const { PtzHold } = require("../static/ptz-control.js");
const deferred = () => {
  let resolve;
  const promise = new Promise((r) => { resolve = r; });
  return { promise, resolve };
};
const camera = { id: "one", ptz_speed: 0.5 };

test("release sends Stop immediately while movement response is pending", async () => {
  const move = deferred();
  const calls = [];
  const control = new PtzHold(async (id, body) => {
    calls.push({ id, ...body });
    if (body.action === "lease") return { lease: "bound" };
    if (body.action === "left") return move.promise;
    return { ok: true };
  }, assert.fail);
  const started = control.start(camera, "left");
  await Promise.resolve();
  control.cancel();
  assert.deepEqual(calls.map((x) => x.action), ["lease", "left", "stop"]);
  assert.equal(calls[1].duration_ms, 300);
  move.resolve({ ok: true });
  await started;
  assert.equal(control.active, null);
});

test("release before lease response never sends movement", async () => {
  const lease = deferred();
  const calls = [];
  const control = new PtzHold(async (id, body) => {
    calls.push({ id, ...body });
    return body.action === "lease" ? lease.promise : { ok: true };
  }, assert.fail);
  const started = control.start(camera, "left");
  control.cancel();
  lease.resolve({ lease: "bound" });
  await started;
  assert.deepEqual(calls.map((x) => x.action), ["lease", "stop"]);
});

test("selection mutation cannot redirect movement or Stop", async () => {
  const selected = { ...camera };
  const calls = [];
  let tick;
  const control = new PtzHold(async (id, body) => {
    calls.push({ id, ...body });
    return body.action === "lease" ? { lease: "bound" } : { ok: true };
  }, assert.fail, (fn) => { tick = fn; }, () => {});
  await control.start(selected, "left");
  selected.id = "two";
  tick();
  await Promise.resolve();
  control.cancel();
  assert.ok(calls.every((x) => x.id === "one"));
  assert.deepEqual(calls.filter((x) => x.action === "left").map((x) => x.sequence), [0, 1]);
});

test("failed renewal cancels and reports without automatic movement retry", async () => {
  const calls = [], errors = [];
  const control = new PtzHold(async (id, body) => {
    calls.push(body.action);
    if (body.action === "lease") return { lease: "bound" };
    if (body.action === "left") throw new Error("response lost");
    return { ok: true };
  }, (message) => errors.push(message));
  await control.start(camera, "left");
  assert.deepEqual(calls, ["lease", "left", "stop"]);
  assert.deepEqual(errors, ["response lost"]);
});

test("response latency does not add another full renewal delay", async () => {
  let now = 0, delay;
  const control = new PtzHold(async (_id, body) => {
    if (body.action === "lease") return { lease: "bound" };
    now = 200;
    return { ok: true };
  }, assert.fail, (_fn, wait) => { delay = wait; }, () => {}, () => now);
  await control.start(camera, "left");
  assert.equal(delay, 0);
  control.cancel();
});
