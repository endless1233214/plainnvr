"""Camera-bound PTZ leases. Device timeouts remain essential on process loss."""

import logging
import secrets
import threading
import time


class _Camera:
    def __init__(self):
        self.wire = threading.Lock()
        self.token = None
        self.sequence = -1
        self.expires = 0
        self.generation = 0
        self.timer = None
        self.blocked = False
        self.pending_stop = 0
        self.camera = None


class PtzSafety:
    """Serialize camera commands, invalidate cancelled work before waiting on I/O.

    Tokens are server-issued and die on restart. A lost response is not permission
    to retry movement. Stop failure latches a hold until an explicit Stop succeeds.
    No credentials or durable client tokens are stored here.
    """

    def __init__(self, clock=time.monotonic, timer=threading.Timer):
        self._clock = clock
        self._timer = timer
        self._lock = threading.RLock()
        self._cameras = {}
        self._closed = False

    def has_pending_control(self, camera_id):
        with self._lock:
            state = self._cameras.get(camera_id)
            return bool(state and (state.token or state.timer or state.blocked or state.pending_stop))

    def shutdown(self, dispatch, move_actions, timeout=1.5):
        with self._lock:
            self._closed = True
            cameras = [state.camera for state in self._cameras.values()
                       if state.camera and (state.timer or state.token or state.blocked)]
        def stop(camera):
            try:
                self.run(camera, {"action": "stop"}, dispatch, move_actions)
            except Exception:
                pass  # Failed Stop remains latched; device timeout is independent.
        workers = [threading.Thread(target=stop, args=(camera,), daemon=True) for camera in cameras]
        for worker in workers:
            worker.start()
        deadline = time.monotonic() + timeout
        for worker in workers:
            worker.join(max(0, deadline - time.monotonic()))

    def _invalidate(self, state):
        state.token = None
        state.generation += 1
        if state.timer:
            state.timer.cancel()
            state.timer = None

    def _stop(self, state, camera, dispatch):
        # Caller holds the wire lock. Never retry a movement on uncertain delivery.
        for attempt in range(3):
            try:
                result = dispatch(camera, {"action": "stop"})
                with self._lock:
                    state.blocked = False
                return result
            except Exception:
                with self._lock:
                    state.blocked = True
                if attempt == 2:
                    logging.warning("PTZ Stop failed for camera %s; further movement is held", camera["id"])
                    raise

    def _expire(self, state, camera, dispatch, generation):
        with state.wire:
            with self._lock:
                if state.generation != generation:
                    return
                self._invalidate(state)
                state.pending_stop += 1
            try:
                self._stop(state, camera, dispatch)
            except Exception:
                # Fail closed for subsequent movement. The camera timeout is the
                # independent protection when all network Stop attempts fail.
                pass
            finally:
                with self._lock:
                    state.pending_stop -= 1

    def run(self, camera, payload, dispatch, move_actions):
        action = str(payload.get("action", "")).strip().lower().replace("-", "_")
        if not camera.get("ptz_enabled") and action != "stop":
            raise ValueError("PTZ is disabled for this camera.")
        if action not in move_actions and action not in {"lease", "stop", "home", "preset"}:
            raise ValueError("Unsupported PTZ action.")
        command = dict(payload)
        if action in move_actions:
            try:
                duration = max(80, min(int(command.get("duration_ms", 300)), 1500))
            except (ValueError, TypeError, OverflowError):
                raise ValueError("Invalid PTZ duration.") from None
            # Legacy clients cannot express a renewable gesture. Each request is
            # a short pulse, regardless of continuous=true or requested duration.
            if payload.get("lease") is None:
                duration = min(duration, 300)
            command["duration_ms"] = duration
        # Snapshot binding survives selection/configuration changes in other requests.
        camera = dict(camera)
        with self._lock:
            if self._closed and action != "stop":
                raise RuntimeError("PTZ is stopping for server shutdown.")
            state = self._cameras.setdefault(camera["id"], _Camera())
            if action == "stop":
                token = payload.get("lease")
                if token is not None and token != state.token:
                    if state.blocked:
                        raise RuntimeError("Previous PTZ Stop failed. Retry an explicit Stop before moving.")
                    return {"ok": True, "action": "stop", "stale": True}
                camera = state.camera or camera
                self._invalidate(state)
                state.pending_stop += 1
            generation = state.generation

        with state.wire:
            with self._lock:
                if action == "stop":
                    # Cancellation already invalidated queued movement above.
                    pass
                elif generation != state.generation:
                    raise ValueError("PTZ command cancelled; start a new gesture.")
                elif self._closed:
                    raise RuntimeError("PTZ is stopping for server shutdown.")
                elif state.blocked or state.pending_stop:
                    raise RuntimeError("PTZ is held after a failed Stop. Retry Stop before moving.")
                elif state.timer and action in {"lease", "home", "preset"}:
                    raise ValueError("Previous PTZ pulse is still stopping.")
                elif action == "lease":
                    if state.token and self._clock() < state.expires:
                        raise ValueError("Another PTZ gesture is active.")
                    self._invalidate(state)
                    state.token = secrets.token_urlsafe(24)
                    state.camera = camera
                    state.sequence = -1
                    state.expires = self._clock() + 1.5
                    return {"ok": True, "lease": state.token, "expires_ms": 1500}
                elif payload.get("lease") is not None:
                    sequence = payload.get("sequence")
                    if (payload["lease"] != state.token or self._clock() >= state.expires
                            or type(sequence) is not int or sequence <= state.sequence):
                        raise ValueError("Expired, duplicate or out-of-order PTZ command.")
                    state.sequence = sequence
                    state.expires = self._clock() + (duration / 1000 if action in move_actions else 1.5)
                    camera = state.camera
                elif state.token and self._clock() < state.expires:
                    raise ValueError("Another PTZ gesture is active.")
                elif action in move_actions and state.timer:
                    # Do not turn repeated legacy requests into implicit renewal.
                    # The previous pulse must finish its Stop before another move.
                    raise ValueError("Previous PTZ pulse is still stopping.")

                if action != "stop":
                    state.camera = camera
                    state.generation += 1
                    generation = state.generation
                    if state.timer:
                        state.timer.cancel()

            if action == "stop":
                try:
                    return self._stop(state, camera, dispatch)
                finally:
                    with self._lock:
                        state.pending_stop -= 1

            if action in move_actions:
                # ONVIF expiry is handled here, including moves whose responses
                # are delayed. Other drivers retain their existing bounded calls.
                if camera.get("ptz_type") == "onvif":
                    command["continuous"] = True
                with self._lock:
                    deadline = self._clock() + duration / 1000
                    state.timer = self._timer(
                        duration / 1000, self._expire,
                        args=(state, camera, dispatch, generation),
                    )
                    state.timer.daemon = True
                    state.timer.start()
            try:
                if action in move_actions:
                    def before_move():
                        with self._lock:
                            remaining = deadline - self._clock()
                            if (self._closed or state.generation != generation
                                    or remaining <= 0):
                                raise ValueError("PTZ movement cancelled or expired before dispatch.")
                            return remaining
                    return dispatch(camera, command, before_move=before_move)
                return dispatch(camera, command)
            except Exception:
                with self._lock:
                    self._invalidate(state)
                    state.pending_stop += 1
                try:
                    self._stop(state, camera, dispatch)
                except Exception:
                    pass
                finally:
                    with self._lock:
                        state.pending_stop -= 1
                raise
