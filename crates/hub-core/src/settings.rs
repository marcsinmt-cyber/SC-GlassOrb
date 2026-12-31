//! The settings file: a small JSON file in the app's configuration folder.
//!
//! The passphrase is never in that file: the app keeps it in the Windows Credential Manager.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

use crate::link::DEFAULT_PORT;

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

/// The look of the panel. `Auto` picks the theme by the manufacturer of the ship the player is in.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Theme {
    Rsi,
    Anvil,
    Drake,
    Greys,
    Origin,
    /// Also for a theme this version does not know (a settings file of a newer version).
    #[default]
    #[serde(other)]
    Auto,
}

/// What the panel's SETUP page and the settings window edit. Unknown or missing fields fall back to the defaults, so an
/// older or newer settings file still loads.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", default)]
pub struct Settings {
    pub source: SourceKind,
    pub port: u16,
    pub replay_path: Option<PathBuf>,
    pub replay_repeat: bool,
    pub always_on_top: bool,
    /// The panel window is shown on this PC. Off for players who use only a tablet.
    pub show_panel: bool,
    /// Name of the screen the panel uses; `None`: chosen automatically.
    pub screen: Option<String>,
    /// "Send actions to the game". Off: the panel only displays.
    pub send_actions: bool,
    /// The panel's theme.
    pub theme: Theme,
    /// The performance values in the panel's top bar, by the id the UI gives them (`topBar.ts`).
    /// Plain text, so a value of a newer version does not make the file unreadable.
    pub top_bar: Vec<String>,
    /// The hyperspace effect behind the panel during a quantum jump.
    pub hyperspace: bool,
    /// The panel changes its page by itself, by what the player is doing.
    pub auto_page: bool,
    /// The situations that do not change the page, by the id the UI gives them (`autoPage.ts`).
    /// Plain text for the same reason as `top_bar`.
    pub auto_page_off: Vec<String>,
    /// Tones and speech of the alerts on this PC. A tablet decides for itself.
    pub alert_sound: bool,
    /// 10 to 100 %.
    pub alert_volume: u8,
    /// Whose voice speaks (`ui/src/lib/voices.ts`). Plain text for the same reason as `top_bar`.
    pub alert_voice: String,
    /// What differs from the rules as delivered: rule and output (`alertRules.json`). Plain text
    /// for the same reason as `top_bar`.
    pub alert_outputs: BTreeMap<String, String>,
    /// The limits the player changed, by their id.
    pub alert_limits: BTreeMap<String, f64>,
    /// The player's own rules (`ownRules.ts`). Kept as they are written: a rule of a newer version
    /// must not make the file unreadable, and is not lost.
    pub own_alerts: Vec<serde_json::Value>,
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
            show_panel: true,
            screen: None,
            send_actions: true,
            theme: Theme::Auto,
            top_bar: Vec::new(),
            hyperspace: true,
            auto_page: true,
            auto_page_off: Vec::new(),
            alert_sound: true,
            alert_volume: 80,
            alert_voice: "nova".to_owned(),
            alert_outputs: BTreeMap::new(),
            alert_limits: BTreeMap::new(),
            own_alerts: Vec::new(),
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_file_with_missing_or_unknown_fields_still_loads() {
        let settings: Settings = serde_json::from_str(r#"{"source":"game","futureField":1}"#).unwrap();
        assert_eq!(settings.source, SourceKind::Game);
        assert_eq!(settings.port, DEFAULT_PORT);
        assert!(settings.always_on_top);
        assert!(settings.show_panel);
        assert_eq!(settings.theme, Theme::Auto);
        assert!(settings.top_bar.is_empty(), "the top bar values are off until switched on");
        assert!(settings.hyperspace, "the effect is on until switched off");
        assert!(settings.auto_page, "the page follows the game until switched off");
        assert!(settings.auto_page_off.is_empty());
    }

    #[test]
    fn the_theme_is_written_in_lower_case() {
        let settings = Settings { theme: Theme::Anvil, ..Settings::default() };
        let text = serde_json::to_string(&settings).unwrap();
        assert!(text.contains(r#""theme":"anvil""#));
        let back: Settings = serde_json::from_str(&text).unwrap();
        assert_eq!(back.theme, Theme::Anvil);
    }

    #[test]
    fn a_theme_of_a_newer_version_falls_back_to_auto_and_keeps_the_rest() {
        let settings: Settings = serde_json::from_str(r#"{"source":"game","theme":"someday"}"#).unwrap();
        assert_eq!(settings.theme, Theme::Auto);
        assert_eq!(settings.source, SourceKind::Game);
        let text = serde_json::to_string(&settings).unwrap();
        assert!(text.contains(r#""theme":"auto""#));
    }

    #[test]
    fn settings_round_trip_through_the_file_without_a_passphrase_field() {
        let path = std::env::temp_dir().join(format!("glassorb-settings-test-{}.json", std::process::id()));
        let settings = Settings {
            source: SourceKind::Replay,
            replay_path: Some(PathBuf::from("flight.sctcap")),
            screen: Some("DISPLAY2".to_owned()),
            top_bar: vec!["serverFps".to_owned(), "valueOfANewerVersion".to_owned()],
            auto_page: false,
            auto_page_off: vec!["quantum".to_owned()],
            alert_volume: 60,
            alert_voice: "heart".to_owned(),
            alert_outputs: BTreeMap::from([("fuel".to_owned(), "voice".to_owned())]),
            alert_limits: BTreeMap::from([("collision".to_owned(), 3.5)]),
            own_alerts: vec![serde_json::json!({ "id": "own1", "keyOfANewerVersion": [1, 2] })],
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
