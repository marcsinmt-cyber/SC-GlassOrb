//! Safety net for the panel: a tap must never take the keyboard focus from the game.
//!
//! The panel is created non-activating (`focusable(false)`, Windows style `WS_EX_NOACTIVATE`),
//! and that alone kept the focus with the game in technical test 1. This module adds the two
//! extra measures of the test's "hardened" mode, for the case that Windows, WebView2 or another
//! PC behaves differently:
//!
//! 1. The panel answers "do not activate" when Windows asks whether a touch or a click may
//!    activate it (`WM_POINTERACTIVATE`, `WM_MOUSEACTIVATE`).
//! 2. If the panel becomes the active window anyway, the focus goes straight back to the window
//!    that was active before (normally the game).
//!
//! Nothing here sends anything to the game: it only decides which window is the active one.
//! See `docs/tests/T1-touch-focus.md`.

use std::sync::atomic::{AtomicIsize, Ordering};

use tauri::WebviewWindow;
use windows::core::BOOL;
use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, WPARAM};
use windows::Win32::System::Threading::GetCurrentThreadId;
use windows::Win32::UI::Accessibility::{SetWinEventHook, HWINEVENTHOOK};
use windows::Win32::UI::Shell::{DefSubclassProc, SetWindowSubclass};
use windows::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, EnumChildWindows, GetClassNameW, GetMessageW, GetWindow,
    GetWindowTextLengthW, GetWindowThreadProcessId, IsWindow, IsWindowVisible, SetForegroundWindow, TranslateMessage,
    EVENT_SYSTEM_FOREGROUND, GW_OWNER, MSG, WINEVENT_OUTOFCONTEXT, WM_MOUSEACTIVATE,
};

/// Sent to an inactive window when a touch or pen contact goes down on it.
const WM_POINTERACTIVATE: u32 = 0x024B;
/// Answer to `WM_MOUSEACTIVATE` and `WM_POINTERACTIVATE`: do not activate, keep the input.
const MA_NOACTIVATE: isize = 3;
const PA_NOACTIVATE: isize = 3;
const SUBCLASS_ID: usize = 0x474F; // "GO"

/// The panel's top-level window.
static PANEL: AtomicIsize = AtomicIsize::new(0);
/// The last active window that is a real window and not the panel: where the focus goes back to.
static PREVIOUS: AtomicIsize = AtomicIsize::new(0);

/// Window classes of the Windows task switcher (Alt+Tab) and similar short-lived shell windows.
/// They are the "active window" for a moment, but the focus must never be handed back to them.
const TRANSIENT_CLASSES: [&str; 6] = [
    "XamlExplorerHostIslandWindow",
    "MultitaskingViewFrame",
    "TaskSwitcherWnd",
    "TaskSwitcherOverlayWnd",
    "ForegroundStaging",
    "ApplicationManager_DesktopShellWindow",
];

/// Whether a window is a place to hand the focus back to: visible, with a title, and not one
/// of the shell's short-lived windows.
fn is_real_window(has_title: bool, visible: bool, class: &str) -> bool {
    has_title && visible && !TRANSIENT_CLASSES.contains(&class)
}

/// Installs both measures for the panel. Call once, on the thread that created the window.
pub fn install(panel: &WebviewWindow) {
    let Ok(handle) = panel.hwnd() else {
        return;
    };
    let hwnd = HWND(handle.0 as _);
    PANEL.store(hwnd.0 as isize, Ordering::SeqCst);
    unsafe {
        let _ = SetWindowSubclass(hwnd, Some(refuse_activation), SUBCLASS_ID, 0);
        // The child windows of this process pass the question up to the panel; hook them too.
        // WebView2 creates further child windows in its own processes, which cannot be hooked.
        let _ = EnumChildWindows(Some(hwnd), Some(hook_child), LPARAM(0));
    }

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
        // Windows delivers the hook through this thread's message queue.
        let mut msg = MSG::default();
        while GetMessageW(&mut msg, None, 0, 0).0 > 0 {
            let _ = TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    });
}

unsafe extern "system" fn hook_child(child: HWND, _: LPARAM) -> BOOL {
    let mut pid = 0u32;
    let thread = GetWindowThreadProcessId(child, Some(&mut pid));
    if pid == std::process::id() && thread == GetCurrentThreadId() {
        let _ = SetWindowSubclass(child, Some(refuse_activation), SUBCLASS_ID, 0);
    }
    BOOL(1)
}

unsafe extern "system" fn refuse_activation(
    hwnd: HWND,
    msg: u32,
    wparam: WPARAM,
    lparam: LPARAM,
    _id: usize,
    _data: usize,
) -> LRESULT {
    match msg {
        WM_MOUSEACTIVATE => LRESULT(MA_NOACTIVATE),
        WM_POINTERACTIVATE => LRESULT(PA_NOACTIVATE),
        _ => DefSubclassProc(hwnd, msg, wparam, lparam),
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
    if hwnd.0.is_null() {
        return;
    }
    if hwnd.0 as isize == PANEL.load(Ordering::SeqCst) {
        // The panel became the active window although it should not: give the focus back.
        let previous = HWND(PREVIOUS.load(Ordering::SeqCst) as _);
        if !previous.0.is_null() && IsWindow(Some(previous)).as_bool() {
            let _ = SetForegroundWindow(previous);
        }
        return;
    }

    // A dialog of the panel (file dialog on the SETUP page) is not a place to return to: when it
    // closes, Windows activates the panel, and the focus then goes back to the game.
    let owner = GetWindow(hwnd, GW_OWNER).unwrap_or_default();
    if !owner.0.is_null() && owner.0 as isize == PANEL.load(Ordering::SeqCst) {
        return;
    }

    let mut class = [0u16; 128];
    let length = GetClassNameW(hwnd, &mut class).max(0) as usize;
    let class = String::from_utf16_lossy(&class[..length]);
    let has_title = GetWindowTextLengthW(hwnd) > 0;
    if is_real_window(has_title, IsWindowVisible(hwnd).as_bool(), &class) {
        PREVIOUS.store(hwnd.0 as isize, Ordering::SeqCst);
    }
}
