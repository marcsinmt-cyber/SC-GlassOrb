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

use std::sync::atomic::{AtomicU32, AtomicU8, AtomicUsize, Ordering};

use serde::Serialize;
use tauri::{AppHandle, Manager, PhysicalPosition, PhysicalSize, WebviewWindow};

/// Size of the first target display (12.3 inch, 24:9).
const PANEL_WIDTH: u32 = 1920;
const PANEL_HEIGHT: u32 = 720;

/// Window modes: 1 normal, 2 no-focus, 3 hardened.
const MODE_NORMAL: u8 = 1;
const MODE_HARDENED: u8 = 3;

/// Current window mode, read by the Windows hooks.
static MODE: AtomicU8 = AtomicU8::new(MODE_NORMAL);
/// Index of the display the panel sits on.
static DISPLAY: AtomicUsize = AtomicUsize::new(0);
/// Activation requests seen by the window procedure (diagnostics).
static MOUSE_ACTIVATE_SEEN: AtomicU32 = AtomicU32::new(0);
static POINTER_ACTIVATE_SEEN: AtomicU32 = AtomicU32::new(0);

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
    display: DisplayInfo,
    build: &'static str,
}

#[derive(Serialize, Clone)]
#[serde(rename_all = "camelCase")]
struct Diagnostics {
    mouse_activate_seen: u32,
    pointer_activate_seen: u32,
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
        display: place_on_display(&window, DISPLAY.load(Ordering::SeqCst))?,
        build: option_env!("GLASSORB_BUILD").unwrap_or("local build"),
    })
}

#[tauri::command]
fn set_mode(window: WebviewWindow, mode: u8) -> Result<u8, String> {
    if !(MODE_NORMAL..=MODE_HARDENED).contains(&mode) {
        return Err(format!("unknown window mode {mode}"));
    }
    // Modes 2 and 3 both use Tauri's built-in option; mode 3 adds the Windows hooks.
    window
        .set_focusable(mode == MODE_NORMAL)
        .map_err(|e| e.to_string())?;
    MODE.store(mode, Ordering::SeqCst);

    #[cfg(windows)]
    {
        let target = window.clone();
        window
            .run_on_main_thread(move || win::install_activation_guard(&target))
            .map_err(|e| e.to_string())?;
    }
    Ok(mode)
}

#[tauri::command]
fn next_display(window: WebviewWindow) -> Result<DisplayInfo, String> {
    place_on_display(&window, DISPLAY.load(Ordering::SeqCst) + 1)
}

#[tauri::command]
fn get_diagnostics() -> Diagnostics {
    Diagnostics {
        mouse_activate_seen: MOUSE_ACTIVATE_SEEN.load(Ordering::Relaxed),
        pointer_activate_seen: POINTER_ACTIVATE_SEEN.load(Ordering::Relaxed),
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

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![
            get_state,
            set_mode,
            next_display,
            get_diagnostics,
            reset_diagnostics,
            report_foreground,
            close_app
        ])
        .setup(|app| {
            let window = app
                .get_webview_window("panel")
                .ok_or("panel window missing")?;
            let index = initial_display(&window);
            // A failure here is not fatal: the panel then stays where Windows put it.
            let _ = place_on_display(&window, index);

            #[cfg(windows)]
            {
                win::install_activation_guard(&window);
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
        DispatchMessageW, EnumChildWindows, GetForegroundWindow, GetMessageW, GetWindowTextW,
        GetWindowThreadProcessId, SetForegroundWindow, TranslateMessage, EVENT_SYSTEM_FOREGROUND,
        MSG, WINEVENT_OUTOFCONTEXT, WM_MOUSEACTIVATE,
    };

    use super::{MODE, MODE_HARDENED, MOUSE_ACTIVATE_SEEN, POINTER_ACTIVATE_SEEN};

    /// Sent to an inactive window when a touch or pen contact goes down on it.
    const WM_POINTERACTIVATE: u32 = 0x024B;
    /// Answers to `WM_MOUSEACTIVATE` and `WM_POINTERACTIVATE`: do not activate, keep the input.
    const MA_NOACTIVATE: isize = 3;
    const PA_NOACTIVATE: isize = 3;
    const SUBCLASS_ID: usize = 0x474F; // "GO"

    static APP: OnceLock<AppHandle> = OnceLock::new();
    /// Last active window that does not belong to this app (normally the game).
    static LAST_EXTERNAL: AtomicIsize = AtomicIsize::new(0);

    #[derive(Serialize, Clone)]
    #[serde(rename_all = "camelCase")]
    struct ForegroundEvent {
        /// Title of the window that is active now.
        title: String,
        /// True if the active window is this panel.
        own: bool,
        /// True if mode 3 handed the focus back to the previous window.
        handed_back: bool,
        /// Window mode at the moment of the change.
        mode: u8,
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
        let mut pid = 0u32;
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        let own = pid == std::process::id();
        let mode = MODE.load(Ordering::SeqCst);

        let mut handed_back = false;
        if own {
            if mode == MODE_HARDENED {
                let previous = LAST_EXTERNAL.load(Ordering::SeqCst);
                if previous != 0 {
                    handed_back = SetForegroundWindow(HWND(previous as _)).as_bool();
                }
            }
        } else {
            LAST_EXTERNAL.store(hwnd.0 as isize, Ordering::SeqCst);
        }

        let mut buffer = [0u16; 256];
        let length = GetWindowTextW(hwnd, &mut buffer).max(0) as usize;
        let mut title = String::from_utf16_lossy(&buffer[..length]);
        if title.is_empty() {
            title = "(window without title)".into();
        }

        if let Some(app) = APP.get() {
            let _ = app.emit(
                "foreground",
                ForegroundEvent {
                    title,
                    own,
                    handed_back,
                    mode,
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
