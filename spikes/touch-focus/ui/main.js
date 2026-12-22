// Test panel logic. Talks to the Rust side through Tauri; falls back to a
// stand-alone preview when opened in a normal browser.
const tauri = window.__TAURI__;
const invoke = tauri ? tauri.core.invoke : async (cmd) => previewInvoke(cmd);
const listen = tauri ? tauri.event.listen : async () => {};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const MODE_NAMES = { 1: "1 Normal", 2: "2 No-focus", 3: "3 Hardened" };
// Wait this long after a tap before judging it, so that a late focus change is still seen.
const JUDGE_DELAY_MS = 150;
const LOG_LINES_SHOWN = 8;
const LOG_LINES_KEPT = 1000;

const state = {
  mode: 1,
  // Mode the window was created in; 2 or 3 means non-activating from the start.
  startMode: 1,
  build: "–",
  display: null,
  // Counters per window mode, so one photo at the end shows the whole result.
  perMode: { 1: newCounters(), 2: newCounters(), 3: newCounters() },
  // The active window as Windows reports it right now (polled, not derived from events).
  active: { title: "–", class: "", own: false, real: true },
  noActivate: null,
  holdStart: 0,
  holdTimer: 0,
  fingers: [false, false],
  bothSeen: false,
  inputTypes: new Set(),
  log: [],
  diagnostics: { mouseActivateSeen: 0, pointerActivateSeen: 0 },
};

function newCounters() {
  // taps: all taps · kept / taken / invalid: verdict per tap · events: every time the
  // panel became the active window, whatever caused it · back: focus handed back.
  return { taps: 0, kept: 0, taken: 0, invalid: 0, events: 0, back: 0 };
}

function previewInvoke(cmd) {
  if (cmd === "get_state") {
    return {
      mode: 1,
      startMode: 1,
      display: { index: 0, count: 1, width: 1920, height: 720, scale: 1 },
      build: "browser preview",
    };
  }
  const active = { title: "Preview window", class: "Preview", own: false, real: true };
  if (cmd === "get_diagnostics") return { mouseActivateSeen: 0, pointerActivateSeen: 0, noActivate: null, active };
  if (cmd === "classify_tap") return { verdict: "kept", active };
  return null;
}

// ---------- rendering ----------

function render() {
  $$(".mode").forEach((button) => button.classList.toggle("on", Number(button.dataset.mode) === state.mode));
  $("#tap-count").textContent = state.perMode[state.mode].taps;
  for (const mode of [1, 2, 3]) {
    const row = $(`tr[data-row="${mode}"]`);
    const counters = state.perMode[mode];
    row.classList.toggle("current", mode === state.mode);
    row.querySelector(".taps").textContent = counters.taps;
    const kept = row.querySelector(".kept");
    kept.textContent = counters.kept;
    kept.classList.toggle("good", counters.kept > 0 && counters.taken === 0);
    const taken = row.querySelector(".taken");
    taken.textContent = counters.taken;
    taken.classList.toggle("bad", counters.taken > 0);
    const invalid = row.querySelector(".invalid");
    invalid.textContent = counters.invalid;
    invalid.classList.toggle("some", counters.invalid > 0);
    if (mode === 3) row.querySelector(".back").textContent = counters.back;
  }
  const active = state.active;
  $("#active-title").textContent = active.own ? "this panel" : active.title;
  $(".active").classList.toggle("own", active.own || !active.real);
  $("#active-warn").hidden = active.real && !active.own;
  $("#active-warn").textContent = active.own
    ? "Taps do not count now. Click into the game first."
    : "No real window is active (task switcher or similar). Taps do not count now.";
  $("#style-state").textContent = state.noActivate === null ? "–" : state.noActivate ? "on" : "off";
  $("#both").textContent = state.bothSeen ? "yes" : "not yet";
  $("#log").innerHTML = "";
  const visible = state.log.filter((entry) => !entry.quiet);
  for (const entry of visible.slice(-LOG_LINES_SHOWN).reverse()) {
    const item = document.createElement("li");
    item.textContent = entry.text;
    item.classList.toggle("own", entry.own);
    $("#log").appendChild(item);
  }
}

function showDisplay(display) {
  if (!display) return;
  state.display = display;
  $("#display").textContent =
    `Display ${display.index + 1} of ${display.count} · ${display.width}×${display.height} · scale ${Math.round(display.scale * 100)} %`;
}

function describe(window) {
  return `${window.title} {${window.class}}`;
}

function clock() {
  const now = new Date();
  const time = now.toLocaleTimeString("en-GB", { hour12: false });
  return `${time}.${String(now.getMilliseconds()).padStart(3, "0")}`;
}

// `quiet` entries go into the saved report only, not onto the panel.
function addLog(text, { own = false, quiet = false, mode = state.mode } = {}) {
  state.log.push({ text: `${clock()}  [${mode}] ${text}`, own, quiet });
  if (state.log.length > LOG_LINES_KEPT) state.log.shift();
}

// ---------- input helpers ----------

// Calls onDown / onUp for mouse, touch and pen alike. A release outside the
// button still ends the press, because the pointer is captured.
function press(element, onDown, onUp) {
  const active = new Map();
  element.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    element.setPointerCapture(event.pointerId);
    active.set(event.pointerId, performance.now());
    element.classList.add("pressed");
    const type = event.pointerType || "unknown";
    state.inputTypes.add(type);
    $("#input-type").textContent = type;
    if (onDown) onDown(event);
  });
  const end = (event, cancelled) => {
    if (!active.has(event.pointerId)) return;
    const downAt = active.get(event.pointerId);
    active.delete(event.pointerId);
    if (active.size === 0) element.classList.remove("pressed");
    const box = element.getBoundingClientRect();
    const inside =
      event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
    if (onUp) onUp(event, inside && !cancelled, downAt);
  };
  element.addEventListener("pointerup", (event) => end(event, false));
  element.addEventListener("pointercancel", (event) => end(event, true));
}

function tapAction(element, action) {
  press(element, null, (event, completed, downAt) => {
    if (completed) action(event, downAt);
  });
}

// ---------- wiring ----------

tapAction($("#tap"), (event, downAt) => {
  const mode = state.mode;
  const counters = state.perMode[mode];
  counters.taps += 1;
  const number = counters.taps;
  const type = event.pointerType || "unknown";
  render();
  // Judge the tap a moment later, so that a late focus change is still seen.
  setTimeout(async () => {
    const pressMs = Math.round(performance.now() - downAt);
    let result;
    try {
      result = await invoke("classify_tap", { pressMs });
    } catch (error) {
      addLog(`tap ${number}: could not be judged (${error})`, { own: true, mode });
      counters.invalid += 1;
      render();
      return;
    }
    const { verdict, active } = result;
    if (verdict === "taken") counters.taken += 1;
    else if (verdict === "kept") counters.kept += 1;
    else counters.invalid += 1;
    const words = {
      kept: `focus kept, active window: ${describe(active)}`,
      taken: "FOCUS TAKEN",
      already_active: "not valid, panel was already active",
      no_real_window: `not valid, no real window was active: ${describe(active)}`,
    };
    addLog(`tap ${number} (${type}): ${words[verdict] ?? verdict}`, { quiet: true, mode });
    render();
  }, JUDGE_DELAY_MS);
});

press(
  $("#hold"),
  () => {
    state.holdStart = performance.now();
    clearInterval(state.holdTimer);
    $("#hold").querySelector(".label").textContent = "HELD";
    state.holdTimer = setInterval(() => {
      $("#hold-time").textContent = `${((performance.now() - state.holdStart) / 1000).toFixed(1)} s`;
    }, 50);
  },
  (event) => {
    clearInterval(state.holdTimer);
    const seconds = ((performance.now() - state.holdStart) / 1000).toFixed(1);
    $("#hold").querySelector(".label").textContent = "HOLD";
    $("#hold-time").textContent = `${seconds} s`;
    addLog(`hold (${event.pointerType || "unknown"}): ${seconds} s`, { quiet: true });
  },
);

$$(".finger").forEach((pad) => {
  const index = Number(pad.dataset.finger);
  press(
    pad,
    () => {
      state.fingers[index] = true;
      if (state.fingers[0] && state.fingers[1] && !state.bothSeen) {
        state.bothSeen = true;
        addLog("two fingers at once: yes", { quiet: true });
      }
      render();
    },
    () => {
      state.fingers[index] = false;
    },
  );
});

$$(".mode").forEach((button) => {
  tapAction(button, async () => {
    const wanted = Number(button.dataset.mode);
    try {
      state.mode = (await invoke("set_mode", { mode: wanted })) ?? wanted;
      await refreshDiagnostics();
      const style = state.noActivate === null ? "unknown" : state.noActivate ? "on" : "off";
      addLog(`mode set to ${MODE_NAMES[state.mode]}, non-activating style: ${style}`, { quiet: true });
    } catch (error) {
      addLog(`mode change failed: ${error}`, { own: true });
    }
    render();
  });
});

tapAction($("#btn-display"), async () => showDisplay(await invoke("next_display")));
tapAction($("#btn-close"), () => invoke("close_app"));
tapAction($("#btn-reset"), async () => {
  state.perMode = { 1: newCounters(), 2: newCounters(), 3: newCounters() };
  state.bothSeen = false;
  state.inputTypes.clear();
  state.log = [];
  $("#hold-time").textContent = "0.0 s";
  await invoke("reset_diagnostics");
  render();
});

tapAction($("#btn-report"), async () => {
  try {
    const path = await invoke("save_report", { text: buildReport() });
    addLog(`report saved: ${path ?? "(preview only)"}`);
  } catch (error) {
    addLog(`report could not be saved: ${error}`, { own: true });
  }
  render();
});

function buildReport() {
  const lines = [];
  lines.push("GlassOrb Touch Test – report");
  lines.push(`Saved: ${new Date().toString()}`);
  lines.push(`Build: ${state.build}`);
  lines.push(
    state.startMode === 1
      ? "Started as: 1 Normal (modes 2 and 3 were switched on while running)"
      : `Started as: ${MODE_NAMES[state.startMode]} (window non-activating from the start)`,
  );
  if (state.display) {
    const d = state.display;
    lines.push(`Display: ${d.index + 1} of ${d.count}, ${d.width}x${d.height}, scale ${Math.round(d.scale * 100)} %`);
  }
  lines.push(`Input types seen: ${[...state.inputTypes].join(", ") || "none"}`);
  lines.push(`Two fingers at once: ${state.bothSeen ? "yes" : "not seen"}`);
  lines.push(
    `Activation requests seen: mouse ${state.diagnostics.mouseActivateSeen}, touch ${state.diagnostics.pointerActivateSeen}`,
  );
  lines.push(`Non-activating style now: ${state.noActivate === null ? "unknown" : state.noActivate ? "on" : "off"}`);
  lines.push("");
  lines.push("Mode          Taps  Kept  Taken  NotValid  FocusEvents  HandedBack");
  for (const mode of [1, 2, 3]) {
    const c = state.perMode[mode];
    const cells = [c.taps, c.kept, c.taken, c.invalid, c.events, mode === 3 ? c.back : "-"];
    const widths = [4, 4, 5, 8, 11, 10];
    lines.push(`${MODE_NAMES[mode].padEnd(12)}  ${cells.map((cell, i) => String(cell).padStart(widths[i])).join("  ")}`);
  }
  lines.push("");
  lines.push("Kept = another real window was active and stayed active during the tap.");
  lines.push("Taken = the panel became the active window during the tap.");
  lines.push("NotValid = the panel was already the active window, or no real window was active");
  lines.push("           (for example right after Alt+Tab); the tap proves nothing.");
  lines.push("FocusEvents = every time the panel became the active window, whatever caused it.");
  lines.push("");
  lines.push("Log (time, [window mode], event):");
  for (const entry of state.log) lines.push(entry.text);
  return lines.join("\r\n") + "\r\n";
}

let firstReport = true;
listen("foreground", (event) => {
  const { title, own, handedBack, mode, duringSwitch } = event.payload;
  const windowClass = event.payload.class;
  if (firstReport) {
    // The state at start is shown but not counted.
    firstReport = false;
    addLog(own ? "start: panel is the active window" : `start: active window is ${title} {${windowClass}}`, {
      quiet: true,
      mode,
    });
    render();
    return;
  }
  if (own) {
    const note = duringSwitch ? " (mode switch)" : "";
    if (!duringSwitch) state.perMode[mode].events += 1;
    if (handedBack) state.perMode[mode].back += 1;
    addLog(`panel took focus${note}${handedBack ? " → handed back" : ""}`, { own: true, mode });
  } else {
    addLog(`→ ${title} {${windowClass}}`, { mode });
  }
  render();
});

// No text selection, context menu or drag from long presses.
window.addEventListener("contextmenu", (event) => event.preventDefault());
window.addEventListener("dragstart", (event) => event.preventDefault());

async function refreshDiagnostics() {
  const diagnostics = await invoke("get_diagnostics");
  if (!diagnostics) return;
  state.diagnostics = diagnostics;
  state.noActivate = diagnostics.noActivate ?? null;
  if (diagnostics.active) state.active = diagnostics.active;
  $("#diag-mouse").textContent = diagnostics.mouseActivateSeen;
  $("#diag-pointer").textContent = diagnostics.pointerActivateSeen;
  render();
}

(async () => {
  const initial = await invoke("get_state");
  state.mode = initial.mode;
  state.startMode = initial.startMode ?? 1;
  state.build = initial.build;
  $("#build").textContent =
    state.startMode === 1 ? initial.build : `${initial.build} · started as ${MODE_NAMES[state.startMode]}`;
  addLog(`started as ${MODE_NAMES[state.startMode]}`, { quiet: true });
  showDisplay(initial.display);
  render();
  await invoke("report_foreground");
  await refreshDiagnostics();
  setInterval(refreshDiagnostics, 250);
})();
