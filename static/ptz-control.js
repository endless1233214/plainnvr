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
  }

  async stopGesture(gesture) {
    if (!gesture.lease || gesture.stopSent) return;
    gesture.stopSent = true;
    try {
      await this.send(gesture.camera.id, { action: "stop", lease: gesture.lease });
    } catch (error) {
      this.report(`Stop failed: ${error.message}. Movement expiry remains active; retry Stop.`);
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
