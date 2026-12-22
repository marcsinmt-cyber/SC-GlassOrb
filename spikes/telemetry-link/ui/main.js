// Test panel logic. All data comes from the Rust side; this file only draws it.
// Without Tauri (file opened in a browser) it shows fixed sample data for previews.

const tauri = window.__TAURI__;
const invoke = tauri ? tauri.core.invoke : demoInvoke;
const $ = (id) => document.getElementById(id);

const STATUS_TEXT = {
  idle: ["Not connected", ""],
  connecting: ["Connecting …", "busy"],
  connected: ["Connected", "good"],
  disconnected: ["No connection", "bad"],
  unauthenticated: ["Passphrase refused", "bad"],
};

let source = "simulator";
let connected = false;
let active = false; // a connection task is running
let actions = [];
let actionsRevision = -1;
let selected = "";
let lastValues = {};

function setSource(next) {
  if (active) return;
  source = next;
  document.querySelectorAll(".source").forEach((b) => b.classList.toggle("on", b.dataset.source === source));
  $("game-fields").hidden = source !== "game";
  $("sim-count-wrap").hidden = source !== "simulator";
}

function fmtDuration(ms) {
  if (ms == null) return "–";
  const s = Math.floor(ms / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function renderActions() {
  const filter = $("filter").value.trim().toLowerCase();
  const list = $("actions");
  list.textContent = "";
  for (const a of actions) {
    if (filter && !a.name.toLowerCase().includes(filter) && !a.category.toLowerCase().includes(filter)) continue;
    const li = document.createElement("li");
    li.dataset.name = a.name;
    if (a.name === selected) li.className = "on";
    const name = document.createElement("b");
    name.textContent = a.name;
    const cat = document.createElement("span");
    cat.textContent = a.category + (a.holdable ? " · holdable" : "");
    li.append(name, cat);
    list.append(li);
  }
  const on = list.querySelector(".on");
  if (on) on.scrollIntoView({ block: "nearest" });
}

async function select(name) {
  selected = name;
  $("send-name").textContent = name || "–";
  await invoke("select_action", { name });
  renderActions();
  updateSend();
}

function updateSend() {
  $("btn-send").disabled = !(connected && selected);
}

function render(s) {
  active = s.active;
  connected = s.status === "connected";

  const [text, cls] = STATUS_TEXT[s.status] || STATUS_TEXT.idle;
  $("status").textContent = text;
  $("status-box").className = "status " + cls;
  $("status-detail").textContent = s.detail || "";
  $("btn-connect").textContent = active ? "Disconnect" : "Connect";
  document.querySelectorAll(".source").forEach((b) => (b.disabled = active));
  $("port").disabled = $("pass").disabled = $("btn-paste").disabled = active;

  $("st-frames").textContent = s.frames.toLocaleString("en-US");
  $("st-rate").textContent = s.rate == null ? "–" : s.rate.toFixed(1) + " Hz";
  $("st-pause").textContent = s.longestPauseMs == null ? "–" : s.longestPauseMs < 1000 ? `${s.longestPauseMs} ms` : `${(s.longestPauseMs / 1000).toFixed(1)} s`;
  $("st-repeats").textContent = s.repeats.toLocaleString("en-US");
  $("st-time").textContent = fmtDuration(s.connectedMs);
  $("st-drops").textContent = s.drops;

  const values = $("values");
  if (values.childElementCount !== s.values.length) {
    values.textContent = "";
    for (const v of s.values) {
      const row = document.createElement("div");
      const label = document.createElement("span");
      label.textContent = v.label;
      const value = document.createElement("b");
      value.id = "val-" + v.id;
      row.append(label, value);
      values.append(row);
    }
    lastValues = {};
  }
  for (const v of s.values) {
    const el = $("val-" + v.id);
    el.textContent = v.text;
    el.classList.toggle("none", v.text === "—");
    // Mark a text or on/off value for a moment when it changes, so a reaction to an action is seen.
    if (v.discrete && lastValues[v.id] !== undefined && lastValues[v.id] !== v.text) {
      el.classList.add("flash");
      setTimeout(() => el.classList.remove("flash"), 1500);
    }
    lastValues[v.id] = v.text;
  }

  const lamps = $("lamps");
  if (lamps.childElementCount !== s.lamps.length) {
    lamps.textContent = "";
    for (const l of s.lamps) {
      const el = document.createElement("div");
      el.id = "lamp-" + l.id;
      el.textContent = l.label;
      lamps.append(el);
    }
  }
  for (const l of s.lamps) $("lamp-" + l.id).className = "lamp " + l.state;

  $("action-count").textContent = s.actionCount == null ? "–" : s.actionCount;
  if (s.actionsRevision !== actionsRevision) {
    actionsRevision = s.actionsRevision;
    invoke("actions").then((list) => {
      actions = list;
      if (!actions.some((a) => a.name === selected)) {
        const preferred = actions.find((a) => a.name === "v_lights") || actions[0];
        select(preferred ? preferred.name : "");
      } else {
        renderActions();
      }
    });
  }
  updateSend();

  $("ct-sent").textContent = s.counters.sent;
  $("ct-ok").textContent = s.counters.ok;
  $("ct-refused").textContent = s.counters.refused;
  $("ct-sim").textContent = s.counters.simulator;

  const r = s.lastResult;
  if (r) {
    $("result-status").textContent = `${r.status} · ${r.action}`;
    $("result").className = "result " + (r.ok ? "good" : "bad");
    $("result-detail").textContent = r.detail;
  }

  $("btn-capture").disabled = !connected && !s.capture.recording;
  $("btn-capture").textContent = s.capture.recording ? "Stop recording" : "Start recording";
  const size = `${s.capture.frames.toLocaleString("en-US")} frames · ${(s.capture.bytes / 1048576).toFixed(1)} MB`;
  $("capture-info").textContent = s.capture.recording ? `recording · ${size}` : s.capture.file ? `saved · ${size}` : "not recording";

  const log = $("log");
  log.textContent = "";
  for (const entry of s.log) {
    const li = document.createElement("li");
    if (entry.kind) li.className = entry.kind;
    li.textContent = `${entry.time} ${entry.text}`;
    log.append(li);
  }
}

async function poll() {
  try {
    render(await invoke("snapshot"));
  } catch (e) {
    console.error(e);
  }
}

document.querySelectorAll(".source").forEach((b) => b.addEventListener("click", () => setSource(b.dataset.source)));

$("btn-connect").addEventListener("click", async () => {
  if (active) {
    await invoke("disconnect");
  } else {
    const port = Number.parseInt($("port").value, 10);
    if (source === "game" && !(port >= 1024 && port <= 65535)) {
      $("port").focus();
      return;
    }
    await invoke("connect", { source, port: port || 0, passphrase: $("pass").value }).catch(() => {});
  }
  poll();
});

$("btn-paste").addEventListener("click", async () => {
  const text = await invoke("clipboard_text").catch(() => "");
  if (text) $("pass").value = text.trim();
});

$("filter").addEventListener("input", renderActions);
$("actions").addEventListener("click", (e) => {
  const li = e.target.closest("li");
  if (li) select(li.dataset.name);
});

// One press of the button is one action: the request leaves on the click, never on a timer.
$("btn-send").addEventListener("click", async () => {
  if (!selected) return;
  await invoke("send_action", { name: selected }).catch(() => {});
  poll();
});

$("hotkey").addEventListener("change", async () => {
  const ok = await invoke("set_hotkey", { key: $("hotkey").value }).then(() => true, () => false);
  if (!ok) $("hotkey").value = "";
  poll();
});

$("btn-capture").addEventListener("click", async () => {
  await invoke("capture_toggle").catch(() => {});
  poll();
});
$("btn-report").addEventListener("click", async () => {
  await invoke("save_report").catch(() => {});
  poll();
});
$("btn-close").addEventListener("click", () => invoke("close"));

invoke("info").then((info) => {
  $("build").textContent = info.build;
  $("port").value = info.defaultPort;
  $("window-note").textContent = info.noFocus ? "window does not take the focus" : "";
});
setSource("simulator");
poll();
setInterval(poll, 250);

// ---------------------------------------------------------------------------------------------
// Sample data for previews in a browser. Not used inside the app.
function demoInvoke(cmd) {
  const sample = {
    info: { build: "preview", noFocus: false, defaultPort: 2942 },
    actions: [
      ["v_flightready", "spaceship_general"], ["v_lights", "lights_controller"], ["v_lights_off", "lights_controller"],
      ["v_lights_on", "lights_controller"], ["v_master_mode_nav", "spaceship_movement"], ["v_master_mode_scm", "spaceship_movement"],
      ["v_power_toggle", "spaceship_power"], ["v_toggle_landing_system", "spaceship_movement"], ["v_deploy_landing_system", "spaceship_movement"],
      ["v_retract_landing_system", "spaceship_movement"], ["v_toggle_vtol", "spaceship_movement"], ["v_invoke_ping", "spaceship_radar", true],
    ].map(([name, category, holdable]) => ({ name, category, holdable: !!holdable })),
    snapshot: {
      active: true, status: "connected", detail: "127.0.0.1:2942",
      frames: 4812, rate: 19.2, repeats: 3, longestPauseMs: 1100, connectedMs: 241000, drops: 0,
      values: [
        ["game_state", "Game", "IN GAME"], ["veh_name", "Ship", "Aurora Mk II"],
        ["veh_manufacturer", "Manufacturer", "RSI"], ["veh_type", "Type", "SPACESHIP"],
        ["speed", "Speed", "142 m/s"], ["alt", "Altitude", "1,250 m"],
        ["h2_fuel", "Hydrogen fuel", "87 %"], ["qt_fuel", "Quantum fuel", "94 %"],
        ["hull", "Hull", "100 %"], ["shields", "Shields", "100 %"],
        ["master_mode", "Master mode", "SCM"], ["qt_state", "Quantum drive", "IDLE"],
        ["gear", "Landing gear", "RETRACTED"], ["is_landed", "Landed", "OFF"],
        ["lights", "Lights", "ON", true], ["pwr_all", "Power", "ON"],
        ["crew_role", "Role", "PILOT"], ["operator_mode", "Operator mode", "FLIGHT"],
        ["location", "Location", "Area18"], ["location_system", "System", "Stanton"],
        ["health", "Health", "100 %"], ["heart_rate", "Heart rate", "84 BPM"],
      ].map(([id, label, text, discrete]) => ({ id, label, text, discrete: !!discrete })),
      lamps: [["pwr", "nominal"], ["wpn", "off"], ["thr", "nominal"], ["shld", "nominal"], ["cool", "minor"],
        ["qdrv", "nominal"], ["radr", "nominal"], ["prox", "nominal"], ["hit", "nominal"], ["misl", "nominal"]]
        .map(([id, state]) => ({ id, label: id.toUpperCase(), state })),
      actionCount: 192, actionsRevision: 1,
      counters: { sent: 3, ok: 3, refused: 0, simulator: 0 },
      lastResult: { action: "v_lights", status: "OK", ok: true, detail: "answer after 14 ms · sent by key · Lights OFF → ON after 92 ms" },
      capture: { recording: true, frames: 2630, bytes: 1887436, file: "glassorb-capture-20261219-231240.sctcap" },
      log: [
        ["23:14:52.310", "data changed: Lights OFF → ON after 92 ms", "ok"],
        ["23:14:52.232", "answer OK after 14 ms", "ok"],
        ["23:14:52.218", "send v_lights (key, active window: Star Citizen)", ""],
        ["23:14:31.870", "data changed: Lights ON → OFF after 88 ms", "ok"],
        ["23:14:31.796", "answer OK after 14 ms", "ok"],
        ["23:14:31.782", "send v_lights (button, active window: this panel)", ""],
        ["23:12:40.117", "recording started: glassorb-capture-20261219-231240.sctcap", ""],
        ["23:10:51.402", "game offers 192 actions", ""],
        ["23:10:51.398", "connected to 127.0.0.1:2942", "ok"],
        ["23:10:51.120", "connecting to 127.0.0.1:2942", ""],
      ].map(([time, text, kind]) => ({ time, text, kind })),
    },
  };
  if (cmd === "snapshot") { source = "game"; document.querySelectorAll(".source").forEach((b) => b.classList.toggle("on", b.dataset.source === "game")); $("game-fields").hidden = false; $("sim-count-wrap").hidden = true; $("pass").value = "preview-passphrase-0000"; $("hotkey").value = "Pause"; }
  return Promise.resolve(sample[cmd]);
}
