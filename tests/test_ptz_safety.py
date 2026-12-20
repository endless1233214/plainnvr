import threading
import unittest

from app.ptz_safety import PtzSafety


class Timer:
    def __init__(self, delay, callback, args):
        self.delay, self.callback, self.args = delay, callback, args
        self.cancelled = False

    def start(self):
        pass

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.callback(*self.args)


class PtzSafetyTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.timers = []
        self.calls = []
        self.camera = {"id": "one", "ptz_enabled": True, "ptz_type": "onvif"}
        self.safety = PtzSafety(clock=lambda: self.now, timer=self.timer)

    def timer(self, *args, **kwargs):
        timer = Timer(*args, **kwargs)
        self.timers.append(timer)
        return timer

    def dispatch(self, camera, payload, before_move=None):
        self.calls.append((camera["id"], dict(payload)))
        return {"ok": True}

    def command(self, payload, camera=None, dispatch=None):
        return self.safety.run(camera or self.camera, payload, dispatch or self.dispatch, {"left", "right"})

    def lease(self):
        return self.command({"action": "lease"})["lease"]

    def test_disconnect_expires_and_stops_captured_camera(self):
        token = self.lease()
        self.command({"action": "left", "lease": token, "sequence": 0, "duration_ms": 300})
        self.camera["id"] = "two"
        self.timers[-1].fire()
        self.assertEqual(self.calls[-1], ("one", {"action": "stop"}))
        self.assertEqual(self.timers[-1].delay, 0.3)

    def test_stop_before_delayed_move_tombstones_token(self):
        token = self.lease()
        self.command({"action": "stop", "lease": token})
        with self.assertRaises(ValueError):
            self.command({"action": "left", "lease": token, "sequence": 0})
        self.assertEqual([p["action"] for _, p in self.calls], ["stop"])

    def test_duplicate_and_reordered_moves_do_not_reach_camera(self):
        token = self.lease()
        self.command({"action": "left", "lease": token, "sequence": 2})
        for sequence in (2, 1, True):
            with self.assertRaises(ValueError):
                self.command({"action": "right", "lease": token, "sequence": sequence})
        self.assertEqual(len(self.calls), 1)

    def test_restart_and_expired_lease_reject_delayed_commands(self):
        token = self.lease()
        self.now = 2
        with self.assertRaises(ValueError):
            self.command({"action": "left", "lease": token, "sequence": 0})
        self.safety = PtzSafety(clock=lambda: self.now, timer=self.timer)
        with self.assertRaises(ValueError):
            self.command({"action": "left", "lease": token, "sequence": 1})
        self.assertFalse(self.calls)

    def test_stale_stop_does_not_cancel_new_gesture(self):
        old = self.lease()
        self.command({"action": "stop", "lease": old})
        token = self.lease()
        self.assertTrue(self.command({"action": "stop", "lease": old})["stale"])
        self.command({"action": "left", "lease": token, "sequence": 0})

    def test_old_expiry_cannot_stop_renewed_movement(self):
        token = self.lease()
        self.command({"action": "left", "lease": token, "sequence": 0})
        first = self.timers[-1]
        self.command({"action": "left", "lease": token, "sequence": 1})
        first.fire()  # Simulate a cancelled callback already waiting on I/O.
        self.assertEqual(len(self.calls), 2)
        self.timers[-1].fire()
        self.assertEqual(self.calls[-1][1]["action"], "stop")

    def test_stop_failures_latch_movement_hold_until_explicit_stop_succeeds(self):
        def failed(camera, payload, before_move=None):
            self.dispatch(camera, payload)
            if payload["action"] == "stop":
                raise RuntimeError("offline")
            return {"ok": True}
        self.command({"action": "left"}, dispatch=failed)
        self.timers[-1].fire()
        self.assertEqual(sum(p["action"] == "stop" for _, p in self.calls), 3)
        with self.assertRaisesRegex(RuntimeError, "held"):
            self.command({"action": "left"})
        self.command({"action": "stop"})
        self.command({"action": "left"})

    def test_uncertain_move_delivery_triggers_stop_without_move_retry(self):
        def uncertain(camera, payload, before_move=None):
            self.dispatch(camera, payload)
            if payload["action"] != "stop":
                raise RuntimeError("response lost")
            return {"ok": True}
        with self.assertRaises(RuntimeError):
            self.command({"action": "left"}, dispatch=uncertain)
        self.assertEqual([p["action"] for _, p in self.calls], ["left", "stop"])

    def test_pending_control_remains_visible_during_automatic_stop(self):
        def checking(camera, payload, before_move=None):
            if payload["action"] == "stop":
                self.assertTrue(self.safety.has_pending_control(camera["id"]))
            return self.dispatch(camera, payload)
        self.command({"action": "left"}, dispatch=checking)
        self.timers[-1].fire()
        self.assertFalse(self.safety.has_pending_control(self.camera["id"]))

    def test_pending_control_remains_visible_during_uncertain_delivery_stop(self):
        def uncertain(camera, payload, before_move=None):
            if payload["action"] != "stop":
                raise RuntimeError("response lost")
            self.assertTrue(self.safety.has_pending_control(camera["id"]))
            return self.dispatch(camera, payload)
        with self.assertRaisesRegex(RuntimeError, "response lost"):
            self.command({"action": "left"}, dispatch=uncertain)
        self.assertFalse(self.safety.has_pending_control(self.camera["id"]))

    def test_stop_invalidates_queued_work_while_move_response_is_delayed(self):
        entered, release, stopped = threading.Event(), threading.Event(), threading.Event()
        token = self.lease()
        def delayed(camera, payload, before_move=None):
            self.dispatch(camera, payload)
            if payload["action"] == "left":
                entered.set()
                self.assertTrue(release.wait(2))
            return {"ok": True}
        mover = threading.Thread(target=lambda: self.command(
            {"action": "left", "lease": token, "sequence": 0}, dispatch=delayed))
        def stop():
            self.command({"action": "stop", "lease": token})
            stopped.set()
        mover.start()
        self.assertTrue(entered.wait(2))
        stopper = threading.Thread(target=stop)
        stopper.start()
        # Wait for invalidation without relying on a scheduling sleep.
        with self.safety._lock:
            pass
        release.set()
        mover.join(2)
        stopper.join(2)
        self.assertTrue(stopped.is_set())
        with self.assertRaises(ValueError):
            self.command({"action": "right", "lease": token, "sequence": 1})
        self.assertEqual([p["action"] for _, p in self.calls], ["left", "stop"])

    def test_legacy_taps_remain_bounded_and_do_not_require_lease(self):
        self.command({"action": "left", "duration_ms": 300})
        self.assertEqual(self.calls[-1][1]["duration_ms"], 300)
        self.timers[-1].fire()
        self.assertEqual(self.calls[-1][1]["action"], "stop")

    def test_invalid_duration_does_not_cancel_existing_expiry(self):
        self.command({"action": "left"})
        timer = self.timers[-1]
        with self.assertRaises(ValueError):
            self.command({"action": "left", "duration_ms": "invalid"})
        self.assertFalse(timer.cancelled)
        timer.fire()
        self.assertEqual(self.calls[-1][1]["action"], "stop")

    def test_new_lease_or_destination_cannot_cancel_legacy_expiry(self):
        for action in ("lease", "home", "preset"):
            with self.subTest(action=action):
                self.command({"action": "left", "continuous": True})
                timer = self.timers[-1]
                with self.assertRaisesRegex(ValueError, "still stopping"):
                    self.command({"action": action})
                self.assertFalse(timer.cancelled)
                timer.fire()
                self.assertEqual(self.calls[-1][1]["action"], "stop")
        self.assertEqual([p["action"] for _, p in self.calls], ["left", "stop"] * 3)

    def test_disabled_camera_still_stops_previously_captured_motion(self):
        self.command({"action": "left"})
        captured = []
        def stop(camera, payload, before_move=None):
            captured.append(camera)
            return self.dispatch(camera, payload)
        self.command({"action": "stop"}, {**self.camera, "ptz_enabled": False}, stop)
        self.assertTrue(captured[0]["ptz_enabled"])
        self.assertEqual(self.calls[-1][1]["action"], "stop")

    def test_legacy_iphone_continuous_is_capped_without_creating_a_lease(self):
        self.command({"action": "left", "continuous": True, "duration_ms": 60000})
        self.assertEqual(self.calls[-1][1]["duration_ms"], 300)
        self.assertEqual(self.timers[-1].delay, 0.3)
        self.assertIsNone(self.safety._cameras["one"].token)
        self.timers[-1].fire()
        self.command({"action": "right", "continuous": True})
        self.timers[-1].fire()
        self.assertEqual([p["action"] for _, p in self.calls], ["left", "stop", "right", "stop"])

    def test_duplicate_legacy_requests_do_not_extend_the_active_pulse(self):
        self.command({"action": "left", "continuous": True})
        timer = self.timers[-1]
        for now in (0.1, 0.31):
            self.now = now
            with self.assertRaisesRegex(ValueError, "still stopping"):
                self.command({"action": "right", "continuous": True})
        self.assertFalse(timer.cancelled)
        self.assertEqual(len(self.calls), 1)
        timer.fire()
        self.assertEqual(self.calls[-1][1]["action"], "stop")

    def test_renewal_cannot_extend_expired_movement_before_timer_gets_cpu(self):
        token = self.lease()
        self.command({"action": "left", "lease": token, "sequence": 0, "duration_ms": 300})
        self.now = 0.301
        with self.assertRaises(ValueError):
            self.command({"action": "left", "lease": token, "sequence": 1})
        self.assertEqual(len(self.calls), 1)

    def test_camera_configuration_changes_do_not_retarget_a_lease(self):
        self.camera["ptz_url"] = "http://first.invalid/ptz"
        token = self.lease()
        changed = {**self.camera, "ptz_url": "http://second.invalid/ptz"}
        endpoints = []
        def endpoint(camera, payload, before_move=None):
            endpoints.append(camera["ptz_url"])
            return {"ok": True}
        self.command({"action": "left", "lease": token, "sequence": 0}, changed, endpoint)
        self.command({"action": "stop", "lease": token}, changed, endpoint)
        self.assertEqual(endpoints, ["http://first.invalid/ptz"] * 2)

    def test_graceful_shutdown_stops_active_cameras_and_refuses_new_motion(self):
        self.command({"action": "left"})
        self.safety.shutdown(self.dispatch, {"left", "right"})
        self.assertEqual(self.calls[-1][1]["action"], "stop")
        with self.assertRaisesRegex(RuntimeError, "shutdown"):
            self.command({"action": "left"})

    def test_failed_expiry_is_not_reported_as_successful_stale_stop(self):
        token = self.lease()
        def failed(camera, payload, before_move=None):
            if payload["action"] == "stop":
                raise RuntimeError("offline")
            return {"ok": True}
        self.command({"action": "left", "lease": token, "sequence": 0}, dispatch=failed)
        with self.assertLogs(level="WARNING"):
            self.timers[-1].fire()
        with self.assertRaisesRegex(RuntimeError, "Previous PTZ Stop failed"):
            self.command({"action": "stop", "lease": token})

    def test_slow_preflight_cannot_send_a_move_after_its_deadline(self):
        def slow_preflight(camera, payload, before_move=None):
            if before_move:
                self.now = 0.4
                before_move()
            return self.dispatch(camera, payload)
        with self.assertRaisesRegex(ValueError, "expired before dispatch"):
            self.command({"action": "left", "duration_ms": 300}, dispatch=slow_preflight)
        self.assertEqual([p["action"] for _, p in self.calls], ["stop"])


if __name__ == "__main__":
    unittest.main()
