// Test panel logic. Talks to the Rust side through Tauri; falls back to a
// stand-alone preview when opened in a normal browser.
const tauri = window.__TAURI__;
const invoke = tauri ? tauri.core.invoke : async (cmd) => previewInvoke(cmd);
const listen = tauri ? tauri.event.listen : async () => {};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const state = {
  mode: 1,
  // Counters per window mode, so one photo at the end shows the whole result.
  perMode: { 1: newCounters(), 2: newCounters(), 3: newCounters() },
  holdStart: 0,
  holdTimer: 0,
  fingers: [false, false],
  bothSeen: false,
  log: [],
};

function newCounters() {
  return { taps: 0, took: 0, back: 0 };
}

function previewInvoke(cmd) {
  if (cmd === "get_state") {
    return { mode: 1, display: { index: 0, count: 1, width: 1920, height: 720, scale: 1 }, build: "browser preview" };
  }
  if (cmd === "get_diagnostics") return { mouseActivateSeen: 0, pointerActivateSeen: 0 };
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
    const took = row.querySelector(".took");
    took.textContent = counters.took;
    took.classList.toggle("bad", counters.took > 0);
    took.classList.toggle("good", counters.took === 0 && counters.taps > 0);
    if (mode === 3) row.querySelector(".back").textContent = counters.back;
  }
  $("#both").textContent = state.bothSeen ? "yes" : "not yet";
  $("#log").innerHTML = "";
  for (const entry of state.log) {
    const item = document.createElement("li");
    item.textContent = entry.text;
    item.classList.toggle("own", entry.own);
    $("#log").appendChild(item);
  }
}

function showDisplay(display) {
  if (!display) return;
  $("#display").textContent =
    `Display ${display.index + 1} of ${display.count} · ${display.width}×${display.height} · scale ${Math.round(display.scale * 100)} %`;
}

function clock() {
  return new Date().toLocaleTimeString("en-GB", { hour12: false });
}

// ---------- input helpers ----------

// Calls onDown / onUp for mouse, touch and pen alike. A release outside the
// button still ends the press, because the pointer is captured.
function press(element, onDown, onUp) {
  const active = new Set();
  element.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    element.setPointerCapture(event.pointerId);
    active.add(event.pointerId);
    element.classList.add("pressed");
    $("#input-type").textContent = event.pointerType || "unknown";
    if (onDown) onDown(event);
  });
  const end = (event, cancelled) => {
    if (!active.delete(event.pointerId)) return;
    if (active.size === 0) element.classList.remove("pressed");
    const box = element.getBoundingClientRect();
    const inside =
      event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
    if (onUp) onUp(event, inside && !cancelled);
  };
  element.addEventListener("pointerup", (event) => end(event, false));
  element.addEventListener("pointercancel", (event) => end(event, true));
}

function tapAction(element, action) {
  press(element, null, (_event, completed) => {
    if (completed) action();
  });
}

// ---------- wiring ----------

tapAction($("#tap"), () => {
  state.perMode[state.mode].taps += 1;
  render();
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
  () => {
    clearInterval(state.holdTimer);
    $("#hold").querySelector(".label").textContent = "HOLD";
    $("#hold-time").textContent = `${((performance.now() - state.holdStart) / 1000).toFixed(1)} s`;
  },
);

$$(".finger").forEach((pad) => {
  const index = Number(pad.dataset.finger);
  press(
    pad,
    () => {
      state.fingers[index] = true;
      if (state.fingers[0] && state.fingers[1]) state.bothSeen = true;
      render();
    },
    () => {
      state.fingers[index] = false;
    },
  );
});

$$(".mode").forEach((button) => {
  tapAction(button, async () => {
    try {
      state.mode = await invoke("set_mode", { mode: Number(button.dataset.mode) }) ?? Number(button.dataset.mode);
    } catch (error) {
      addLog(`mode change failed: ${error}`, true);
    }
    render();
  });
});

tapAction($("#btn-display"), async () => showDisplay(await invoke("next_display")));
tapAction($("#btn-close"), () => invoke("close_app"));
tapAction($("#btn-reset"), async () => {
  state.perMode = { 1: newCounters(), 2: newCounters(), 3: newCounters() };
  state.bothSeen = false;
  state.log = [];
  $("#hold-time").textContent = "0.0 s";
  await invoke("reset_diagnostics");
  render();
});

function addLog(text, own) {
  state.log.unshift({ text: `${clock()}  ${text}`, own });
  state.log.length = Math.min(state.log.length, 6);
}

let firstReport = true;
listen("foreground", (event) => {
  const { title, own, handedBack, mode } = event.payload;
  $("#active-title").textContent = own ? "this panel" : title;
  $(".active").classList.toggle("own", own);
  if (firstReport) {
    // The state at start is shown but not counted.
    firstReport = false;
    render();
    return;
  }
  if (own) {
    state.perMode[mode].took += 1;
    if (handedBack) state.perMode[mode].back += 1;
    addLog(handedBack ? "panel took focus → handed back" : "panel took focus", true);
  } else {
    addLog(`→ ${title}`, false);
  }
  render();
});

// No text selection, context menu or drag from long presses.
window.addEventListener("contextmenu", (event) => event.preventDefault());
window.addEventListener("dragstart", (event) => event.preventDefault());

async function refreshDiagnostics() {
  const diagnostics = await invoke("get_diagnostics");
  if (!diagnostics) return;
  $("#diag-mouse").textContent = diagnostics.mouseActivateSeen;
  $("#diag-pointer").textContent = diagnostics.pointerActivateSeen;
}

(async () => {
  const initial = await invoke("get_state");
  state.mode = initial.mode;
  $("#build").textContent = initial.build;
  showDisplay(initial.display);
  render();
  await invoke("report_foreground");
  setInterval(refreshDiagnostics, 500);
})();
