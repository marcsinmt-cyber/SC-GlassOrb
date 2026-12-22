//! Turns a telemetry frame into the texts the test panel shows.
//!
//! All values go through the SDK field catalog (`sc-field-catalog`), so the tool shows the same
//! texts as CIG's own Telemetry Viewer. Only the game state is read directly, because the
//! catalog has no field for it.

use sc_field_catalog::{field, format, FieldDef, Kind, Shape, Surface, Value, FIELDS, NO_DATA};
use sc_telemetry_proto::v1::{GameState, TelemetryStreamResponse};
use serde::Serialize;

/// One line of the "Live data" column.
#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct ValueView {
    pub id: &'static str,
    pub label: &'static str,
    pub text: String,
    /// A word or an on/off state, not a running number. The panel marks such a value for a
    /// moment when it changes.
    pub discrete: bool,
}

/// One warning lamp.
#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct LampView {
    pub id: &'static str,
    pub label: &'static str,
    /// CSS classes of the panel: `nominal`, `off`, `minor`, `major`, each optionally with `blink`.
    pub state: &'static str,
}

/// The catalog fields on the panel, in display order, with our own (longer) labels.
const SHOWN: &[(&str, &str)] = &[
    ("veh_name", "Ship"),
    ("veh_manufacturer", "Manufacturer"),
    ("veh_type", "Type"),
    ("speed", "Speed"),
    ("alt", "Altitude"),
    ("h2_fuel", "Hydrogen fuel"),
    ("qt_fuel", "Quantum fuel"),
    ("hull", "Hull"),
    ("shields", "Shields"),
    ("master_mode", "Master mode"),
    ("qt_state", "Quantum drive"),
    ("gear", "Landing gear"),
    ("is_landed", "Landed"),
    ("lights", "Lights"),
    ("pwr_all", "Power"),
    ("crew_role", "Role"),
    ("operator_mode", "Operator mode"),
    ("location", "Location"),
    ("location_system", "System"),
    ("health", "Health"),
    ("heart_rate", "Heart rate"),
];

const LAMPS: &[(&str, &str)] = &[
    ("ann_pwr", "PWR"),
    ("ann_wpn", "WPN"),
    ("ann_thr", "THR"),
    ("ann_shld", "SHLD"),
    ("ann_cool", "COOL"),
    ("ann_qdrv", "QDRV"),
    ("ann_radr", "RADR"),
    ("ann_prox", "PROX"),
    ("ann_hit", "HIT"),
    ("ann_misl", "MISL"),
];

/// The text of one catalog field, or the catalog's "no data" sign.
pub fn text(def: &FieldDef, frame: &TelemetryStreamResponse) -> String {
    def.read(frame)
        .map_or_else(|| NO_DATA.to_owned(), |value| format(def, value, Surface::Title))
}

fn is_discrete(def: &FieldDef) -> bool {
    matches!(def.kind, Kind::Bool | Kind::Enum)
}

fn game_state(frame: Option<&TelemetryStreamResponse>) -> String {
    let Some(game) = frame.and_then(|f| f.game.as_ref()) else {
        return NO_DATA.to_owned();
    };
    let state = match game.state() {
        GameState::Unspecified => "UNKNOWN",
        GameState::FrontEnd => "MAIN MENU",
        GameState::Loading => "LOADING",
        GameState::InGame => "IN GAME",
    };
    if game.menu_open {
        format!("{state} · menu open")
    } else {
        state.to_owned()
    }
}

/// The lines of the "Live data" column. Without a frame every value shows "no data".
pub fn values(frame: Option<&TelemetryStreamResponse>) -> Vec<ValueView> {
    let mut out = vec![ValueView {
        id: "game_state",
        label: "Game",
        text: game_state(frame),
        discrete: true,
    }];
    for (id, label) in SHOWN {
        // A field that a later SDK version drops must not break the tool.
        let (text, discrete) = match field(id) {
            Some(def) => (
                frame.map_or_else(|| NO_DATA.to_owned(), |f| text(def, f)),
                is_discrete(def),
            ),
            None => ("not in this SDK".to_owned(), false),
        };
        out.push(ValueView { id, label, text, discrete });
    }
    out
}

/// The ten warning lamps.
pub fn lamps(frame: Option<&TelemetryStreamResponse>) -> Vec<LampView> {
    LAMPS
        .iter()
        .map(|(id, label)| {
            let name = frame
                .and_then(|f| field(id)?.read(f))
                .and_then(|value| match value {
                    Value::Enum { name, .. } => name,
                    _ => None,
                });
            let state = match name {
                Some("NOMINAL") => "nominal",
                Some("OFF") => "off",
                Some("MINOR_FLASHING") => "minor blink",
                Some("MINOR_ON") => "minor",
                Some("MAJOR_FLASHING") => "major blink",
                Some("MAJOR_ON") => "major",
                _ => "",
            };
            LampView { id, label, state }
        })
        .collect()
}

/// The texts of every on/off and word field of the catalog, used to see what an action changed.
/// Free-text fields (ship name, location, ...) are left out.
pub fn discrete_texts(frame: &TelemetryStreamResponse) -> Vec<(&'static FieldDef, String)> {
    FIELDS
        .iter()
        .filter(|def| is_discrete(def) && !matches!(def.shape, Shape::Str))
        .map(|def| (def, text(def, frame)))
        .collect()
}

/// The name of a catalog field for the log.
pub fn long_label(def: &FieldDef) -> &'static str {
    def.long_label.unwrap_or(def.label)
}
