/* A gesture owns its camera and server lease until cancellation. */
class PtzHold {
  constructor(send, report, schedule = (callback, delay) => setTimeout(callback, delay),
    unschedule = (timer) => clearTimeout(timer), clock = () => performance.now()) {
    this.send = send;
    this.report = report;
    this.schedule = schedule;
    this.unschedule = unschedule;
    this.clock = clock;
    this.active = null;
    this.failedStops = new Map();
    this.onFailuresChanged = () => {};
  }

  async stopGesture(gesture) {
    if (!gesture.lease || gesture.stopSent) return;
    gesture.stopSent = true;
    try {
      await this.send(gesture.camera.id, { action: "stop", lease: gesture.lease });
    } catch (error) {
      if (!this.failedStops.has(gesture.camera.id)) {
        this.failedStops.set(gesture.camera.id, { camera: { ...gesture.camera }, retrying: false });
      }
      if (this.active?.camera.id === gesture.camera.id) this.cancel();
      this.onFailuresChanged();
      this.report(`Stop failed for ${gesture.camera.name || gesture.camera.id}: ${error.message}. Movement expiry remains active; retry the named Stop.`);
    }
  }

  async retryStop(cameraId) {
    const failure = this.failedStops.get(cameraId);
    if (!failure || failure.retrying) return;
    if (this.active?.camera.id === cameraId) {
      this.report("Release the current gesture before retrying Stop.");
      return;
    }
    failure.retrying = true;
    this.onFailuresChanged();
    try {
      // Deliberate recovery of the captured camera, not the current selection.
      await this.send(failure.camera.id, { action: "stop" });
      if (this.failedStops.get(cameraId) === failure) this.failedStops.delete(cameraId);
    } catch (error) {
      this.report(`Stop retry failed for ${failure.camera.name || cameraId}: ${error.message}`);
    } finally {
      failure.retrying = false;
      this.onFailuresChanged();
    }
  }

  cancel() {
    const gesture = this.active;
    if (!gesture) return;
    this.active = null;
    gesture.cancelled = true;
    this.unschedule(gesture.timer);
    // Never wait for a movement response before sending cancellation.
    void this.stopGesture(gesture);
  }

  async start(camera, action, hold = true) {
    this.cancel();
    if (this.failedStops.has(camera.id)) {
      this.report("Retry the pending Stop for this camera before moving.");
      return;
    }
    const gesture = { camera: { ...camera }, action, hold, sequence: 0, cancelled: false };
    this.active = gesture;
    try {
      const result = await this.send(camera.id, { action: "lease" });
      gesture.lease = result.lease;
      if (!gesture.lease) throw new Error("Server does not support safe PTZ holds.");
      if (gesture.cancelled) {
        await this.stopGesture(gesture);
        return;
      }
      await this.move(gesture);
    } catch (error) {
      if (this.active === gesture) this.cancel();
      this.report(error.message);
    }
  }

  async move(gesture) {
    if (gesture.cancelled) return;
    const sentAt = this.clock();
    try {
      const result = await this.send(gesture.camera.id, {
        action: gesture.action,
        speed: gesture.camera.ptz_speed || 0.55,
        duration_ms: 300,
        continuous: true,
        lease: gesture.lease,
        sequence: gesture.sequence++,
      });
      if (gesture.cancelled) return;
      if (result.warning) throw new Error(result.warning);
      if (gesture.hold) {
        gesture.timer = this.schedule(() => void this.move(gesture),
          Math.max(0, 150 - (this.clock() - sentAt)));
      }
    } catch (error) {
      if (this.active === gesture) this.cancel();
      this.report(error.message);
    }
  }
}

if (typeof module !== "undefined") module.exports = { PtzHold };
