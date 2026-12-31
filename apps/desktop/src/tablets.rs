//! The tablet connection in the app: what the server needs from it, and the commands of the SETUP
//! page and the settings window. The server itself is `glassorb-hub-server`.

use std::path::Path;
use std::sync::Arc;

use glassorb_hub_core::Link;
use glassorb_hub_server::{Asset, Host, Tablets, TabletsView, DEFAULT_PORT};
use tauri::{AppHandle, State};

use crate::{lock, release_version, App};

struct TabletHost {
    app: Arc<App>,
    handle: AppHandle,
}

impl Host for TabletHost {
    fn link(&self) -> &Link {
        &self.app.link
    }

    /// Only what changes the look of the panel; no path, no port, no passphrase.
    fn panel_settings(&self) -> serde_json::Value {
        let settings = lock(&self.app.settings);
        serde_json::json!({
            "theme": settings.theme,
            "topBar": settings.top_bar,
            "hyperspace": settings.hyperspace,
            "autoPage": settings.auto_page,
            "autoPageOff": settings.auto_page_off,
            // One device speaks at a time: a tablet that has no own choice only does without the panel here.
            "alertSound": settings.alert_sound && !settings.show_panel,
            "alertVolume": settings.alert_volume,
            "alertVoice": settings.alert_voice,
            "version": release_version(),
            "commit": option_env!("GLASSORB_BUILD").unwrap_or("local"),
        })
    }

    fn asset(&self, path: &str) -> Option<Asset> {
        let asset = self.handle.asset_resolver().get(path.to_owned())?;
        Some(Asset { bytes: asset.bytes, mime: asset.mime_type })
    }
}

pub fn create(handle: &AppHandle, app: &Arc<App>, file: &Path) -> Tablets {
    let host = TabletHost { app: Arc::clone(app), handle: handle.clone() };
    Tablets::new(Arc::new(host), file, DEFAULT_PORT)
}

#[tauri::command]
pub async fn get_tablets(tablets: State<'_, Tablets>) -> Result<TabletsView, ()> {
    Ok(tablets.view())
}

/// TABLET CONNECTION. The first time, Windows asks whether the app may be reached from the network.
#[tauri::command]
pub async fn set_tablets_on(tablets: State<'_, Tablets>, on: bool) -> Result<(), String> {
    tablets.set_on(on).await
}

/// Opens a pairing for one tablet: a new QR code, valid for two minutes.
#[tauri::command]
pub async fn offer_tablet(tablets: State<'_, Tablets>) -> Result<(), ()> {
    tablets.open_offer();
    Ok(())
}

#[tauri::command]
pub async fn close_tablet_offer(tablets: State<'_, Tablets>) -> Result<(), ()> {
    tablets.close_offer();
    Ok(())
}

#[tauri::command]
pub async fn next_tablet_address(tablets: State<'_, Tablets>) -> Result<(), String> {
    tablets.next_address()
}

#[tauri::command]
pub async fn set_tablet_controls(tablets: State<'_, Tablets>, id: String, controls: bool) -> Result<(), String> {
    tablets.set_controls(&id, controls)
}

#[tauri::command]
pub async fn remove_tablet(tablets: State<'_, Tablets>, id: String) -> Result<(), String> {
    tablets.remove(&id)
}
