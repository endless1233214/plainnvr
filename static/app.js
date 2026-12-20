const state = {
  cameras: [],
  recorders: {},
  relays: {},
  go2rtc: {},
  settings: { home_assistant_enabled: false, reduce_storage_writes: true, auto_delete_old_recordings: true, log_level: "info" },
  users: [],
  username: "",
  coverage: {},
  disk: {},
  events: [],
  selectedCameraId: "",
  liveCameraId: "",
  streamToken: "",
  ptzBusy: false,
  digitalZoom: 1,
  liveActive: false,
  liveBackend: "",
  liveRetryTimer: null,
  liveWatchTimer: null,
  liveLastMediaTime: null,
  liveLastProgressAt: 0,
  onvifDiscovery: null,
  tapoResults: {},
  tapoBusy: false,
};

const dayKeys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const victureDirectActions = new Set([
  "up",
  "down",
  "left",
  "right",
  "up_left",
  "up_right",
  "down_left",
  "down_right",
]);
const zoomActions = new Set(["zoom_in", "zoom_out", "stop"]);

const $ = (id) => document.getElementById(id);
const themeStorageKey = "plainnvr-theme";

function preferredTheme() {
  try {
    const saved = localStorage.getItem(themeStorageKey);
    if (saved === "dark" || saved === "light") return saved;
  } catch (_error) {
    return "light";
  }
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function applyTheme(theme) {
  const nextTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = nextTheme;
  $("themeToggle").checked = nextTheme === "dark";
  $("themeLabel").textContent = nextTheme === "dark" ? "Dark" : "Light";
}

function saveTheme(theme) {
  try {
    localStorage.setItem(themeStorageKey, theme);
  } catch (_error) {
    // Theme persistence is nice to have, not required for the app to work.
  }
  applyTheme(theme);
}

function today() {
  const now = new Date();
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
}

function localDateTimeValue(value = new Date()) {
  const local = new Date(value.getTime() - value.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 19);
}

function formatBytes(value) {
  if (!Number.isFinite(value)) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB", "PB"];
  let index = 0;
  let size = value;
  while (size >= 1024 && index < units.length - 1) {
    size /= 1024;
    index += 1;
  }
  return `${size.toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function formatTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString([], {
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function formatDate(value) {
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString([], {
    month: "short",
    day: "2-digit",
    year: "numeric",
  });
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) {
      window.location.href = "/login.html";
    }
    throw new Error(data.error || `Request failed: ${response.status}`);
  }
  return data;
}

function setSaveState(message) {
  $("saveState").textContent = message || "";
}

function selectedScheduleFromForm() {
  const mode = document.querySelector('input[name="scheduleMode"]:checked').value;
  const days = Object.fromEntries(dayKeys.map((day) => [day, []]));
  if (mode === "weekly") {
    const start = $("scheduleStart").value || "00:00";
    const end = $("scheduleEnd").value || "23:59";
    document.querySelectorAll("#weeklySchedule .day-row input:checked").forEach((checkbox) => {
      days[checkbox.value] = [{ start, end }];
    });
  }
  return { mode, days };
}

function applyScheduleToForm(schedule) {
  const mode = schedule?.mode === "weekly" ? "weekly" : "always";
  document.querySelector(`input[name="scheduleMode"][value="${mode}"]`).checked = true;
  $("weeklySchedule").classList.toggle("disabled", mode !== "weekly");

  const firstWindow = dayKeys.map((day) => schedule?.days?.[day]?.[0]).find(Boolean);
  $("scheduleStart").value = firstWindow?.start || "00:00";
  $("scheduleEnd").value = firstWindow?.end || "23:59";

  document.querySelectorAll("#weeklySchedule .day-row input").forEach((checkbox) => {
    checkbox.checked = Boolean(schedule?.days?.[checkbox.value]?.length);
  });
}

function cameraHaUrls(camera) {
  const base = window.location.origin;
  const params = new URLSearchParams();
  if (state.streamToken) {
    params.set("token", state.streamToken);
  }
  const query = params.toString();
  return {
    hls: `${base}/live/${camera.id}/stream.m3u8${query ? `?${query}` : ""}`,
    snapshot: `${base}/ha/${camera.id}/snapshot.jpg${query ? `?${query}` : ""}`,
  };
}

function cameraLiveMode(camera) {
  return "go2rtc";
}

function cameraViewRotation(camera) {
  const value = Number(camera?.view_rotation || 0);
  return [0, 90, 180, 270].includes(value) ? value : 0;
}

function liveModeLabel(mode) {
  return "go2rtc";
}

function cameraZoomMode(camera) {
  const value = camera?.ptz_zoom_mode || "auto";
  if (value === "digital" || value === "hardware" || value === "none") {
    return value;
  }
  return camera?.ptz_type === "victure_direct" ? "digital" : "hardware";
}

function usesDigitalZoom(camera) {
  return cameraZoomMode(camera) === "digital";
}

function usesHardwareZoom(camera) {
  return cameraZoomMode(camera) === "hardware" && camera?.ptz_type !== "victure_direct";
}

function cameraPtzFeatures(camera) {
  return new Set(Array.isArray(camera?.ptz_features) ? camera.ptz_features : []);
}

function hasDiscoveredPtzFeatures(camera) {
  return camera?.ptz_type === "onvif" && cameraPtzFeatures(camera).size > 0;
}

function cameraSupportsPtzFeature(camera, feature) {
  if (!hasDiscoveredPtzFeatures(camera)) return true;
  return cameraPtzFeatures(camera).has(feature);
}

function renderHaPanel(camera) {
  const panel = $("haPanel");
  const copyButtons = ["copyHaHlsUrl", "copyHaSnapshotUrl", "copyHaYaml"];
  if (!state.settings.home_assistant_enabled || !camera?.id) {
    panel.hidden = true;
    $("haHlsUrl").value = "";
    $("haSnapshotUrl").value = "";
    $("haYaml").value = "";
    copyButtons.forEach((id) => {
      $(id).disabled = true;
    });
    return;
  }
  const urls = cameraHaUrls(camera);
  panel.hidden = false;
  $("haHlsUrl").value = urls.hls;
  $("haSnapshotUrl").value = urls.snapshot;
  $("haYaml").value = [
    "camera:",
    "  - platform: generic",
    `    name: ${camera.name}`,
    `    stream_source: ${urls.hls}`,
    `    still_image_url: ${urls.snapshot}`,
  ].join("\n");
  copyButtons.forEach((id) => {
    $(id).disabled = false;
  });
}

function cameraPayloadFromForm() {
  const payload = {
    name: $("cameraName").value.trim(),
    rtsp_url: $("rtspUrl").value.trim(),
    audio_url: "",
    enabled: $("enabled").checked,
    segment_seconds: Number($("segmentSeconds").value),
    retention_days: Number($("retentionDays").value),
    record_audio: $("recordAudio").checked,
    rtsp_transport: $("rtspTransport").value,
    live_view_mode: "hls",
    view_rotation: Number($("viewRotation").value),
    ptz_enabled: $("ptzEnabled").checked,
    ptz_type: $("ptzType").value,
    onvif_url: $("onvifUrl").value.trim(),
    ptz_url: $("ptzUrl").value.trim(),
    ptz_profile_token: $("ptzProfileToken").value.trim(),
    ptz_zoom_mode: $("ptzZoomMode").value,
    ptz_speed: Number($("ptzSpeed").value),
    tapo_enabled: $("tapoEnabled").checked,
    tapo_host: $("tapoHost").value.trim(),
    tapo_username: $("tapoUsername").value.trim(),
    tapo_certificate_sha256: $("tapoCertificateSha256").value.trim().toLowerCase(),
    schedule: selectedScheduleFromForm(),
  };
  const tapoPassword = $("tapoPassword").value;
  if (tapoPassword) {
    payload.tapo_password = tapoPassword;
  }
  return payload;
}

function maskRtspUrl() {
  $("rtspUrl").type = "password";
  $("toggleRtspVisibility").textContent = "Show";
  $("toggleRtspVisibility").setAttribute("aria-pressed", "false");
}

function resetForm() {
  maskRtspUrl();
  state.selectedCameraId = "";
  $("editorTitle").textContent = "Add Camera";
  $("cameraId").value = "";
  $("cameraName").value = "";
  $("rtspUrl").value = "";
  $("enabled").checked = true;
  $("recordAudio").checked = true;
  $("segmentSeconds").value = "60";
  $("retentionDays").value = "14";
  $("rtspTransport").value = "tcp";
  $("viewRotation").value = "0";
  $("ptzEnabled").checked = false;
  $("ptzType").value = "onvif";
  $("onvifUrl").value = "";
  $("ptzUrl").value = "";
  $("ptzProfileToken").value = "Profile_1";
  $("ptzZoomMode").value = "auto";
  $("ptzSpeed").value = "0.55";
  $("tapoEnabled").checked = false;
  $("tapoHost").value = "";
  $("tapoUsername").value = "";
  $("tapoCertificateSha256").value = "";
  $("tapoPassword").value = "";
  $("tapoPassword").placeholder = "Control password";
  $("tapoProbeState").textContent = "Save the camera before testing.";
  $("cameraTime").value = localDateTimeValue();
  $("cameraTimePanel").hidden = true;
  $("cameraTimeState").textContent = "";
  renderOnvifDiscovery(null);
  applyScheduleToForm({ mode: "always", days: {} });
  $("deleteCamera").hidden = true;
  renderHaPanel(null);
  setSaveState("");
  renderCameras();
  updatePtzFormHints();
}

function editCamera(camera) {
  maskRtspUrl();
  state.selectedCameraId = camera.id;
  $("editorTitle").textContent = camera.name;
  $("cameraId").value = camera.id;
  $("cameraName").value = camera.name;
  $("rtspUrl").value = camera.rtsp_url;
  $("enabled").checked = camera.enabled;
  $("recordAudio").checked = camera.record_audio;
  $("segmentSeconds").value = String(camera.segment_seconds);
  $("retentionDays").value = String(camera.retention_days);
  $("rtspTransport").value = camera.rtsp_transport || "tcp";
  $("viewRotation").value = String(cameraViewRotation(camera));
  $("ptzEnabled").checked = Boolean(camera.ptz_enabled);
  $("ptzType").value = camera.ptz_type || "onvif";
  $("onvifUrl").value = camera.onvif_url || "";
  $("ptzUrl").value = camera.ptz_url || "";
  $("ptzProfileToken").value = camera.ptz_profile_token || "Profile_1";
  $("ptzZoomMode").value = camera.ptz_zoom_mode || "auto";
  $("ptzSpeed").value = String(camera.ptz_speed || 0.55);
  $("tapoEnabled").checked = Boolean(camera.tapo_enabled);
  $("tapoHost").value = camera.tapo_host || "";
  $("tapoUsername").value = camera.tapo_username || "";
  $("tapoCertificateSha256").value = camera.tapo_certificate_sha256 || "";
  $("tapoPassword").value = "";
  $("tapoPassword").placeholder = camera.tapo_password_set
    ? "Saved — leave blank to keep"
    : "Control password";
  $("tapoProbeState").textContent = camera.tapo_enabled
    ? (camera.tapo_certificate_sha256
      ? "Ready to test the saved local-control settings."
      : "Enroll a verified TLS certificate fingerprint before testing.")
    : "Enable and save local controls before testing.";
  $("cameraTime").value = localDateTimeValue();
  $("cameraTimePanel").hidden = !camera.time_sync_supported;
  $("cameraTimeState").textContent = "";
  renderOnvifDiscovery(camera.onvif || null);
  applyScheduleToForm(camera.schedule);
  $("deleteCamera").hidden = false;
  renderHaPanel(camera);
  setSaveState("");
  renderCameras();
  updatePtzFormHints();
}

function updatePtzFormHints() {
  const driver = $("ptzType").value;
  if (driver === "victure_direct") {
    $("ptzUrl").placeholder = "http://192.168.1.135:8088";
    if ($("ptzProfileToken").value === "nTBCS19C") {
      $("ptzProfileToken").value = "Profile_1";
    }
  } else if (driver === "victure_dvrip") {
    $("ptzUrl").placeholder = "dvrip://192.168.1.135:34567";
    if (!$("ptzProfileToken").value || $("ptzProfileToken").value === "Profile_1") {
      $("ptzProfileToken").value = "nTBCS19C";
    }
  } else {
    $("ptzUrl").placeholder = "http://camera-ip:8080/onvif/ptz_service";
    if (driver === "onvif" && $("ptzProfileToken").value === "nTBCS19C") {
      $("ptzProfileToken").value = "Profile_1";
    }
  }
}

function renderOnvifDiscovery(discovery) {
  state.onvifDiscovery = discovery || null;
  const profileSelect = $("onvifProfile");
  const streamSelect = $("onvifStream");
  const profiles = Array.isArray(discovery?.profiles) ? discovery.profiles : [];
  profileSelect.innerHTML = "";
  streamSelect.innerHTML = "";

  profiles.forEach((profile) => {
    const profileOption = document.createElement("option");
    profileOption.value = profile.token;
    profileOption.textContent = `${profile.name || profile.token}${
      profile.ptz_configuration_token ? " (PTZ)" : ""
    }`;
    profileSelect.appendChild(profileOption);

    if (profile.stream_uri || profile.stream_uri_redacted) {
      const streamOption = document.createElement("option");
      streamOption.value = profile.token;
      const size =
        profile.video?.width && profile.video?.height
          ? ` ${profile.video.width}x${profile.video.height}`
          : "";
      streamOption.textContent = `${profile.name || profile.token}${size}`;
      streamSelect.appendChild(streamOption);
    }
  });

  const selectedToken = discovery?.selected_profile?.token || profiles[0]?.token || "";
  profileSelect.value = selectedToken;
  streamSelect.value = selectedToken;
  profileSelect.disabled = profiles.length === 0;
  streamSelect.disabled = streamSelect.options.length === 0;
  $("useOnvifStream").disabled = streamSelect.disabled;
  $("downloadCompatibility").disabled = !$("cameraId").value;

  if (!discovery) {
    $("onvifState").textContent =
      "Uses the stream credentials unless a control URL is provided.";
    return;
  }

  const device = discovery.device || {};
  const audioProfiles = profiles.filter((profile) => profile.audio?.encoding).length;
  const features = discovery.ptz_supported
    ? (discovery.features || []).join(", ") || "PTZ profile"
    : "PTZ unavailable";
  $("onvifState").textContent = `${device.manufacturer || "ONVIF"} ${
    device.model || "camera"
  }: ${profiles.length} media profile(s), ${audioProfiles} with audio; ${features}`;

  if (discovery.services?.device) {
    $("onvifUrl").value = discovery.services.device;
  }
  if (discovery.services?.ptz) {
    $("ptzUrl").value = discovery.services.ptz;
  }
  if (selectedToken) {
    $("ptzProfileToken").value = selectedToken;
  }
  if (discovery.ptz_supported) {
    $("ptzEnabled").checked = true;
    $("ptzType").value = "onvif";
  } else if ($("ptzType").value === "onvif") {
    $("ptzEnabled").checked = false;
  }
  if ((discovery.features || []).includes("zoom")) {
    $("ptzZoomMode").value = "hardware";
  }
}

function selectedOnvifProfile(selectId) {
  const token = $(selectId).value;
  return (state.onvifDiscovery?.profiles || []).find((profile) => profile.token === token);
}

function renderCameras() {
  const list = $("cameraList");
  if (!state.cameras.length) {
    list.innerHTML = '<div class="empty">No cameras yet.</div>';
    return;
  }

  list.innerHTML = "";
  state.cameras.forEach((camera) => {
    const recorder = state.recorders[camera.id];
    const relay = state.relays[camera.id];
    const running = recorder?.running;
    const streamReady = relay?.available === true && relay?.media_state !== "stalled";
    const recorderRecovering = Boolean(recorder && !recorder.paused && !running);
    const stateLabel = !camera.enabled
      ? "disabled"
      : !streamReady || recorderRecovering
        ? "recovering"
        : running
        ? "recording"
        : "live";
    const stateClass = !camera.enabled
      ? "off"
      : streamReady && !recorderRecovering
        ? "ok"
        : "warn";
    const button = document.createElement("button");
    button.type = "button";
    button.className = `camera-item ${camera.id === state.selectedCameraId ? "active" : ""}`;
    button.innerHTML = `
      <strong>${escapeHtml(camera.name)}</strong>
      <div class="camera-meta">
        <span class="chip ${stateClass}">${stateLabel}</span>
        <span class="chip">${camera.segment_seconds}s</span>
        <span class="chip">${camera.retention_days}d</span>
        <span class="chip">${liveModeLabel(cameraLiveMode(camera))}</span>
        ${cameraViewRotation(camera) ? `<span class="chip">${cameraViewRotation(camera)} deg</span>` : ""}
        ${camera.ptz_enabled ? '<span class="chip ok">ptz</span>' : ""}
        ${camera.tapo_enabled ? '<span class="chip ok">local tapo</span>' : ""}
      </div>
    `;
    button.addEventListener("click", () => editCamera(camera));
    list.appendChild(button);
  });
}

function renderPlaybackCameras() {
  const select = $("playbackCamera");
  const current = select.value;
  select.innerHTML = "";
  state.cameras.forEach((camera) => {
    const option = document.createElement("option");
    option.value = camera.id;
    option.textContent = camera.name;
    select.appendChild(option);
  });
  if (state.cameras.some((camera) => camera.id === current)) {
    select.value = current;
  } else if (state.cameras.length) {
    select.value = state.cameras[0].id;
  }
  applyPlaybackViewTransform();
}

function renderCoverage() {
  const cameraId = $("playbackCamera").value;
  const summary = state.coverage[cameraId];
  const target = $("coverageSummary");
  if (!cameraId) {
    target.className = "coverage-summary empty";
    target.textContent = "No camera selected.";
    return;
  }
  if (!summary) {
    target.className = "coverage-summary empty";
    target.textContent = "No recording summary loaded.";
    return;
  }
  if (!summary.count) {
    target.className = "coverage-summary empty";
    target.textContent = `No saved recordings yet. Retention is ${summary.retention_days} days.`;
    return;
  }

  target.className = "coverage-summary";
  const dates = summary.dates || [];
  const currentDate = $("playbackDate").value;
  const dateButtons = dates
    .slice(-14)
    .reverse()
    .map((date) => {
      const active = date === currentDate ? " active" : "";
      return `<button class="date-chip${active}" type="button" data-date="${date}">${formatDate(date)}</button>`;
    })
    .join("");
  target.innerHTML = `
    <div>
      Saved ${formatTime(summary.oldest)} to ${formatTime(summary.newest)}
      <span>${summary.count} segments</span>
      <span>${formatBytes(summary.total_size)}</span>
      <span>${summary.retention_days}d retention</span>
    </div>
    <div class="date-chips">${dateButtons}</div>
  `;
  target.querySelectorAll("[data-date]").forEach((button) => {
    button.addEventListener("click", () => {
      $("playbackDate").value = button.dataset.date;
      renderCoverage();
      loadSegments().catch((error) => {
        $("segments").innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`;
      });
    });
  });
}

async function loadCoverage() {
  const cameraId = $("playbackCamera").value;
  if (!cameraId) {
    renderCoverage();
    return;
  }
  const data = await api(`/api/coverage?camera_id=${encodeURIComponent(cameraId)}`);
  state.coverage[cameraId] = data.coverage;
  renderCoverage();
}

function renderLiveCameras() {
  const select = $("liveCamera");
  const current = state.liveCameraId || select.value;
  select.innerHTML = "";
  state.cameras.forEach((camera) => {
    const option = document.createElement("option");
    option.value = camera.id;
    option.textContent = camera.name;
    select.appendChild(option);
  });
  if (state.cameras.some((camera) => camera.id === current)) {
    select.value = current;
    state.liveCameraId = current;
  } else if (state.cameras.length) {
    select.value = state.cameras[0].id;
    state.liveCameraId = state.cameras[0].id;
  } else {
    state.liveCameraId = "";
    stopLive();
  }
  const hasCameras = state.cameras.length > 0;
  $("startLive").disabled = !hasCameras;
  $("stopLive").disabled = !hasCameras;
  const selected = selectedLiveCamera();
  if (!state.liveActive) {
    $("liveSourceLabel").textContent = selected ? liveModeLabel(cameraLiveMode(selected)) : "";
  }
  renderPtzPanel();
  renderTapoPanel();
}

function selectedLiveCamera() {
  const cameraId = $("liveCamera").value || state.liveCameraId;
  return state.cameras.find((item) => item.id === cameraId) || null;
}

function selectedPlaybackCamera() {
  const cameraId = $("playbackCamera").value;
  return state.cameras.find((item) => item.id === cameraId) || null;
}

function renderPtzPanel() {
  if (ptzHold.active && (ptzHold.active.camera.id !== selectedLiveCamera()?.id ||
      !selectedLiveCamera()?.ptz_enabled)) ptzHold.cancel();
  const camera = selectedLiveCamera();
  const panel = $("ptzPanel");
  const ptzEnabled = Boolean(camera?.ptz_enabled);
  const directStepper = camera?.ptz_type === "victure_direct";
  const digitalZoom = usesDigitalZoom(camera);
  const hardwareZoom =
    usesHardwareZoom(camera) && cameraSupportsPtzFeature(camera, "zoom");
  const movement = cameraSupportsPtzFeature(camera, "pt");
  const home = cameraSupportsPtzFeature(camera, "home");
  panel.hidden = !ptzEnabled;
  if (!ptzEnabled) {
    $("ptzState").textContent = "";
  } else if (state.ptzBusy) {
    $("ptzState").textContent = "Moving...";
  }
  panel.querySelectorAll("[data-ptz]").forEach((button) => {
    const action = button.dataset.ptz;
    const isZoom = zoomActions.has(action) || action.startsWith("zoom_");
    let visible;
    if (action === "home") {
      visible = !directStepper && home;
    } else if (action === "stop") {
      visible = digitalZoom || hardwareZoom || movement;
    } else if (isZoom) {
      visible = digitalZoom || hardwareZoom;
    } else {
      visible = movement && (!directStepper || victureDirectActions.has(action));
    }
    button.hidden = !visible;
    button.disabled = !ptzEnabled || state.ptzBusy || !visible;
  });

  const presets = Array.isArray(camera?.ptz_presets) ? camera.ptz_presets : [];
  const presetPanel = $("ptzPresets");
  presetPanel.hidden = !ptzEnabled || presets.length === 0;
  $("ptzPreset").innerHTML = "";
  presets.forEach((preset) => {
    const option = document.createElement("option");
    option.value = preset.token;
    option.textContent = preset.name || `Preset ${preset.token}`;
    $("ptzPreset").appendChild(option);
  });
  $("goToPtzPreset").disabled = state.ptzBusy || presets.length === 0;
}

function renderTapoPanel() {
  const camera = selectedLiveCamera();
  const panel = $("tapoPanel");
  const enabled = Boolean(camera?.tapo_enabled);
  const result = camera ? state.tapoResults[camera.id] : null;
  panel.hidden = !enabled;
  if (!enabled) {
    $("tapoState").textContent = "";
    return;
  }

  const capabilities = result?.capabilities || null;
  panel.querySelectorAll("[data-tapo-feature]").forEach((element) => {
    const feature = element.dataset.tapoFeature;
    element.hidden = Boolean(capabilities) && !capabilities[feature];
  });
  panel.querySelectorAll("button, input, select").forEach((element) => {
    element.disabled = state.tapoBusy || !camera.tapo_certificate_sha256;
  });
  if (state.tapoBusy) {
    $("tapoState").textContent = "Contacting camera…";
  } else if (!camera.tapo_certificate_sha256) {
    $("tapoState").textContent = "Enroll a verified TLS certificate fingerprint in camera settings.";
  } else if (result) {
    const supported = Object.keys(result.capabilities || {}).length;
    $("tapoState").textContent = `${String(result.transport || "local").toUpperCase()}: ${supported} feature groups available`;
  } else {
    $("tapoState").textContent = "Read state to discover this camera’s controls.";
  }
}

async function refreshTapoState(probe = false) {
  const camera = probe
    ? state.cameras.find((item) => item.id === $("cameraId").value)
    : selectedLiveCamera();
  const status = probe ? $("tapoProbeState") : $("tapoState");
  if (!camera?.id) {
    status.textContent = "Save the camera before testing.";
    return;
  }
  state.tapoBusy = true;
  renderTapoPanel();
  status.textContent = "Contacting camera…";
  try {
    const result = await api(
      `/api/cameras/${camera.id}/tapo/${probe ? "probe" : "state"}`,
      probe ? { method: "POST", body: "{}" } : {},
    );
    state.tapoResults[camera.id] = result;
    const supported = Object.keys(result.capabilities || {}).length;
    status.textContent = `${String(result.transport || "local").toUpperCase()}: ${supported} feature groups available`;
  } catch (error) {
    status.textContent = error.message;
  } finally {
    state.tapoBusy = false;
    renderTapoPanel();
  }
}

async function sendTapoControl(control, value) {
  const camera = selectedLiveCamera();
  if (!camera?.tapo_enabled || state.tapoBusy) return;
  state.tapoBusy = true;
  renderTapoPanel();
  let message = "";
  try {
    await api(`/api/cameras/${camera.id}/tapo/control`, {
      method: "POST",
      body: JSON.stringify({ control, value }),
    });
    message = `${control.replaceAll("_", " ")} updated`;
  } catch (error) {
    message = error.message;
  } finally {
    state.tapoBusy = false;
    renderTapoPanel();
    $("tapoState").textContent = message;
  }
}

function renderEvents(events) {
  const target = $("events");
  if (!events.length) {
    target.innerHTML = '<div class="empty">No recorder events yet.</div>';
    return;
  }
  target.innerHTML = "";
  events.forEach((event) => {
    const row = document.createElement("div");
    row.className = "event";
    row.innerHTML = `
      <time>${formatTime(event.created_at)}</time>
      <span class="chip ${event.level === "error" ? "off" : event.level === "warn" ? "warn" : "ok"}">${escapeHtml(event.level)}</span>
      <span>${escapeHtml(event.message)}</span>
    `;
    target.appendChild(row);
  });
}

function renderUsers() {
  const target = $("userList");
  if (!state.users.length) {
    target.innerHTML = '<div class="empty">No users yet.</div>';
    return;
  }
  target.innerHTML = "";
  state.users.forEach((user) => {
    const row = document.createElement("div");
    row.className = "user-row";
    const isCurrent = user.username === state.username;
    row.innerHTML = `
      <div>
        <strong>${escapeHtml(user.username)}</strong>
        <span>${isCurrent ? "current user" : `created ${formatTime(user.created_at)}`}</span>
      </div>
      <button class="danger" type="button" ${isCurrent ? "disabled" : ""}>Delete</button>
    `;
    row.querySelector("button").addEventListener("click", async () => {
      if (!window.confirm(`Delete user ${user.username}?`)) return;
      await api(`/api/users/${encodeURIComponent(user.username)}`, { method: "DELETE" });
      $("usersState").textContent = "Deleted";
      await loadStatus();
    });
    target.appendChild(row);
  });
}

function renderSettings() {
  $("homeAssistantEnabled").checked = Boolean(state.settings.home_assistant_enabled);
  $("reduceStorageWrites").checked = state.settings.reduce_storage_writes !== false;
  $("autoDeleteOldRecordings").checked = state.settings.auto_delete_old_recordings !== false;
  $("logLevel").value = String(state.settings.log_level || "info").toLowerCase();
}

function updateDiskLine(disk) {
  const used = formatBytes(disk.used);
  const total = formatBytes(disk.total);
  const free = formatBytes(disk.free);
  $("diskLine").textContent = `${used} used of ${total}; ${free} free`;
}

async function loadStatus() {
  const data = await api("/api/status");
  state.cameras = data.cameras;
  state.recorders = data.recorders;
  state.relays = data.relays || {};
  state.go2rtc = data.go2rtc || {};
  state.settings = data.settings || { home_assistant_enabled: false, reduce_storage_writes: true, auto_delete_old_recordings: true, log_level: "info" };
  state.users = data.users || [];
  state.username = data.username || "";
  state.streamToken = data.stream_token || "";
  state.disk = data.disk || {};
  state.events = data.events || [];
  updateDiskLine(state.disk);
  renderCameras();
  renderLiveCameras();
  renderPlaybackCameras();
  renderCoverage();
  renderEvents(data.events);
  renderSettings();
  renderUsers();
  syncLiveHealth();
  window.plainNvrUi?.render?.();
}

async function refreshStatus() {
  const button = $("refreshStatus");
  button.disabled = true;
  button.textContent = "Refreshing…";
  try {
    await loadStatus();
  } finally {
    button.disabled = false;
    button.textContent = "Refresh";
  }
}

async function saveCamera(event) {
  event.preventDefault();
  maskRtspUrl();
  const payload = cameraPayloadFromForm();
  setSaveState("Saving...");
  try {
    const id = $("cameraId").value;
    const camera = id
      ? await api(`/api/cameras/${id}`, { method: "PUT", body: JSON.stringify(payload) })
      : await api("/api/cameras", { method: "POST", body: JSON.stringify(payload) });
    delete state.tapoResults[camera.id];
    await loadStatus();
    editCamera(camera);
    setSaveState("Saved");
  } catch (error) {
    setSaveState(error.message);
  }
}

async function deleteSelectedCamera() {
  const id = $("cameraId").value;
  if (!id) return;
  const camera = state.cameras.find((item) => item.id === id);
  if (!window.confirm(`Delete ${camera?.name || "this camera"}? Recordings stay on disk.`)) return;
  await api(`/api/cameras/${id}`, { method: "DELETE" });
  resetForm();
  await loadStatus();
}

async function testStream() {
  const payload = cameraPayloadFromForm();
  setSaveState("Testing...");
  try {
    const result = await api("/api/test-stream", { method: "POST", body: JSON.stringify(payload) });
    setSaveState(result.ok ? `OK in ${result.seconds}s` : result.message);
  } catch (error) {
    setSaveState(error.message);
  }
}

async function discoverOnvif() {
  const cameraId = $("cameraId").value;
  $("discoverOnvif").disabled = true;
  $("onvifState").textContent = "Discovering ONVIF device services and media profiles...";
  try {
    const result = await api(
      cameraId ? `/api/cameras/${cameraId}/onvif/discover` : "/api/onvif/discover",
      {
        method: "POST",
        body: JSON.stringify(cameraPayloadFromForm()),
      }
    );
    renderOnvifDiscovery(result);
    if (cameraId) {
      const camera = state.cameras.find((item) => item.id === cameraId);
      if (camera) {
        camera.onvif = result;
        camera.ptz_features = result.features || [];
        camera.ptz_presets = result.presets || [];
        camera.ptz_profiles = result.profiles || [];
      }
    }
    renderPtzPanel();
  } catch (error) {
    $("onvifState").textContent = error.message;
  } finally {
    $("discoverOnvif").disabled = false;
  }
}

function useDiscoveredStream() {
  const profile = selectedOnvifProfile("onvifStream");
  const streamUrl = profile?.stream_uri;
  if (!streamUrl) {
    $("onvifState").textContent =
      "Run discovery again to retrieve the credentialed stream URI.";
    return;
  }
  maskRtspUrl();
  $("rtspUrl").value = streamUrl;
  $("onvifState").textContent = `Using ${profile.name || profile.token}.`;
}

function downloadCompatibilityReport() {
  const cameraId = $("cameraId").value;
  if (!cameraId) return;
  window.location.assign(
    `/api/cameras/${encodeURIComponent(cameraId)}/compatibility-report`
  );
}

function applyCameraTimeResult(result) {
  const parsed = new Date(String(result.time || "").replace(" ", "T"));
  if (!Number.isNaN(parsed.getTime())) {
    $("cameraTime").value = localDateTimeValue(parsed);
  }
  $("cameraTimeState").textContent = result.time ? `Camera: ${result.time}` : "Done";
}

async function readCameraTime() {
  const cameraId = $("cameraId").value;
  if (!cameraId) return;
  $("cameraTimeState").textContent = "Reading...";
  try {
    applyCameraTimeResult(await api(`/api/cameras/${cameraId}/time`));
  } catch (error) {
    $("cameraTimeState").textContent = error.message;
  }
}

async function setCameraTime() {
  const cameraId = $("cameraId").value;
  if (!cameraId) return;
  const value = $("cameraTime").value;
  if (!value) {
    $("cameraTimeState").textContent = "Choose a date and time.";
    return;
  }
  $("cameraTimeState").textContent = "Setting...";
  try {
    applyCameraTimeResult(
      await api(`/api/cameras/${cameraId}/time`, {
        method: "POST",
        body: JSON.stringify({ time: value }),
      })
    );
  } catch (error) {
    $("cameraTimeState").textContent = error.message;
  }
}

async function loadSegments() {
  const cameraId = $("playbackCamera").value;
  if (!cameraId) {
    $("segments").innerHTML = '<div class="empty">No camera selected.</div>';
    return;
  }
  const date = $("playbackDate").value || today();
  $("playbackDate").value = date;
  const data = await api(`/api/segments?camera_id=${encodeURIComponent(cameraId)}&date=${encodeURIComponent(date)}`);
  const target = $("segments");
  $("segmentCount").textContent = `${data.segments.length} segments`;
  if (!data.segments.length) {
    target.innerHTML = '<div class="empty">No recordings for this date.</div>';
    return;
  }
  target.innerHTML = "";
  data.segments.forEach((segment) => {
    const row = document.createElement("div");
    row.className = "segment";
    row.innerHTML = `
      <time>${formatTime(segment.start)}</time>
      <span>${formatBytes(segment.size)}</span>
      <button type="button">Play</button>
    `;
    row.querySelector("button").addEventListener("click", () => {
      applyPlaybackViewTransform();
      $("player").src = segment.url;
      $("player").play().catch(() => {});
    });
    target.appendChild(row);
  });
}

async function saveUser(event) {
  event.preventDefault();
  $("usersState").textContent = "Adding...";
  try {
    await api("/api/users", {
      method: "POST",
      body: JSON.stringify({
        username: $("newUsername").value.trim(),
        password: $("newPassword").value,
      }),
    });
    $("newUsername").value = "";
    $("newPassword").value = "";
    $("usersState").textContent = "Added";
    await loadStatus();
  } catch (error) {
    $("usersState").textContent = error.message;
  }
}

async function saveSettings(event) {
  event.preventDefault();
  $("settingsState").textContent = "Saving...";
  try {
    const result = await api("/api/settings", {
      method: "PUT",
      body: JSON.stringify({
        home_assistant_enabled: $("homeAssistantEnabled").checked,
        reduce_storage_writes: $("reduceStorageWrites").checked,
        auto_delete_old_recordings: $("autoDeleteOldRecordings").checked,
        log_level: $("logLevel").value,
      }),
    });
    state.settings = result.settings || state.settings;
    renderSettings();
    renderHaPanel(state.cameras.find((camera) => camera.id === $("cameraId").value));
    $("settingsState").textContent = "Saved";
  } catch (error) {
    $("settingsState").textContent = error.message;
  }
}

function startLive() {
  const cameraId = $("liveCamera").value;
  const camera = state.cameras.find((item) => item.id === cameraId);
  if (!camera) {
    stopLive();
    $("liveState").textContent = "No camera";
    return;
  }
  state.liveCameraId = camera.id;
  state.liveActive = true;
  state.digitalZoom = 1;
  stopLiveMedia();
  $("liveEmpty").hidden = true;
  applyLiveViewTransform();

  $("liveSourceLabel").textContent = "go2rtc";
  const relay = state.relays[camera.id];
  if (
    state.go2rtc?.running === true &&
    relay?.backend === "go2rtc" &&
    relay?.stream
  ) {
    startLiveGo2RTC(camera, relay.stream);
    $("stopLive").disabled = false;
    renderPtzPanel();
    return;
  }
  $("liveEmpty").hidden = false;
  $("liveEmpty").textContent = "go2rtc stream is not ready.";
  $("liveState").textContent = `${camera.name} waiting for go2rtc`;
  scheduleLiveRetry(camera, 3000);
  $("stopLive").disabled = false;
  renderPtzPanel();
}

function startLiveGo2RTC(camera, streamName) {
  const player = $("go2rtcLive");
  if (!player || typeof player.start !== "function") {
    $("liveEmpty").hidden = false;
    $("liveEmpty").textContent = "go2rtc player is unavailable.";
    $("liveState").textContent = `${camera.name} cannot start go2rtc`;
    return;
  }
  state.liveBackend = "go2rtc";
  $("liveSourceLabel").textContent = "go2rtc / connecting";
  $("liveState").textContent = `${camera.name} go2rtc starting`;
  $("liveEmpty").hidden = true;
  player.dataset.stream = streamName;
  player.start(streamName);
  applyLiveViewTransform();
  startLiveWatchdog(camera);
}

function startLiveWatchdog(camera) {
  clearLiveWatchdog();
  state.liveLastProgressAt = performance.now();
  state.liveWatchTimer = setInterval(() => {
    const player = $("go2rtcLive");
    if (
      !state.liveActive ||
      state.liveCameraId !== camera.id ||
      state.liveBackend !== "go2rtc"
    ) {
      clearLiveWatchdog();
      return;
    }
    const now = performance.now();
    const video = player.video;
    if (document.hidden || (player.ready && video?.paused)) {
      state.liveLastProgressAt = now;
      state.liveLastMediaTime = video?.currentTime ?? null;
      return;
    }
    const mediaTime = video?.currentTime;
    if (Number.isFinite(mediaTime) && mediaTime !== state.liveLastMediaTime) {
      state.liveLastMediaTime = mediaTime;
      state.liveLastProgressAt = now;
    }
    const timeout = player.ready ? 6000 : 12000;
    if (now - state.liveLastProgressAt < timeout) return;
    clearLiveWatchdog();
    player.stop();
    $("liveState").textContent = `${camera.name} video stopped advancing; reconnecting`;
    scheduleLiveRetry(camera, 1000);
  }, 1000);
}

function clearLiveWatchdog() {
  if (state.liveWatchTimer) {
    clearInterval(state.liveWatchTimer);
    state.liveWatchTimer = null;
  }
  state.liveLastMediaTime = null;
  state.liveLastProgressAt = 0;
}

function clearLiveRetry() {
  if (state.liveRetryTimer) {
    clearTimeout(state.liveRetryTimer);
    state.liveRetryTimer = null;
  }
}

function scheduleLiveRetry(camera, delay = 10000) {
  clearLiveRetry();
  state.liveRetryTimer = setTimeout(() => {
    state.liveRetryTimer = null;
    if (state.liveActive && state.liveCameraId === camera.id) {
      const relay = state.relays[camera.id];
      if (relay && !relay.running) {
        scheduleLiveRetry(camera, 3000);
        return;
      }
      startLive();
    }
  }, delay);
}

function syncLiveHealth() {
  if (!state.liveActive) return;
  const camera = selectedLiveCamera();
  if (!camera) return;
  const relay = state.relays[camera.id];
  if (relay && !relay.running) {
    stopLiveMedia();
    $("liveEmpty").hidden = false;
    $("liveEmpty").textContent = "go2rtc stream is recovering...";
    $("liveState").textContent = `${camera.name} recovering go2rtc`;
    scheduleLiveRetry(camera, 3000);
    return;
  }
  const hasMedia = Boolean(
    !$("go2rtcLive").hidden
  );
  if (relay?.running && (!hasMedia || $("go2rtcLive").dataset.stream !== relay.stream) && !state.liveRetryTimer) {
    startLive();
  }
}

function stopLiveMedia() {
  clearLiveWatchdog();
  clearLiveRetry();
  state.liveBackend = "";
  const go2rtcPlayer = $("go2rtcLive");
  if (go2rtcPlayer && typeof go2rtcPlayer.stop === "function") {
    go2rtcPlayer.stop();
  } else if (go2rtcPlayer) {
    go2rtcPlayer.hidden = true;
  }
  if (go2rtcPlayer) go2rtcPlayer.dataset.stream = "";
  state.digitalZoom = 1;
  applyDigitalZoom();
}

function stopLive() {
  ptzHold.cancel();
  state.liveActive = false;
  stopLiveMedia();
  $("liveEmpty").hidden = false;
  $("liveEmpty").textContent = "No live stream selected.";
  $("liveState").textContent = "";
  $("stopLive").disabled = state.cameras.length === 0;
  renderPtzPanel();
}

const ptzHold = new PtzHold(
  (cameraId, body) => api(`/api/cameras/${cameraId}/ptz`, {
    method: "POST", body: JSON.stringify(body), keepalive: body.action === "stop",
  }),
  (message) => { $("ptzState").textContent = message; },
);
function renderPtzStopFailures() {
  const panel = $("ptzStopFailures");
  panel.replaceChildren();
  panel.hidden = ptzHold.failedStops.size === 0;
  if (panel.hidden) return;
  const notice = document.createElement("p");
  notice.textContent = "Stop needs attention. Retry stops the named camera, including movement from another client.";
  panel.append(notice);
  for (const [id, failure] of ptzHold.failedStops) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `Retry Stop: ${failure.camera.name || id}`;
    button.disabled = failure.retrying;
    button.addEventListener("click", () => void ptzHold.retryStop(id));
    panel.append(button);
  }
}
ptzHold.onFailuresChanged = renderPtzStopFailures;
window.addEventListener("blur", () => ptzHold.cancel());
window.addEventListener("pagehide", () => ptzHold.cancel());
document.addEventListener("visibilitychange", () => {
  if (document.hidden) ptzHold.cancel();
});

async function sendPtzCommand(action, options = {}) {
  if (action === "stop") ptzHold.cancel();
  const camera = options.camera || selectedLiveCamera();
  if (!camera?.ptz_enabled) return;
  if (ptzHold.failedStops.has(camera.id)) {
    if (action === "stop") await ptzHold.retryStop(camera.id);
    else $("ptzState").textContent = "Retry the pending Stop for this camera before moving.";
    return;
  }
  if (zoomActions.has(action) && usesDigitalZoom(camera)) {
    adjustDigitalZoom(action);
    $("ptzState").textContent =
      action === "stop" ? "Digital zoom reset" : `Digital zoom ${Math.round(state.digitalZoom * 100)}%`;
    if (action !== "stop") return;
  }
  if (action !== "stop" && zoomActions.has(action) && !usesHardwareZoom(camera)) {
    $("ptzState").textContent = "Zoom disabled";
    return;
  }
  const continuous = Boolean(options.continuous);
  if (!continuous) {
    state.ptzBusy = true;
    renderPtzPanel();
  }
  $("ptzState").textContent = "Sending...";
  try {
    const body = {
      action,
      speed: camera.ptz_speed || 0.55,
      duration_ms: action === "stop" || action === "home" ? 0 : 300,
      continuous,
    };
    if (action === "preset") {
      body.preset_token = options.presetToken || $("ptzPreset").value;
    }
    const result = await api(`/api/cameras/${camera.id}/ptz`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    $("ptzState").textContent =
      result.warning || (continuous ? "Hold to move; release to stop" : "OK");
  } catch (error) {
    $("ptzState").textContent = error.message;
  } finally {
    if (!continuous) {
      state.ptzBusy = false;
      renderPtzPanel();
    }
  }
}

function usesContinuousPtzButton(button) {
  const camera = selectedLiveCamera();
  const action = button.dataset.ptz;
  if (camera?.ptz_type !== "onvif" || !action || ["home", "stop"].includes(action)) {
    return false;
  }
  if (action.startsWith("zoom_")) {
    return usesHardwareZoom(camera) && cameraSupportsPtzFeature(camera, "zoom");
  }
  return cameraSupportsPtzFeature(camera, "pt");
}

function adjustDigitalZoom(action) {
  if (action === "zoom_in") {
    state.digitalZoom = Math.min(4, Math.round((state.digitalZoom + 0.25) * 100) / 100);
  } else if (action === "zoom_out") {
    state.digitalZoom = Math.max(1, Math.round((state.digitalZoom - 0.25) * 100) / 100);
  } else {
    state.digitalZoom = 1;
  }
  applyDigitalZoom();
}

function rotationFitScale(rotation) {
  return rotation === 90 || rotation === 270 ? 0.56 : 1;
}

function applyMediaViewTransform(element, camera, zoom = 1) {
  if (!element) return;
  const rotation = cameraViewRotation(camera);
  const scale = Math.max(0.1, Number(zoom) || 1) * rotationFitScale(rotation);
  element.dataset.viewRotation = String(rotation);
  element.style.transform = `rotate(${rotation}deg) scale(${scale})`;
}

function applyLiveViewTransform() {
  const camera = selectedLiveCamera();
  ["go2rtcLive"].forEach((id) => {
    applyMediaViewTransform($(id), camera, state.digitalZoom);
  });
}

function applyPlaybackViewTransform() {
  applyMediaViewTransform($("player"), selectedPlaybackCamera(), 1);
}

function applyDigitalZoom() {
  applyLiveViewTransform();
}

async function logout() {
  ptzHold.cancel();
  await fetch("/api/auth/logout", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
  }).catch(() => {});
  window.location.href = "/login.html";
}

function legacyCopyText(value) {
  const textarea = document.createElement("textarea");

  textarea.value = value;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.left = "-9999px";
  textarea.style.top = "0";

  document.body.appendChild(textarea);
  textarea.focus();
  textarea.select();
  textarea.setSelectionRange(0, textarea.value.length);

  let copied = false;

  try {
    copied = document.execCommand("copy");
  } finally {
    textarea.remove();
  }

  return copied;
}

async function copyValue(elementId) {
  const element = $(elementId);
  const value = element?.value;

  if (!value) {
    setSaveState("Nothing to copy");
    return;
  }

  try {
    if (window.isSecureContext && navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(value);
    } else if (!legacyCopyText(value)) {
      throw new Error("Browser rejected the copy command");
    }

    setSaveState("Copied");
  } catch (error) {
    console.error("Clipboard copy failed:", error);

    // Leave the text selected so the user can press Ctrl+C manually.
    element.focus();
    element.select();
    element.setSelectionRange?.(0, value.length);

    setSaveState("Copy failed — press Ctrl+C");
  }
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

document.addEventListener("DOMContentLoaded", () => {
  applyTheme(preferredTheme());
  $("themeToggle").addEventListener("change", (event) => {
    saveTheme(event.target.checked ? "dark" : "light");
  });
  $("playbackDate").value = today();
  $("cameraForm").addEventListener("submit", saveCamera);
  $("cameraForm").addEventListener("invalid", maskRtspUrl, true);
  $("ptzType").addEventListener("change", updatePtzFormHints);
  $("discoverOnvif").addEventListener("click", discoverOnvif);
  $("probeTapo").addEventListener("click", () => refreshTapoState(true));
  $("refreshTapo").addEventListener("click", () => refreshTapoState(false));
  $("downloadCompatibility").addEventListener("click", downloadCompatibilityReport);
  $("useOnvifStream").addEventListener("click", useDiscoveredStream);
  $("onvifProfile").addEventListener("change", () => {
    const profile = selectedOnvifProfile("onvifProfile");
    if (profile) {
      $("ptzProfileToken").value = profile.token;
      $("onvifStream").value = profile.token;
    }
  });
  $("goToPtzPreset").addEventListener("click", () => {
    sendPtzCommand("preset", { presetToken: $("ptzPreset").value });
  });
  $("newCamera").addEventListener("click", resetForm);
  $("deleteCamera").addEventListener("click", deleteSelectedCamera);
  $("testStream").addEventListener("click", testStream);
  $("cameraTimeNow").addEventListener("click", () => {
    $("cameraTime").value = localDateTimeValue();
    $("cameraTimeState").textContent = "";
  });
  $("readCameraTime").addEventListener("click", readCameraTime);
  $("setCameraTime").addEventListener("click", setCameraTime);
  $("refreshStatus").addEventListener("click", refreshStatus);
  $("logoutButton").addEventListener("click", logout);
  $("loadSegments").addEventListener("click", loadSegments);
  $("userForm").addEventListener("submit", saveUser);
  $("serverSettingsForm").addEventListener("submit", saveSettings);
  $("copyHaHlsUrl").addEventListener("click", () => copyValue("haHlsUrl"));
  $("copyHaSnapshotUrl").addEventListener("click", () => copyValue("haSnapshotUrl"));
  $("copyHaYaml").addEventListener("click", () => copyValue("haYaml"));
  $("startLive").addEventListener("click", () => startLive());
  $("stopLive").addEventListener("click", stopLive);
  $("go2rtcLive").addEventListener("plainnvr-stream-state", (event) => {
    const player = $("go2rtcLive");
    if (!state.liveActive || state.liveBackend !== "go2rtc" || player.hidden) return;
    const camera = selectedLiveCamera();
    if (!camera) return;
    const { state: streamState, detail } = event.detail || {};
    if (streamState === "playing") {
      startLiveWatchdog(camera);
      const mode = String(detail || "go2rtc").toUpperCase();
      $("liveSourceLabel").textContent = `go2rtc / ${mode}`;
      $("liveState").textContent = `${camera.name} ${mode}`;
    } else if (streamState === "mode") {
      $("liveSourceLabel").textContent = `go2rtc / ${String(detail).toUpperCase()}`;
    } else if (streamState === "warning") {
      $("liveState").textContent = `${camera.name}: ${detail}`;
    } else if (streamState === "reconnecting") {
      $("liveState").textContent = `${camera.name} reconnecting`;
    }
  });
  $("liveCamera").addEventListener("change", (event) => {
    ptzHold.cancel();
    state.liveCameraId = event.target.value;
    const camera = selectedLiveCamera();
    $("liveSourceLabel").textContent = camera ? liveModeLabel(cameraLiveMode(camera)) : "";
    renderPtzPanel();
    renderTapoPanel();
    if (state.liveActive) {
      startLive();
    }
  });
  document.querySelectorAll("[data-ptz]").forEach((button) => {
    button.addEventListener("pointerdown", (event) => {
      if (event.button !== 0 || !usesContinuousPtzButton(button)) return;
      event.preventDefault();
      button.dataset.holdActive = "true";
      button.dataset.suppressClick = "true";
      if (button.setPointerCapture) {
        button.setPointerCapture(event.pointerId);
      }
      void ptzHold.start(selectedLiveCamera(), button.dataset.ptz);
    });
    const stopHold = (event) => {
      if (button.dataset.holdActive !== "true") return;
      button.dataset.holdActive = "false";
      if (button.releasePointerCapture && button.hasPointerCapture?.(event.pointerId)) {
        button.releasePointerCapture(event.pointerId);
      }
      ptzHold.cancel();
    };
    button.addEventListener("pointerup", stopHold);
    button.addEventListener("pointercancel", stopHold);
    button.addEventListener("lostpointercapture", stopHold);
    button.addEventListener("click", (event) => {
      if (button.dataset.suppressClick === "true") {
        button.dataset.suppressClick = "false";
        event.preventDefault();
        return;
      }
      if (usesContinuousPtzButton(button)) {
        void ptzHold.start(selectedLiveCamera(), button.dataset.ptz, false);
        return;
      }
      sendPtzCommand(button.dataset.ptz).catch((error) => {
        $("ptzState").textContent = error.message;
      });
    });
  });
  document.querySelectorAll("[data-tapo-control]").forEach((button) => {
    button.addEventListener("click", () => {
      sendTapoControl(
        button.dataset.tapoControl,
        button.dataset.tapoValue === "true",
      );
    });
  });
  document.querySelectorAll("[data-tapo-apply]").forEach((button) => {
    button.addEventListener("click", () => {
      const control = button.dataset.tapoApply;
      const inputByControl = {
        night_vision: "tapoNightVision",
        spotlight_intensity: "tapoSpotlightIntensity",
        microphone_volume: "tapoMicrophoneVolume",
        speaker_volume: "tapoSpeakerVolume",
      };
      const input = $(inputByControl[control]);
      const value = control === "night_vision" ? input.value : Number(input.value);
      sendTapoControl(control, value);
    });
  });
  $("rebootTapo").addEventListener("click", () => {
    if (window.confirm("Reboot this camera now?")) {
      sendTapoControl("reboot", true);
    }
  });
  $("playbackCamera").addEventListener("change", () => {
    applyPlaybackViewTransform();
    loadCoverage().catch((error) => {
      $("coverageSummary").textContent = error.message;
    });
  });
  $("playbackDate").addEventListener("change", renderCoverage);
  stopLive();
  document.querySelectorAll('input[name="scheduleMode"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      $("weeklySchedule").classList.toggle("disabled", radio.value !== "weekly" || !radio.checked);
    });
  });
  loadStatus().then(loadCoverage).catch((error) => {
    $("diskLine").textContent = error.message;
  });
  setInterval(loadStatus, 10000);
});
