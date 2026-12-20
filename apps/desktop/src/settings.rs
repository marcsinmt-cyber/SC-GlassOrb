//! The settings file and the passphrase store.
//!
//! Settings are a small JSON file in the app's configuration folder. The passphrase is never in
//! that file: it is kept in the Windows Credential Manager.

use std::path::{Path, PathBuf};

use glassorb_hub_core::DEFAULT_PORT;
use serde::{Deserialize, Serialize};

/// Which data source runs.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SourceKind {
    /// The game on this computer.
    Game,
    /// The simulator with the built-in invented flight.
    Demo,
    /// The simulator with a recording.
    Replay,
}

/// What the settings window edits. Unknown or missing fields fall back to the defaults, so an
/// older or newer settings file still loads.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", default)]
pub struct Settings {
    pub source: SourceKind,
    pub port: u16,
    pub replay_path: Option<PathBuf>,
    pub replay_repeat: bool,
    pub always_on_top: bool,
    /// Name of the screen the panel uses; `None`: chosen automatically.
    pub screen: Option<String>,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            // The first start shows the demo flight: it needs neither the game nor a passphrase.
            source: SourceKind::Demo,
            port: DEFAULT_PORT,
            replay_path: None,
            replay_repeat: true,
            always_on_top: true,
            screen: None,
        }
    }
}

impl Settings {
    /// Reads the file. `None` when there is none yet (first start) or it cannot be read.
    pub fn load(path: &Path) -> Option<Self> {
        let text = std::fs::read_to_string(path).ok()?;
        serde_json::from_str(&text).ok()
    }

    pub fn save(&self, path: &Path) -> Result<(), String> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir).map_err(|e| format!("{} cannot be created: {e}", dir.display()))?;
        }
        let text = serde_json::to_string_pretty(self).map_err(|e| e.to_string())?;
        std::fs::write(path, text).map_err(|e| format!("{} cannot be written: {e}", path.display()))
    }
}

/// The game's telemetry passphrase in the Windows Credential Manager
/// (shown there as "SC GlassOrb").
pub mod passphrase {
    const SERVICE: &str = "SC GlassOrb";
    const USER: &str = "game-telemetry-passphrase";

    fn entry() -> Result<keyring::Entry, String> {
        keyring::Entry::new(SERVICE, USER).map_err(|e| format!("The credential store cannot be used: {e}"))
    }

    pub fn get() -> Option<String> {
        entry().ok()?.get_password().ok().filter(|p| !p.trim().is_empty())
    }

    pub fn set(passphrase: &str) -> Result<(), String> {
        let passphrase = passphrase.trim();
        if passphrase.is_empty() {
            return Err("The passphrase is empty. Copy it from the game options.".to_owned());
        }
        entry()?
            .set_password(passphrase)
            .map_err(|e| format!("The passphrase cannot be stored: {e}"))
    }

    pub fn clear() -> Result<(), String> {
        match entry()?.delete_credential() {
            Ok(()) | Err(keyring::Error::NoEntry) => Ok(()),
            Err(e) => Err(format!("The passphrase cannot be removed: {e}")),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_file_with_missing_or_unknown_fields_still_loads() {
        let settings: Settings = serde_json::from_str(r#"{"source":"game","futureField":1}"#).unwrap();
        assert_eq!(settings.source, SourceKind::Game);
        assert_eq!(settings.port, DEFAULT_PORT);
        assert!(settings.always_on_top);
    }

    #[test]
    fn settings_round_trip_through_the_file_without_a_passphrase_field() {
        let path = std::env::temp_dir().join(format!("glassorb-settings-test-{}.json", std::process::id()));
        let settings = Settings {
            source: SourceKind::Replay,
            replay_path: Some(PathBuf::from("flight.sctcap")),
            screen: Some("DISPLAY2".to_owned()),
            ..Settings::default()
        };
        settings.save(&path).unwrap();
        let text = std::fs::read_to_string(&path).unwrap();
        assert!(!text.to_lowercase().contains("passphrase"));
        assert!(text.contains("\"replayPath\""));
        assert_eq!(Settings::load(&path), Some(settings));
        std::fs::remove_file(&path).ok();
    }

    #[test]
    fn no_file_means_first_start() {
        assert_eq!(Settings::load(Path::new("/nonexistent/glassorb/settings.json")), None);
    }
}
