//! Technical test 1 (spike): a touch panel window that does not take focus from the game.
//!
//! The panel offers three window modes that are compared next to the running game:
//!
//! 1. Normal    – ordinary window, takes focus on every tap (control).
//! 2. No-focus  – Tauri's built-in `focusable: false` (`WS_EX_NOACTIVATE` on Windows).
//! 3. Hardened  – mode 2, plus the window refuses activation requests
//!                (`WM_MOUSEACTIVATE`, `WM_POINTERACTIVATE`) and hands the focus back
//!                at once if it is taken anyway.
//!
//! The app does not connect to the game, does not use the network and sends no actions.
//! See `docs/tests/T1-touch-focus.md`.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::sync::atomic::{AtomicU32, AtomicU64, AtomicU8, AtomicUsize, Ordering};
use std::sync::OnceLock;
use std::time::Instant;

use serde::Serialize;
use tauri::{AppHandle, PhysicalPosition, PhysicalSize, WebviewWindow};

/// Size of the first target display (12.3 inch, 24:9).
const PANEL_WIDTH: u32 = 1920;
const PANEL_HEIGHT: u32 = 720;

/// Window modes: 1 normal, 2 no-focus, 3 hardened.
const MODE_NORMAL: u8 = 1;
const MODE_HARDENED: u8 = 3;

/// Current window mode, read by the Windows hooks.
static MODE: AtomicU8 = AtomicU8::new(MODE_NORMAL);
/// Mode the window was created in (set by the start option, see `start_mode_from_args`).
static START_MODE: AtomicU8 = AtomicU8::new(MODE_NORMAL);
/// Index of the display the panel sits on.
static DISPLAY: AtomicUsize = AtomicUsize::new(0);
/// Activation requests seen by the window procedure (diagnostics).
static MOUSE_ACTIVATE_SEEN: AtomicU32 = AtomicU32::new(0);
static POINTER_ACTIVATE_SEEN: AtomicU32 = AtomicU32::new(0);
/// When the panel last became the active window, in ms since start (0 = never).
static LAST_TAKEN_MS: AtomicU64 = AtomicU64::new(0);
/// When the window mode was last switched, in ms since start (0 = never).
static LAST_SWITCH_MS: AtomicU64 = AtomicU64::new(0);

/// A focus change this close after a mode switch is attributed to the switch, not to a tap.
const SWITCH_WINDOW_MS: u64 = 500;
/// Slack around a tap when matching it with a focus change.
const TAP_MARGIN_MS: u64 = 250;

/// Milliseconds since the app started; never 0, so 0 can mean "never".
fn now_ms() -> u64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_millis() as u64 + 1
}

#[derive(Serialize, Clone)]
#[serde(rename_all = "camelCase")]
struct DisplayInfo {
    index: usize,
    count: usize,
    width: u32,
    height: u32,
    scale: f64,
}

#[derive(Serialize, Clone)]
#[serde(rename_all = "camelCase")]
struct PanelState {
    mode: u8,
    /// Mode the window was created in. 2 or 3 means it was non-activating from the start.
    start_mode: u8,
    display: DisplayInfo,
    build: &'static str,
}

#[derive(Serialize, Clone)]
#[serde(rename_all = "camelCase")]
struct Diagnostics {
    mouse_activate_seen: u32,
    pointer_activate_seen: u32,
    /// Whether the panel window carries `WS_EX_NOACTIVATE` right now (read back from Windows).
    no_activate: Option<bool>,
    /// The window that is active right now, asked from Windows directly.
    active: ActiveWindow,
}

/// What Windows says about the active (foreground) window at one moment.
#[derive(Serialize, Clone, Default)]
#[serde(rename_all = "camelCase")]
struct ActiveWindow {
    title: String,
    class: String,
    /// The active window is this panel.
    own: bool,
    /// The active window is a real application window, not the task switcher,
    /// another short-lived shell window or nothing at all.
    real: bool,
}

#[derive(Serialize, Clone)]
#[serde(rename_all = "camelCase")]
struct TapVerdict {
    /// `kept`, `taken`, `already_active` or `no_real_window`.
    verdict: &'static str,
    /// The window that was active when the tap was judged.
    active: ActiveWindow,
}

/// Moves the panel to the top-left corner of the given display and sizes it to
/// 1920×720 physical pixels, or to the display size if the display is smaller.
fn place_on_display(window: &WebviewWindow, index: usize) -> Result<DisplayInfo, String> {
    let monitors = window.available_monitors().map_err(|e| e.to_string())?;
    if monitors.is_empty() {
        return Err("no display found".into());
    }
    let index = index % monitors.len();
    let monitor = &monitors[index];
    let origin = *monitor.position();
    let width = monitor.size().width.min(PANEL_WIDTH);
    let height = monitor.size().height.min(PANEL_HEIGHT);

    // Move first: crossing to a display with another scale factor resizes the window.
    window
        .set_position(PhysicalPosition::new(origin.x, origin.y))
        .map_err(|e| e.to_string())?;
    window
        .set_size(PhysicalSize::new(width, height))
        .map_err(|e| e.to_string())?;
    window
        .set_position(PhysicalPosition::new(origin.x, origin.y))
        .map_err(|e| e.to_string())?;

    DISPLAY.store(index, Ordering::SeqCst);
    Ok(DisplayInfo {
        index,
        count: monitors.len(),
        width: monitor.size().width,
        height: monitor.size().height,
        scale: monitor.scale_factor(),
    })
}

/// Picks the display for the first start: a 1920×720 display if one is connected,
/// otherwise the display the window was opened on.
fn initial_display(window: &WebviewWindow) -> usize {
    let Ok(monitors) = window.available_monitors() else {
        return 0;
    };
    if let Some(index) = monitors
        .iter()
        .position(|m| m.size().width == PANEL_WIDTH && m.size().height == PANEL_HEIGHT)
    {
        return index;
    }
    if let Ok(Some(current)) = window.current_monitor() {
        if let Some(index) = monitors
            .iter()
            .position(|m| m.position() == current.position())
        {
            return index;
        }
    }
    0
}

#[tauri::command]
fn get_state(window: WebviewWindow) -> Result<PanelState, String> {
    Ok(PanelState {
        mode: MODE.load(Ordering::SeqCst),
        start_mode: START_MODE.load(Ordering::SeqCst),
        display: place_on_display(&window, DISPLAY.load(Ordering::SeqCst))?,
        build: option_env!("GLASSORB_BUILD").unwrap_or("local build"),
    })
}

#[tauri::command]
fn set_mode(window: WebviewWindow, mode: u8) -> Result<u8, String> {
    if !(MODE_NORMAL..=MODE_HARDENED).contains(&mode) {
        return Err(format!("unknown window mode {mode}"));
    }
    LAST_SWITCH_MS.store(now_ms(), Ordering::SeqCst);
    // Modes 2 and 3 both use Tauri's built-in option; mode 3 adds the Windows hooks.
    window
        .set_focusable(mode == MODE_NORMAL)
        .map_err(|e| e.to_string())?;
    MODE.store(mode, Ordering::SeqCst);

    #[cfg(windows)]
    {
        let target = window.clone();
        window
            .run_on_main_thread(move || {
                win::install_activation_guard(&target);
                // Mode 3 does not rely on Tauri alone: set the style itself if it is missing.
                if mode == MODE_HARDENED {
                    win::ensure_no_activate();
                }
            })
            .map_err(|e| e.to_string())?;
        // The click on the mode button may have made the panel the active window.
        // Give the focus back, so that the test starts with the other window active.
        if mode != MODE_NORMAL {
            win::return_focus_if_panel_active();
        }
    }
    LAST_SWITCH_MS.store(now_ms(), Ordering::SeqCst);
    Ok(mode)
}

/// Judges one finished tap: did the other window keep the focus?
///
/// `press_ms` is the time from finger down until this call. The active window is
/// asked from Windows at this moment, so the verdict does not depend on the order
/// in which focus events arrived. Verdicts:
///
/// - `taken`: the panel became the active window during the tap.
/// - `already_active`: the panel was the active window before the tap; the tap proves nothing.
/// - `no_real_window`: no real application window is active (for example right after
///   Alt+Tab); the tap proves nothing.
/// - `kept`: another real window is active and stayed active.
#[tauri::command]
fn classify_tap(press_ms: u64) -> TapVerdict {
    let tap_start = now_ms().saturating_sub(press_ms + TAP_MARGIN_MS);
    let taken_at = LAST_TAKEN_MS.load(Ordering::SeqCst);
    let active = active_window();
    let verdict = if taken_at != 0 && taken_at >= tap_start {
        "taken"
    } else if active.own {
        "already_active"
    } else if !active.real {
        "no_real_window"
    } else {
        "kept"
    };
    TapVerdict { verdict, active }
}

fn active_window() -> ActiveWindow {
    #[cfg(windows)]
    {
        win::active_window()
    }
    #[cfg(not(windows))]
    {
        ActiveWindow::default()
    }
}

/// Writes the report text next to the EXE (or to the temp folder) and returns the path.
#[tauri::command]
fn save_report(text: String) -> Result<String, String> {
    const NAME: &str = "glassorb-touch-test-report.txt";
    let beside_exe = std::env::current_exe()
        .ok()
        .and_then(|exe| exe.parent().map(|dir| dir.join(NAME)));
    let candidates = beside_exe
        .into_iter()
        .chain(std::iter::once(std::env::temp_dir().join(NAME)));
    let mut last_error = String::from("no folder to write to");
    for path in candidates {
        match std::fs::write(&path, &text) {
            Ok(()) => return Ok(path.display().to_string()),
            Err(error) => last_error = format!("{}: {error}", path.display()),
        }
    }
    Err(last_error)
}

#[tauri::command]
fn next_display(window: WebviewWindow) -> Result<DisplayInfo, String> {
    place_on_display(&window, DISPLAY.load(Ordering::SeqCst) + 1)
}

#[tauri::command]
fn get_diagnostics() -> Diagnostics {
    #[cfg(windows)]
    let no_activate = win::panel_is_no_activate();
    #[cfg(not(windows))]
    let no_activate = None;
    Diagnostics {
        mouse_activate_seen: MOUSE_ACTIVATE_SEEN.load(Ordering::Relaxed),
        pointer_activate_seen: POINTER_ACTIVATE_SEEN.load(Ordering::Relaxed),
        no_activate,
        active: active_window(),
    }
}

#[tauri::command]
fn reset_diagnostics() {
    MOUSE_ACTIVATE_SEEN.store(0, Ordering::Relaxed);
    POINTER_ACTIVATE_SEEN.store(0, Ordering::Relaxed);
}

/// Sends the current active window to the panel again (used when the page has loaded).
#[tauri::command]
fn report_foreground() {
    #[cfg(windows)]
    win::report_current_foreground();
}

#[tauri::command]
fn close_app(app: AppHandle) {
    app.exit(0);
}

/// Start options: `--no-focus` creates the window in mode 2, `--hardened` in mode 3.
/// The window is then non-activating from the first moment, as it would be in the
/// real app, instead of being switched while it runs.
fn start_mode_from_args() -> u8 {
    let mut mode = MODE_NORMAL;
    for arg in std::env::args().skip(1) {
        match arg.as_str() {
            "--no-focus" => mode = 2,
            "--hardened" => mode = MODE_HARDENED,
            _ => {}
        }
    }
    mode
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![
            get_state,
            set_mode,
            classify_tap,
            save_report,
            next_display,
            get_diagnostics,
            reset_diagnostics,
            report_foreground,
            close_app
        ])
        .setup(|app| {
            let start_mode = start_mode_from_args();
            MODE.store(start_mode, Ordering::SeqCst);
            START_MODE.store(start_mode, Ordering::SeqCst);
            let focusable = start_mode == MODE_NORMAL;

            // The window is created here, not from the config file, so that it can be
            // non-activating from the start.
            let window = tauri::WebviewWindowBuilder::new(
                app,
                "panel",
                tauri::WebviewUrl::App("index.html".into()),
            )
            .title("GlassOrb Touch Test")
            .inner_size(1280.0, 480.0)
            .decorations(false)
            .resizable(false)
            .maximizable(false)
            .shadow(false)
            .drag_and_drop(false)
            .focusable(focusable)
            .focused(focusable)
            .build()?;
            let index = initial_display(&window);
            // A failure here is not fatal: the panel then stays where Windows put it.
            let _ = place_on_display(&window, index);

            #[cfg(windows)]
            {
                win::install_activation_guard(&window);
                if start_mode == MODE_HARDENED {
                    win::ensure_no_activate();
                }
                win::start_focus_monitor(app.handle().clone());
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running the touch test panel");
}

/// Windows-specific parts: focus monitor and activation guard.
#[cfg(windows)]
mod win {
    use std::sync::atomic::{AtomicIsize, Ordering};
    use std::sync::OnceLock;

    use serde::Serialize;
    use tauri::{AppHandle, Emitter, WebviewWindow};
    use windows::core::BOOL;
    use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, WPARAM};
    use windows::Win32::System::Threading::GetCurrentThreadId;
    use windows::Win32::UI::Accessibility::{SetWinEventHook, HWINEVENTHOOK};
    use windows::Win32::UI::Shell::{DefSubclassProc, SetWindowSubclass};
    use windows::Win32::UI::WindowsAndMessaging::{
        DispatchMessageW, EnumChildWindows, GetClassNameW, GetForegroundWindow, GetMessageW,
        GetWindowLongPtrW, GetWindowTextW, GetWindowThreadProcessId, IsWindowVisible,
        SetForegroundWindow, SetWindowLongPtrW, TranslateMessage, EVENT_SYSTEM_FOREGROUND,
        GWL_EXSTYLE, MSG, WINEVENT_OUTOFCONTEXT, WM_MOUSEACTIVATE, WS_EX_NOACTIVATE,
    };

    use super::{
        now_ms, ActiveWindow, LAST_SWITCH_MS, LAST_TAKEN_MS, MODE, MODE_HARDENED,
        MOUSE_ACTIVATE_SEEN, POINTER_ACTIVATE_SEEN, SWITCH_WINDOW_MS,
    };

    /// Sent to an inactive window when a touch or pen contact goes down on it.
    const WM_POINTERACTIVATE: u32 = 0x024B;
    /// Answers to `WM_MOUSEACTIVATE` and `WM_POINTERACTIVATE`: do not activate, keep the input.
    const MA_NOACTIVATE: isize = 3;
    const PA_NOACTIVATE: isize = 3;
    const SUBCLASS_ID: usize = 0x474F; // "GO"

    /// Window classes of the Windows task switcher (Alt+Tab) and similar short-lived
    /// shell windows. They become the "active window" for a moment but are no real target.
    const TRANSIENT_CLASSES: [&str; 6] = [
        "XamlExplorerHostIslandWindow",
        "MultitaskingViewFrame",
        "TaskSwitcherWnd",
        "TaskSwitcherOverlayWnd",
        "ForegroundStaging",
        "ApplicationManager_DesktopShellWindow",
    ];

    static APP: OnceLock<AppHandle> = OnceLock::new();
    /// Last active real window that does not belong to this app (normally the game).
    static LAST_EXTERNAL: AtomicIsize = AtomicIsize::new(0);
    /// The panel's own top-level window.
    static PANEL_HWND: AtomicIsize = AtomicIsize::new(0);

    /// Reads title, class and kind of a window.
    unsafe fn describe(hwnd: HWND) -> ActiveWindow {
        if hwnd.0.is_null() {
            return ActiveWindow {
                title: "(no active window)".into(),
                ..Default::default()
            };
        }
        let mut pid = 0u32;
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        let own = pid == std::process::id();

        let mut buffer = [0u16; 256];
        let length = GetWindowTextW(hwnd, &mut buffer).max(0) as usize;
        let title = String::from_utf16_lossy(&buffer[..length]);
        let length = GetClassNameW(hwnd, &mut buffer).max(0) as usize;
        let class = String::from_utf16_lossy(&buffer[..length]);

        let real = !own
            && !title.is_empty()
            && IsWindowVisible(hwnd).as_bool()
            && !TRANSIENT_CLASSES.contains(&class.as_str());
        ActiveWindow {
            title: if title.is_empty() {
                "(window without title)".into()
            } else {
                title
            },
            class,
            own,
            real,
        }
    }

    /// The active window, asked from Windows right now.
    pub fn active_window() -> ActiveWindow {
        unsafe { describe(GetForegroundWindow()) }
    }

    /// Whether the panel window carries `WS_EX_NOACTIVATE`, read back from Windows.
    pub fn panel_is_no_activate() -> Option<bool> {
        let hwnd = PANEL_HWND.load(Ordering::SeqCst);
        if hwnd == 0 {
            return None;
        }
        let style = unsafe { GetWindowLongPtrW(HWND(hwnd as _), GWL_EXSTYLE) };
        Some(style & WS_EX_NOACTIVATE.0 as isize != 0)
    }

    /// Sets `WS_EX_NOACTIVATE` directly if it is not set yet. Runs on the window's thread.
    pub fn ensure_no_activate() {
        let hwnd = PANEL_HWND.load(Ordering::SeqCst);
        if hwnd == 0 {
            return;
        }
        unsafe {
            let hwnd = HWND(hwnd as _);
            let style = GetWindowLongPtrW(hwnd, GWL_EXSTYLE);
            if style & WS_EX_NOACTIVATE.0 as isize == 0 {
                SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE.0 as isize);
            }
        }
    }

    #[derive(Serialize, Clone)]
    #[serde(rename_all = "camelCase")]
    struct ForegroundEvent {
        /// Title of the window that is active now.
        title: String,
        /// Window class of that window.
        class: String,
        /// True if the active window is this panel.
        own: bool,
        /// True if it is a real application window (not the task switcher or similar).
        real: bool,
        /// True if mode 3 handed the focus back to the previous window.
        handed_back: bool,
        /// Window mode at the moment of the change.
        mode: u8,
        /// True if the change happened right after a mode switch.
        during_switch: bool,
    }

    /// Starts a thread that is told by Windows about every change of the active window.
    pub fn start_focus_monitor(app: AppHandle) {
        let _ = APP.set(app);
        std::thread::spawn(|| unsafe {
            let _hook = SetWinEventHook(
                EVENT_SYSTEM_FOREGROUND,
                EVENT_SYSTEM_FOREGROUND,
                None,
                Some(on_foreground_change),
                0,
                0,
                WINEVENT_OUTOFCONTEXT,
            );
            // The hook is delivered through this thread's message queue. The state at
            // start is sent when the page asks for it (`report_foreground`).
            let mut msg = MSG::default();
            while GetMessageW(&mut msg, None, 0, 0).as_bool() {
                let _ = TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
        });
    }

    pub fn report_current_foreground() {
        unsafe { report(GetForegroundWindow()) }
    }

    /// Hands the focus to the last real other window if the panel is the active window.
    pub fn return_focus_if_panel_active() {
        unsafe {
            let previous = LAST_EXTERNAL.load(Ordering::SeqCst);
            if describe(GetForegroundWindow()).own && previous != 0 {
                let _ = SetForegroundWindow(HWND(previous as _));
            }
        }
    }

    unsafe extern "system" fn on_foreground_change(
        _hook: HWINEVENTHOOK,
        _event: u32,
        hwnd: HWND,
        _id_object: i32,
        _id_child: i32,
        _thread: u32,
        _time: u32,
    ) {
        report(hwnd);
    }

    unsafe fn report(hwnd: HWND) {
        if hwnd.0.is_null() {
            return;
        }
        let window = describe(hwnd);
        let mode = MODE.load(Ordering::SeqCst);
        let now = now_ms();
        let switched_at = LAST_SWITCH_MS.load(Ordering::SeqCst);
        let during_switch = switched_at != 0 && now.saturating_sub(switched_at) <= SWITCH_WINDOW_MS;

        let mut handed_back = false;
        if window.own {
            if !during_switch {
                LAST_TAKEN_MS.store(now, Ordering::SeqCst);
            }
            if mode == MODE_HARDENED {
                let previous = LAST_EXTERNAL.load(Ordering::SeqCst);
                if previous != 0 {
                    handed_back = SetForegroundWindow(HWND(previous as _)).as_bool();
                }
            }
        } else if window.real {
            // Only real windows are remembered as the place to hand the focus back to.
            LAST_EXTERNAL.store(hwnd.0 as isize, Ordering::SeqCst);
        }

        if let Some(app) = APP.get() {
            let _ = app.emit(
                "foreground",
                ForegroundEvent {
                    title: window.title,
                    class: window.class,
                    own: window.own,
                    real: window.real,
                    handed_back,
                    mode,
                    during_switch,
                },
            );
        }
    }

    /// Hooks the window procedure of the panel and of its child windows in this process.
    /// Must run on the thread that owns the window. Calling it again is harmless.
    pub fn install_activation_guard(window: &WebviewWindow) {
        let Ok(handle) = window.hwnd() else {
            return;
        };
        let hwnd = HWND(handle.0 as _);
        PANEL_HWND.store(hwnd.0 as isize, Ordering::SeqCst);
        unsafe {
            let _ = SetWindowSubclass(hwnd, Some(guard_proc), SUBCLASS_ID, 0);
            let _ = EnumChildWindows(Some(hwnd), Some(guard_child), LPARAM(0));
        }
    }

    unsafe extern "system" fn guard_child(child: HWND, _: LPARAM) -> BOOL {
        // WebView2 creates further child windows in its own processes; those cannot be hooked.
        let mut pid = 0u32;
        let thread = GetWindowThreadProcessId(child, Some(&mut pid));
        if pid == std::process::id() && thread == GetCurrentThreadId() {
            let _ = SetWindowSubclass(child, Some(guard_proc), SUBCLASS_ID, 0);
        }
        BOOL(1)
    }

    unsafe extern "system" fn guard_proc(
        hwnd: HWND,
        msg: u32,
        wparam: WPARAM,
        lparam: LPARAM,
        _id: usize,
        _data: usize,
    ) -> LRESULT {
        let hardened = MODE.load(Ordering::SeqCst) == MODE_HARDENED;
        match msg {
            WM_MOUSEACTIVATE => {
                MOUSE_ACTIVATE_SEEN.fetch_add(1, Ordering::Relaxed);
                if hardened {
                    return LRESULT(MA_NOACTIVATE);
                }
            }
            WM_POINTERACTIVATE => {
                POINTER_ACTIVATE_SEEN.fetch_add(1, Ordering::Relaxed);
                if hardened {
                    return LRESULT(PA_NOACTIVATE);
                }
            }
            _ => {}
        }
        DefSubclassProc(hwnd, msg, wparam, lparam)
    }
}
