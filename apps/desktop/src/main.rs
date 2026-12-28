//! SC GlassOrb: the Windows app around the hub core.
//!
//! Two windows: the **panel** (borderless, 1920 × 720, never takes the focus, so a tap leaves the
//! keyboard and stick with the game; its SETUP page has the settings for the finger) and the
//! **settings** window (an ordinary window with the same settings, for typing and for the time
//! the panel is hidden). A tray icon reaches both and quits the app.
//!
//! A game action is sent in one place only: the `tap_control` command, which the panel calls
//! when the player taps a control. It hands the tap to the action gateway of the hub core. A tap
//! on a paired tablet takes the same way (`glassorb-hub-server`).
//!
//! Unofficial fan-made tool, neither endorsed nor supported by RSI or CIG.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(windows)]
mod focus_guard;
mod passphrase;
mod tablets;

use std::path::PathBuf;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;

use glassorb_hub_core::link::{read_recording, replay_info};
use glassorb_hub_core::settings::{Settings, SourceKind};
use glassorb_hub_core::{AlertConfig, ControlId, Link, LinkState, PlayerInput, ReplayInfo, Source};
use glassorb_hub_server::Tablets;
use serde::Serialize;
use tauri::menu::{Menu, MenuItem};
use tauri::tray::TrayIconBuilder;
use tauri::{
    AppHandle, Emitter, Manager, PhysicalPosition, PhysicalSize, State, WebviewUrl, WebviewWindow,
    WebviewWindowBuilder,
};

/// The design size of the panel and the first target display.
const PANEL_W: u32 = 1920;
const PANEL_H: u32 = 720;
/// How often the windows get the state. The game sends about 20 frames per second.
const PUSH_INTERVAL: Duration = Duration::from_millis(50);
/// How long quitting waits for the connection to end.
const QUIT_WAIT: Duration = Duration::from_secs(2);
/// The SDK tag the app is built against (see `Cargo.toml` of the workspace).
const SDK_TAG: &str = "sc-5.0.4";

struct App {
    link: Link,
    settings: Mutex<Settings>,
    settings_path: PathBuf,
    /// What the chosen recording contains, or why it cannot be read; for the settings window.
    replay: Mutex<Option<Result<ReplayInfo, String>>>,
}

type Shared<'a> = State<'a, Arc<App>>;

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct ScreenInfo {
    name: String,
    label: String,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct AppInfo {
    /// The version number in a release build, none in a development build.
    version: Option<&'static str>,
    commit: &'static str,
    build_date: &'static str,
    sdk: &'static str,
    has_passphrase: bool,
    panel_visible: bool,
    screens: Vec<ScreenInfo>,
    replay: Option<ReplayInfo>,
    replay_error: Option<String>,
}

/// Only the release workflow builds a version (it sets `GLASSORB_RELEASE=1`). Every other build
/// is a development build and shows no version number, only "dev build" (scope R4).
fn release_version() -> Option<&'static str> {
    match option_env!("GLASSORB_RELEASE") {
        Some("1") => Some(env!("CARGO_PKG_VERSION")),
        _ => None,
    }
}

// ---------------------------------------------------------------- data source

/// Starts the data source of the current settings. On an error nothing runs and the panel
/// shows "not connected".
async fn start_link(app: &App) -> Result<(), String> {
    let settings = lock(&app.settings).clone();
    let source = match settings.source {
        SourceKind::Demo => Source::Demo,
        SourceKind::Replay => match settings.replay_path {
            Some(path) => Source::Replay { path, repeat: settings.replay_repeat },
            None => {
                app.link.stop().await;
                return Err("No recording is chosen.".to_owned());
            }
        },
        SourceKind::Game => match passphrase::get() {
            Some(passphrase) => Source::Game { port: settings.port, passphrase },
            None => {
                app.link.stop().await;
                return Err(
                    "No passphrase is stored yet. Copy it from the game options and press PASTE.".to_owned()
                );
            }
        },
    };
    app.link.start(source).await
}

/// Reads what the chosen recording contains, off the UI thread.
async fn inspect_replay(app: &App) {
    let path = lock(&app.settings).replay_path.clone();
    let result = match path {
        None => None,
        Some(path) => Some(
            tokio::task::spawn_blocking(move || read_recording(&path).map(|frames| replay_info(&frames)))
                .await
                .unwrap_or_else(|e| Err(format!("reading the recording failed: {e}"))),
        ),
    };
    *lock(&app.replay) = result;
}

// ---------------------------------------------------------------- windows

/// The screen for the panel: the chosen one; otherwise a 1920 × 720 screen if there is one (the
/// touch display), otherwise a screen that is not the primary one, otherwise the primary one.
fn panel_monitor(window: &WebviewWindow, wanted: Option<&str>) -> Option<tauri::Monitor> {
    let monitors = window.available_monitors().ok()?;
    let primary = window.primary_monitor().ok().flatten();
    let is_primary = |m: &tauri::Monitor| primary.as_ref().is_some_and(|p| p.position() == m.position());
    wanted
        .and_then(|name| monitors.iter().find(|m| m.name().map(String::as_str) == Some(name)))
        .or_else(|| monitors.iter().find(|m| *m.size() == PhysicalSize::new(PANEL_W, PANEL_H)))
        .or_else(|| monitors.iter().find(|m| !is_primary(m)))
        .or(primary.as_ref())
        .or(monitors.first())
        .cloned()
}

/// Puts the panel on its screen: 1920 × 720 where that fits, otherwise as wide as the screen
/// in the same 24:9 shape (the UI scales), centred.
fn place_panel(window: &WebviewWindow, settings: &Settings) {
    let _ = window.set_always_on_top(settings.always_on_top);
    let Some(monitor) = panel_monitor(window, settings.screen.as_deref()) else {
        return;
    };
    let (screen, origin) = (monitor.size(), monitor.position());
    let width = screen.width.min(PANEL_W);
    let height = ((u64::from(width) * u64::from(PANEL_H) / u64::from(PANEL_W)) as u32).min(screen.height);
    let x = origin.x + ((screen.width - width) / 2) as i32;
    let y = origin.y + ((screen.height - height) / 2) as i32;
    let _ = window.set_size(PhysicalSize::new(width, height));
    let _ = window.set_position(PhysicalPosition::new(x, y));
}

fn create_panel(handle: &AppHandle, settings: &Settings) -> tauri::Result<WebviewWindow> {
    // Created non-activating from the first moment and never switched later: that is the
    // variant that kept the focus in the other window in technical test 1.
    let window = WebviewWindowBuilder::new(handle, "panel", WebviewUrl::App("index.html".into()))
        .title("SC GlassOrb")
        .inner_size(f64::from(PANEL_W), f64::from(PANEL_H))
        .decorations(false)
        .resizable(false)
        .shadow(false)
        .drag_and_drop(false)
        .focusable(false)
        .focused(false)
        .always_on_top(settings.always_on_top)
        .visible(settings.show_panel)
        .build()?;
    place_panel(&window, settings);
    // Safety net on top of the non-activating style (technical test 1, "hardened" mode).
    #[cfg(windows)]
    focus_guard::install(&window);
    Ok(window)
}

fn show_settings(handle: &AppHandle) {
    if let Some(window) = handle.get_webview_window("settings") {
        let _ = window.unminimize();
        let _ = window.show();
        let _ = window.set_focus();
        return;
    }
    let built = WebviewWindowBuilder::new(handle, "settings", WebviewUrl::App("settings.html".into()))
        .title("SC GlassOrb · Settings")
        .inner_size(980.0, 660.0)
        .min_inner_size(860.0, 520.0)
        .drag_and_drop(false)
        .center()
        .build();
    if let Err(error) = built {
        eprintln!("the settings window cannot be opened: {error}");
    }
}

/// Shows or hides the panel on this PC and remembers it: whoever uses only a tablet does not want
/// the panel over the game after every start.
fn set_panel_shown(handle: &AppHandle, visible: bool) {
    if let Some(panel) = handle.get_webview_window("panel") {
        let _ = if visible { panel.show() } else { panel.hide() };
    }
    let app = handle.state::<Arc<App>>();
    let saved = {
        let mut settings = lock(&app.settings);
        settings.show_panel = visible;
        settings.save(&app.settings_path)
    };
    if let Err(error) = saved {
        eprintln!("the settings are not saved: {error}");
    }
    announce_settings(handle, &app);
}

// ---------------------------------------------------------------- commands

#[tauri::command]
async fn get_state(app: Shared<'_>) -> Result<LinkState, ()> {
    Ok(app.link.state())
}

/// A tap on a control of the panel: hands it to the action gateway, which sends at most one
/// action for it. `confirmed`: the player held the tile until the confirm time was up (for an
/// action that cannot be taken back). Only the panel window may call this; nothing else in the
/// app does.
#[tauri::command]
async fn tap_control(
    window: WebviewWindow,
    app: Shared<'_>,
    control: ControlId,
    confirmed: Option<bool>,
) -> Result<glassorb_hub_core::TapResult, String> {
    if window.label() != "panel" {
        return Err("Only the panel sends actions.".to_owned());
    }
    let input = if confirmed == Some(true) { PlayerInput::ConfirmedHold } else { PlayerInput::Tap };
    Ok(app.link.tap(control, input).await)
}

/// DISMISS on an alert: closes it here and on the tablets. Sends nothing.
#[tauri::command]
async fn dismiss_alert(app: Shared<'_>, id: String) -> Result<(), ()> {
    app.link.dismiss_alert(&id);
    Ok(())
}

#[tauri::command]
async fn get_settings(app: Shared<'_>) -> Result<Settings, ()> {
    Ok(lock(&app.settings).clone())
}

#[tauri::command]
async fn get_info(handle: AppHandle, app: Shared<'_>) -> Result<AppInfo, ()> {
    let panel = handle.get_webview_window("panel");
    let screens = panel
        .as_ref()
        .and_then(|p| p.available_monitors().ok())
        .unwrap_or_default()
        .iter()
        .enumerate()
        .filter_map(|(index, monitor)| {
            let name = monitor.name()?.clone();
            let size = monitor.size();
            Some(ScreenInfo {
                label: format!("Display {} · {} × {}", index + 1, size.width, size.height),
                name,
            })
        })
        .collect();
    let (replay, replay_error) = match lock(&app.replay).clone() {
        Some(Ok(info)) => (Some(info), None),
        Some(Err(error)) => (None, Some(error)),
        None => (None, None),
    };
    Ok(AppInfo {
        version: release_version(),
        commit: option_env!("GLASSORB_BUILD").unwrap_or("local"),
        build_date: option_env!("GLASSORB_BUILD_DATE").unwrap_or(""),
        sdk: SDK_TAG,
        has_passphrase: passphrase::get().is_some(),
        panel_visible: panel.and_then(|p| p.is_visible().ok()).unwrap_or(false),
        screens,
        replay,
        replay_error,
    })
}

/// Tells both windows and the tablets that the settings, the stored passphrase or the recording
/// changed, so the SETUP page and the settings window show the same.
fn announce_settings(handle: &AppHandle, app: &App) {
    let settings = lock(&app.settings).clone();
    let _ = handle.emit("settings", settings);
    handle.state::<Tablets>().settings_changed();
}

/// Saves the settings and applies them: screen, always on top and the data source.
#[tauri::command]
async fn apply_settings(handle: AppHandle, app: Shared<'_>, settings: Settings) -> Result<(), String> {
    let previous = std::mem::replace(&mut *lock(&app.settings), settings.clone());
    // First of all, so that switching "send actions to the game" off holds whatever follows.
    app.link.set_sending(settings.send_actions);
    app.link.set_alerts(AlertConfig::new(&settings));
    settings.save(&app.settings_path)?;
    // At once, so the panel follows the theme without waiting for the data source.
    announce_settings(&handle, &app);

    if let Some(panel) = handle.get_webview_window("panel") {
        if previous.screen != settings.screen || previous.always_on_top != settings.always_on_top {
            place_panel(&panel, &settings);
        }
    }
    if previous.replay_path != settings.replay_path {
        inspect_replay(&app).await;
        announce_settings(&handle, &app);
    }
    let source_changed = previous.source != settings.source
        || previous.port != settings.port
        || previous.replay_path != settings.replay_path
        || previous.replay_repeat != settings.replay_repeat;
    if source_changed {
        start_link(&app).await?;
    }
    Ok(())
}

/// Connects again with the current settings (TEST CONNECTION and RESTART).
#[tauri::command]
async fn reconnect(app: Shared<'_>) -> Result<(), String> {
    start_link(&app).await
}

/// Takes the passphrase from the clipboard into the Windows Credential Manager.
#[tauri::command]
async fn paste_passphrase(handle: AppHandle, app: Shared<'_>) -> Result<(), String> {
    let text = arboard::Clipboard::new()
        .and_then(|mut clipboard| clipboard.get_text())
        .map_err(|_| "The clipboard holds no text. Copy the passphrase in the game options first.".to_owned())?;
    passphrase::set(&text)?;
    announce_settings(&handle, &app);
    Ok(())
}

#[tauri::command]
async fn set_passphrase(handle: AppHandle, app: Shared<'_>, passphrase: String) -> Result<(), String> {
    passphrase::set(&passphrase)?;
    announce_settings(&handle, &app);
    Ok(())
}

#[tauri::command]
async fn clear_passphrase(handle: AppHandle, app: Shared<'_>) -> Result<(), String> {
    passphrase::clear()?;
    announce_settings(&handle, &app);
    if lock(&app.settings).source == SourceKind::Game {
        app.link.stop().await;
    }
    Ok(())
}

#[tauri::command]
async fn set_panel_visible(handle: AppHandle, visible: bool) -> Result<(), ()> {
    set_panel_shown(&handle, visible);
    Ok(())
}

/// SETTINGS WINDOW on the panel's SETUP page.
#[tauri::command]
async fn open_settings(handle: AppHandle) -> Result<(), ()> {
    show_settings(&handle);
    Ok(())
}

#[tauri::command]
async fn quit(handle: AppHandle) -> Result<(), ()> {
    end_app(&handle).await;
    Ok(())
}

/// Ends the app: the connection first, then everything. A connection that does not end in time
/// must not keep the app open.
async fn end_app(handle: &AppHandle) {
    handle.state::<Tablets>().stop().await;
    let _ = tokio::time::timeout(QUIT_WAIT, handle.state::<Arc<App>>().link.stop()).await;
    handle.exit(0);
}

// ---------------------------------------------------------------- start

/// The app icon in the size Windows shows in the tray (16 px at 100 % scaling). `icon.ico` has an
/// own drawing for the small sizes; the window icon (32 px and up) would be shrunk and get blurry.
#[cfg(windows)]
fn tray_icon() -> Option<tauri::image::Image<'static>> {
    use windows::Win32::UI::WindowsAndMessaging::{GetSystemMetrics, SM_CXSMICON};

    // SAFETY: a plain query without pointers; 0 means failure.
    let size = u32::try_from(unsafe { GetSystemMetrics(SM_CXSMICON) }).ok().filter(|size| *size > 0)?;
    tauri::image::Image::from_icon_resource(tauri::utils::platform::WINDOWS_APP_ICON_RESOURCE_ID, size, size).ok()
}

#[cfg(not(windows))]
fn tray_icon() -> Option<tauri::image::Image<'static>> {
    None
}

fn build_tray(handle: &AppHandle) -> tauri::Result<()> {
    let settings = MenuItem::with_id(handle, "settings", "Settings…", true, None::<&str>)?;
    let show = MenuItem::with_id(handle, "show", "Show panel", true, None::<&str>)?;
    let hide = MenuItem::with_id(handle, "hide", "Hide panel", true, None::<&str>)?;
    let quit = MenuItem::with_id(handle, "quit", "Quit SC GlassOrb", true, None::<&str>)?;
    let menu = Menu::with_items(handle, &[&settings, &show, &hide, &quit])?;
    let mut tray = TrayIconBuilder::with_id("main")
        .tooltip("SC GlassOrb (unofficial fan tool)")
        .menu(&menu)
        .on_menu_event(|handle, event| match event.id().as_ref() {
            "settings" => show_settings(handle),
            "show" => set_panel_shown(handle, true),
            "hide" => set_panel_shown(handle, false),
            "quit" => {
                let handle = handle.clone();
                tauri::async_runtime::spawn(async move { end_app(&handle).await });
            }
            _ => {}
        });
    if let Some(icon) = tray_icon().or_else(|| handle.default_window_icon().cloned()) {
        tray = tray.icon(icon);
    }
    tray.build(handle)?;
    Ok(())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|handle, _args, _cwd| show_settings(handle)))
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![
            get_state,
            tap_control,
            dismiss_alert,
            get_settings,
            get_info,
            apply_settings,
            reconnect,
            paste_passphrase,
            set_passphrase,
            clear_passphrase,
            set_panel_visible,
            open_settings,
            quit,
            tablets::get_tablets,
            tablets::set_tablets_on,
            tablets::offer_tablet,
            tablets::close_tablet_offer,
            tablets::next_tablet_address,
            tablets::set_tablet_controls,
            tablets::remove_tablet
        ])
        .setup(|tauri_app| {
            let handle = tauri_app.handle().clone();
            let settings_path = handle.path().app_config_dir()?.join("settings.json");
            let loaded = Settings::load(&settings_path);
            let first_start = loaded.is_none();
            let settings = loaded.unwrap_or_default();

            let app = Arc::new(App {
                link: Link::new(),
                settings: Mutex::new(settings.clone()),
                settings_path,
                replay: Mutex::new(None),
            });
            app.link.set_sending(settings.send_actions);
            app.link.set_alerts(AlertConfig::new(&settings));
            handle.manage(Arc::clone(&app));
            let tablets = tablets::create(&handle, &app, &handle.path().app_config_dir()?.join("tablets.json"));
            handle.manage(tablets.clone());

            create_panel(&handle, &settings)?;
            build_tray(&handle)?;

            // Connect in the background; whatever goes wrong shows in the settings window.
            let starter = Arc::clone(&app);
            let starter_handle = handle.clone();
            let nothing_shown = !settings.show_panel && !tablets.view().on;
            let publisher = tablets.clone();
            tauri::async_runtime::spawn(async move {
                tablets.start().await;
                inspect_replay(&starter).await;
                // The first start, or a source that cannot run, opens the settings window; so does a
                // start that would show nothing but the tray icon.
                if start_link(&starter).await.is_err() || first_start || nothing_shown {
                    show_settings(&starter_handle);
                }
            });

            // Push the state to both windows and to the tablets. Only reading happens here: the data never sends.
            let pusher = Arc::clone(&app);
            tauri::async_runtime::spawn(async move {
                let mut last: Option<LinkState> = None;
                let mut ticker = tokio::time::interval(PUSH_INTERVAL);
                loop {
                    ticker.tick().await;
                    let state = pusher.link.state();
                    if last.as_ref() != Some(&state) {
                        let _ = handle.emit("link-state", &state);
                        publisher.publish(&state);
                        last = Some(state);
                    }
                }
            });
            Ok(())
        })
        .on_window_event(|window, event| {
            // Closing the settings window leaves the app running with its panel and tray icon.
            // The panel has no close button; the app is quit with its hold-to-quit button, from the
            // tray menu or from the settings.
            if window.label() == "panel" {
                if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                    api.prevent_close();
                    set_panel_shown(window.app_handle(), false);
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("error while starting SC GlassOrb")
        .run(|_handle, event| {
            // Keep running without a visible window: the tray icon is still there.
            if let tauri::RunEvent::ExitRequested { api, code, .. } = event {
                if code.is_none() {
                    api.prevent_exit();
                }
            }
        });
}
