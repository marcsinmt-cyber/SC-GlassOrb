//! Technical test 2 (spike): the test window around the telemetry link.
//!
//! The window shows what `glassorb-link-spike` reads from the game or the simulator and
//! forwards two kinds of player input to it: a click on the send button and a press of the key
//! chosen in the panel. Nothing else can send an action. See `docs/tests/T2-telemetry-link.md`.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use glassorb_link_spike::{ActionInfo, PlayerInput, Snapshot, Source, TelemetryLink, DEFAULT_PORT};
use serde::Serialize;
use tauri::{AppHandle, Manager, State};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

const REPORT_FILE: &str = "glassorb-telemetry-test-report.txt";

/// The keys the panel offers. Each is rarely bound in the game and has no modifier that the
/// game reads on its own, except the last one for keyboards without the first two.
const HOTKEYS: &[&str] = &["Pause", "ScrollLock", "Control+Shift+F12"];

/// Commit the EXE was built from; set by the build workflow.
fn build_id() -> &'static str {
    option_env!("GLASSORB_BUILD").unwrap_or("dev")
}

struct App {
    link: TelemetryLink,
    /// The action chosen in the panel; the key sends this one.
    selected: Mutex<String>,
    /// The chosen key is held down. One press is one action, however long it is held.
    key_down: AtomicBool,
    /// The window was created so that a click or tap does not make it the active window.
    no_focus: bool,
}

type Shared<'a> = State<'a, Arc<App>>;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Info {
    build: &'static str,
    no_focus: bool,
    default_port: u16,
}

/// The folder of the EXE: the report and recordings are written next to it.
fn output_dir() -> PathBuf {
    std::env::current_exe()
        .ok()
        .and_then(|exe| exe.parent().map(PathBuf::from))
        .unwrap_or_else(|| PathBuf::from("."))
}

#[tauri::command]
async fn info(app: Shared<'_>) -> Result<Info, ()> {
    Ok(Info {
        build: build_id(),
        no_focus: app.no_focus,
        default_port: DEFAULT_PORT,
    })
}

#[tauri::command]
async fn snapshot(app: Shared<'_>) -> Result<Snapshot, ()> {
    Ok(app.link.snapshot())
}

#[tauri::command]
async fn actions(app: Shared<'_>) -> Result<Vec<ActionInfo>, ()> {
    Ok(app.link.actions())
}

#[tauri::command]
async fn connect(app: Shared<'_>, source: String, port: u16, passphrase: String) -> Result<(), String> {
    let source = match source.as_str() {
        "simulator" => Source::Simulator,
        _ => Source::Game { port, passphrase },
    };
    app.link.connect(source).await
}

#[tauri::command]
async fn disconnect(app: Shared<'_>) -> Result<(), ()> {
    app.link.disconnect().await;
    Ok(())
}

#[tauri::command]
async fn select_action(app: Shared<'_>, name: String) -> Result<(), ()> {
    *app.selected.lock().unwrap_or_else(std::sync::PoisonError::into_inner) = name;
    Ok(())
}

/// The send button was pressed: one action goes to the game.
#[tauri::command]
async fn send_action(app: Shared<'_>, name: String) -> Result<(), String> {
    let note = format!("active window: {}", active_window());
    app.link
        .send_action(&name, PlayerInput::Button, Some(&note))
        .await
        .map(|_| ())
}

/// Chooses the key that sends the selected action, or none with an empty `key`.
#[tauri::command]
async fn set_hotkey(handle: AppHandle, app: Shared<'_>, key: String) -> Result<(), String> {
    let shortcuts = handle.global_shortcut();
    shortcuts.unregister_all().map_err(|error| error.to_string())?;
    app.key_down.store(false, Ordering::SeqCst);
    if key.is_empty() {
        app.link.note("key switched off", false);
        return Ok(());
    }
    if !HOTKEYS.contains(&key.as_str()) {
        return Err(format!("{key} is not one of the offered keys"));
    }
    match shortcuts.register(key.as_str()) {
        Ok(()) => {
            app.link.note(format!("key {key} now sends the selected action"), false);
            Ok(())
        }
        Err(error) => {
            let message = format!("key {key} cannot be used: {error}");
            app.link.note(message.clone(), true);
            Err(message)
        }
    }
}

#[tauri::command]
async fn capture_toggle(app: Shared<'_>) -> Result<(), String> {
    if app.link.is_recording() {
        app.link.stop_recording();
        Ok(())
    } else {
        app.link.start_recording(&output_dir()).map(|_| ())
    }
}

/// The text on the clipboard, for the Paste button next to the passphrase field.
#[tauri::command]
async fn clipboard_text(app: Shared<'_>) -> Result<String, String> {
    let text = arboard::Clipboard::new().and_then(|mut clipboard| clipboard.get_text());
    text.map_err(|error| {
        app.link.note(format!("the clipboard holds no text ({error})"), true);
        error.to_string()
    })
}

#[tauri::command]
async fn save_report(app: Shared<'_>) -> Result<String, String> {
    let path = output_dir().join(REPORT_FILE);
    let report = app.link.report(build_id());
    match std::fs::write(&path, report) {
        Ok(()) => {
            app.link.note(format!("report saved: {}", path.display()), false);
            Ok(path.display().to_string())
        }
        Err(error) => {
            let message = format!("report not saved, {} cannot be written: {error}", path.display());
            app.link.note(message.clone(), true);
            Err(message)
        }
    }
}

#[tauri::command]
async fn close(handle: AppHandle, app: Shared<'_>) -> Result<(), ()> {
    // Closes a running recording properly before the process ends.
    app.link.disconnect().await;
    handle.exit(0);
    Ok(())
}

/// The chosen key was pressed or released, wherever the keyboard focus is.
fn on_hotkey(handle: &AppHandle, state: ShortcutState) {
    let app = Arc::clone(handle.state::<Arc<App>>().inner());
    match state {
        ShortcutState::Released => app.key_down.store(false, Ordering::SeqCst),
        ShortcutState::Pressed => {
            // A held key repeats; only the first press counts.
            if app.key_down.swap(true, Ordering::SeqCst) {
                return;
            }
            let name = app
                .selected
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner)
                .clone();
            if name.is_empty() {
                app.link.note("key pressed, but no action is selected", true);
                return;
            }
            let note = format!("active window: {}", active_window());
            tauri::async_runtime::spawn(async move {
                let _ = app.link.send_action(&name, PlayerInput::Key, Some(&note)).await;
            });
        }
    }
}

/// The title of the window that has the keyboard focus, for the log line of a sent action.
/// It answers the question whether an action arrives while the game is or is not the active
/// window. The title is not stored anywhere else.
#[cfg(windows)]
fn active_window() -> String {
    use windows::Win32::System::Threading::GetCurrentProcessId;
    use windows::Win32::UI::WindowsAndMessaging::{
        GetForegroundWindow, GetWindowTextW, GetWindowThreadProcessId,
    };

    unsafe {
        let hwnd = GetForegroundWindow();
        if hwnd.0.is_null() {
            return "none".to_owned();
        }
        let mut process = 0u32;
        GetWindowThreadProcessId(hwnd, Some(&mut process));
        if process == GetCurrentProcessId() {
            return "this panel".to_owned();
        }
        let mut buffer = [0u16; 256];
        let length = GetWindowTextW(hwnd, &mut buffer).max(0) as usize;
        match String::from_utf16_lossy(&buffer[..length]) {
            title if title.is_empty() => "untitled window".to_owned(),
            title => title,
        }
    }
}

#[cfg(not(windows))]
fn active_window() -> String {
    "unknown".to_owned()
}

fn main() {
    let no_focus = std::env::args().any(|arg| arg == "--no-focus");
    let app = Arc::new(App {
        link: TelemetryLink::new(),
        selected: Mutex::new(String::new()),
        key_down: AtomicBool::new(false),
        no_focus,
    });

    tauri::Builder::default()
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|handle, _shortcut, event| on_hotkey(handle, event.state()))
                .build(),
        )
        .manage(app)
        .invoke_handler(tauri::generate_handler![
            info,
            snapshot,
            actions,
            connect,
            disconnect,
            select_action,
            send_action,
            set_hotkey,
            capture_toggle,
            clipboard_text,
            save_report,
            close
        ])
        .on_window_event(|window, event| {
            // Closing with the title bar ends the process; finish a running recording first.
            if matches!(event, tauri::WindowEvent::CloseRequested { .. }) {
                window.state::<Arc<App>>().link.stop_recording();
            }
        })
        .setup(move |app| {
            // The window is created here, not from the config file, so that it can be
            // non-activating from the first moment (result of technical test 1).
            let window = tauri::WebviewWindowBuilder::new(
                app,
                "panel",
                tauri::WebviewUrl::App("index.html".into()),
            )
            .title("GlassOrb Telemetry Test")
            .inner_size(1280.0, 480.0)
            .min_inner_size(960.0, 360.0)
            .drag_and_drop(false)
            .focusable(!no_focus)
            .focused(!no_focus)
            .build()?;

            // 24:9 like the first target display, as wide as the screen allows up to 1920 px.
            if let Ok(Some(monitor)) = window.current_monitor() {
                let width = monitor.size().width.min(1920) as f64 * 0.98;
                let _ = window.set_size(tauri::PhysicalSize::new(width, width * 0.375));
                let _ = window.center();
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running the telemetry test window");
}
