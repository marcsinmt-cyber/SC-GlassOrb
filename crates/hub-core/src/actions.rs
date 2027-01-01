//! The action gateway: the only way a game action leaves the app.
//!
//! Licence rule built into the design (Star Citizen Developer Terms, section 4): a game action is
//! sent only when the player deliberately starts it. So:
//!
//! - [`Link::tap`] is the only function that sends, and it asks for a [`PlayerInput`]. There is
//!   deliberately no variant for "the data changed" or "a timer ran out".
//! - One tap sends at most one `TriggerGameAction` request. A refused or failed request is
//!   reported on the tile and never repeated.
//! - Nothing is sent while "send actions to the game" is off, without a connection, for an action
//!   the game does not list, or for a control the game reports no state for.
//! - An action that cannot be taken back (jettisoning the cargo, ejecting) is only sent after the player
//!   held its tile for the confirm time ([`PlayerInput::Confirmed`]); a plain tap sends nothing.
//!   One exception: EJECT on the strip HULL CRITICAL blinks and takes the first tap, because there
//!   is no time to hold it (Martin, 2027-01-01). The panel then sends the tap as confirmed.
//!
//! The tests in `tests/actions.rs` guard these rules, including that this file holds the only
//! call of the SDK's send function.
//!
//! What technical test 2 taught us:
//! - `OK` only means the game took the input. Whether it did something shows in the data, so the
//!   tile keeps showing the state the game reports and never an assumed one.
//! - Outside the pilot seat the game answers `MAP_INACTIVE` to flight actions. The gateway does
//!   not send then; the tile shows as not switchable.

use std::collections::HashSet;
use std::sync::atomic::Ordering;

use sc_telemetry_client::trigger_game_action;
use sc_telemetry_proto::v1::{TelemetryStreamResponse, TriggerGameActionStatus, TriggerableAction};
use serde::{Deserialize, Serialize};

use crate::link::{lock, Link};
use crate::panel::PanelState;

/// A control of the panel that sends an action when tapped.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub enum ControlId {
    Gear,
    Vtol,
    Lights,
    Coupled,
    GSafe,
    Esp,
    SpeedLimiter,
    GravityComp,
    /// Proximity assist: the game ignores the toggle from the API (bug B-004), so its tile has
    /// one half for ON and one for OFF.
    ProxOn,
    ProxOff,
    Power,
    Engines,
    Shields,
    Weapons,
    Gimbals,
    Pip,
    Stagger,
    QuantumEngage,
    NavMode,
    ScmMode,
    QuantumNav,
    Starmap,
    AtcRequest,
    LoadingArea,
    DockingRequest,
    Doors,
    DoorLock,
    // Mining page
    MiningMode,
    LaserType,
    Module1,
    Module2,
    Module3,
    Jettison,
    // Scanning (Mining page)
    ScanMode,
    RadarPing,
    FocusDown,
    FocusUp,
    // Salvage page
    SalvageMode,
    SalvageGimbal,
    SalvageResetGimbal,
    SalvageFocusLeft,
    SalvageFocusAll,
    SalvageFocusRight,
    Fracture,
    Disintegrate,
    SalvageModifier,
    SpacingDown,
    SpacingUp,
    SpacingAxis,
    // On foot page
    Mobiglas,
    Helmet,
    Flashlight,
    Inventory,
    VisorWipe,
    EmoteAgree,
    EmoteAngry,
    EmoteAtEase,
    EmoteAttention,
    EmoteBlah,
    EmoteBored,
    EmoteBow,
    EmoteBurp,
    EmoteCheer,
    EmoteChicken,
    EmoteClap,
    EmoteCome,
    EmoteCry,
    EmoteDance,
    EmoteDisagree,
    EmoteFailure,
    EmoteFlex,
    EmoteFlirt,
    EmoteGasp,
    EmoteGloat,
    EmoteGreet,
    EmoteLaugh,
    EmoteLaunch,
    EmotePoint,
    EmoteRude,
    EmoteSalute,
    EmoteSit,
    EmoteSleep,
    EmoteSmell,
    EmoteTaunt,
    EmoteThreaten,
    EmoteWait,
    EmoteWave,
    EmoteWhistle,
    // Only suggested by an alert: they set a state, so a tap that comes late switches nothing wrong.
    GearDown,
    GearUp,
    ShieldsOn,
    Eject,
}

/// Where the player must be for a control's action to be sent.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Seat {
    /// In the pilot seat: the flight, power, weapon and landing controls.
    Pilot,
    /// In any seat of a vehicle: the mining, scanning and salvage controls, which belong to the
    /// seat that operates them (in larger ships an operator seat, not the pilot's).
    Any,
    /// Anywhere, as long as the game reports a player character: the personal controls and the
    /// emotes. The game answers itself when one does not apply (for example an emote while seated).
    Player,
}

impl ControlId {
    /// Every control: the Flight page, then what the Quantum, Landing, Mining, Salvage and On foot
    /// pages add, and what only an alert suggests.
    pub const ALL: [ControlId; 92] = [
        ControlId::Gear,
        ControlId::Vtol,
        ControlId::Lights,
        ControlId::Coupled,
        ControlId::GSafe,
        ControlId::Esp,
        ControlId::SpeedLimiter,
        ControlId::GravityComp,
        ControlId::ProxOn,
        ControlId::ProxOff,
        ControlId::Power,
        ControlId::Engines,
        ControlId::Shields,
        ControlId::Weapons,
        ControlId::Gimbals,
        ControlId::Pip,
        ControlId::Stagger,
        ControlId::QuantumEngage,
        ControlId::NavMode,
        ControlId::ScmMode,
        ControlId::QuantumNav,
        ControlId::Starmap,
        ControlId::AtcRequest,
        ControlId::LoadingArea,
        ControlId::DockingRequest,
        ControlId::Doors,
        ControlId::DoorLock,
        ControlId::MiningMode,
        ControlId::LaserType,
        ControlId::Module1,
        ControlId::Module2,
        ControlId::Module3,
        ControlId::Jettison,
        ControlId::ScanMode,
        ControlId::RadarPing,
        ControlId::FocusDown,
        ControlId::FocusUp,
        ControlId::SalvageMode,
        ControlId::SalvageGimbal,
        ControlId::SalvageResetGimbal,
        ControlId::SalvageFocusLeft,
        ControlId::SalvageFocusAll,
        ControlId::SalvageFocusRight,
        ControlId::Fracture,
        ControlId::Disintegrate,
        ControlId::SalvageModifier,
        ControlId::SpacingDown,
        ControlId::SpacingUp,
        ControlId::SpacingAxis,
        ControlId::Mobiglas,
        ControlId::Helmet,
        ControlId::Flashlight,
        ControlId::Inventory,
        ControlId::VisorWipe,
        ControlId::EmoteAgree,
        ControlId::EmoteAngry,
        ControlId::EmoteAtEase,
        ControlId::EmoteAttention,
        ControlId::EmoteBlah,
        ControlId::EmoteBored,
        ControlId::EmoteBow,
        ControlId::EmoteBurp,
        ControlId::EmoteCheer,
        ControlId::EmoteChicken,
        ControlId::EmoteClap,
        ControlId::EmoteCome,
        ControlId::EmoteCry,
        ControlId::EmoteDance,
        ControlId::EmoteDisagree,
        ControlId::EmoteFailure,
        ControlId::EmoteFlex,
        ControlId::EmoteFlirt,
        ControlId::EmoteGasp,
        ControlId::EmoteGloat,
        ControlId::EmoteGreet,
        ControlId::EmoteLaugh,
        ControlId::EmoteLaunch,
        ControlId::EmotePoint,
        ControlId::EmoteRude,
        ControlId::EmoteSalute,
        ControlId::EmoteSit,
        ControlId::EmoteSleep,
        ControlId::EmoteSmell,
        ControlId::EmoteTaunt,
        ControlId::EmoteThreaten,
        ControlId::EmoteWait,
        ControlId::EmoteWave,
        ControlId::EmoteWhistle,
        ControlId::GearDown,
        ControlId::GearUp,
        ControlId::ShieldsOn,
        ControlId::Eject,
    ];

    /// The game action a tap sends, with its category in the game's action list.
    ///
    /// The toggle actions are the ones the SDK field catalog (`fields.toml`, tag `sc-5.0.4`) names
    /// for the data field the tile shows (doors and door lock too). Proximity assist is the
    /// exception: the game ignores its toggle from the API and takes the separate ON and OFF
    /// actions (live test 2026-12-22, bug B-004). The others are from the
    /// official action list (`sc-stardeck-plugin`, `actions.toml`): quantum engage, the master
    /// modes, quantum navigation mode, starmap, the three requests, and everything the Mining,
    /// Salvage and On foot pages send. The master modes and the seat's operator modes are
    /// set, not toggled, so a tap on the mode the ship or seat is already in changes nothing;
    /// [`action_now`](Self::action_now) turns a tap on an active mining, scan or salvage mode
    /// into leaving it.
    pub fn action(self) -> (&'static str, &'static str) {
        match self {
            ControlId::Gear => ("v_toggle_landing_system", "spaceship_movement"),
            ControlId::Vtol => ("v_vtol_toggle", "spaceship_movement"),
            ControlId::Lights => ("v_lights", "lights_controller"),
            ControlId::Coupled => ("v_ifcs_vector_decoupling_toggle", "spaceship_movement"),
            ControlId::GSafe => ("v_ifcs_toggle_gforce_safety", "spaceship_movement"),
            ControlId::Esp => ("v_ifcs_toggle_esp", "spaceship_movement"),
            ControlId::SpeedLimiter => ("v_ifcs_speed_limiter_toggle", "spaceship_movement"),
            ControlId::GravityComp => ("v_ifcs_gravity_compensation_toggle", "spaceship_movement"),
            ControlId::ProxOn => ("v_ifcs_proximity_assist_on", "spaceship_movement"),
            ControlId::ProxOff => ("v_ifcs_proximity_assist_off", "spaceship_movement"),
            ControlId::Power => ("v_power_toggle", "spaceship_power"),
            ControlId::Engines => ("v_power_toggle_thrusters", "spaceship_power"),
            ControlId::Shields => ("v_power_toggle_shields", "spaceship_power"),
            ControlId::Weapons => ("v_power_toggle_weapons", "spaceship_power"),
            ControlId::Gimbals => ("v_weapon_gimbals_state_toggle", "spaceship_weapons"),
            ControlId::Pip => ("v_weapon_pip_toggle_lead_lag", "spaceship_weapons"),
            ControlId::Stagger => ("v_weapon_staggered_fire_toggle", "spaceship_weapons"),
            ControlId::QuantumEngage => ("v_toggle_qdrive_engagement", "spaceship_quantum"),
            ControlId::NavMode => ("v_master_mode_set_nav", "spaceship_movement"),
            ControlId::ScmMode => ("v_master_mode_set_scm", "spaceship_movement"),
            ControlId::QuantumNav => ("v_set_quantum_mode", "seat_general"),
            ControlId::Starmap => ("v_starmap", "player"),
            ControlId::AtcRequest => ("v_atc_request", "spaceship_movement"),
            ControlId::LoadingArea => ("v_atc_loading_area_request", "spaceship_movement"),
            ControlId::DockingRequest => ("v_toggle_docking_request", "spaceship_docking"),
            ControlId::Doors => ("v_toggle_all_doors", "seat_general"),
            ControlId::DoorLock => ("v_toggle_all_doorlocks", "seat_general"),
            ControlId::MiningMode => ("v_set_mining_mode", "seat_general"),
            ControlId::LaserType => ("v_toggle_mining_laser_type", "spaceship_mining"),
            ControlId::Module1 => ("v_mining_use_consumable1", "spaceship_mining"),
            ControlId::Module2 => ("v_mining_use_consumable2", "spaceship_mining"),
            ControlId::Module3 => ("v_mining_use_consumable3", "spaceship_mining"),
            ControlId::Jettison => ("v_jettison_volatile_cargo", "spaceship_mining"),
            ControlId::ScanMode => ("v_set_scan_mode", "seat_general"),
            ControlId::RadarPing => ("v_invoke_ping", "spaceship_radar"),
            ControlId::FocusDown => ("v_dec_scan_focus_level", "spaceship_scanning"),
            ControlId::FocusUp => ("v_inc_scan_focus_level", "spaceship_scanning"),
            ControlId::SalvageMode => ("v_set_salvage_mode", "seat_general"),
            ControlId::SalvageGimbal => ("v_salvage_toggle_gimbal_mode", "spaceship_salvage"),
            ControlId::SalvageResetGimbal => ("v_salvage_reset_gimbal", "spaceship_salvage"),
            ControlId::SalvageFocusLeft => ("v_salvage_focus_left", "spaceship_salvage"),
            ControlId::SalvageFocusAll => ("v_salvage_focus_all_heads", "spaceship_salvage"),
            ControlId::SalvageFocusRight => ("v_salvage_focus_right", "spaceship_salvage"),
            ControlId::Fracture => ("v_salvage_focus_fracture", "spaceship_salvage"),
            ControlId::Disintegrate => ("v_salvage_focus_disintegrate", "spaceship_salvage"),
            ControlId::SalvageModifier => ("v_salvage_cycle_modifiers_focused", "spaceship_salvage"),
            ControlId::SpacingDown => ("v_salvage_decrease_beam_spacing", "spaceship_salvage"),
            ControlId::SpacingUp => ("v_salvage_increase_beam_spacing", "spaceship_salvage"),
            ControlId::SpacingAxis => ("v_salvage_toggle_beam_spacing_axis", "spaceship_salvage"),
            ControlId::Mobiglas => ("mobiglas", "player"),
            ControlId::Helmet => ("toggleEquipHelmet", "player"),
            ControlId::Flashlight => ("toggle_flashlight", "player"),
            ControlId::Inventory => ("pc_pit_inventory", "player_choice"),
            ControlId::VisorWipe => ("visor_wipe", "player"),
            ControlId::EmoteAgree => ("emote_agree", "player_emotes"),
            ControlId::EmoteAngry => ("emote_angry", "player_emotes"),
            ControlId::EmoteAtEase => ("emote_atease", "player_emotes"),
            ControlId::EmoteAttention => ("emote_attention", "player_emotes"),
            ControlId::EmoteBlah => ("emote_blah", "player_emotes"),
            ControlId::EmoteBored => ("emote_bored", "player_emotes"),
            ControlId::EmoteBow => ("emote_bow", "player_emotes"),
            ControlId::EmoteBurp => ("emote_burp", "player_emotes"),
            ControlId::EmoteCheer => ("emote_cheer", "player_emotes"),
            ControlId::EmoteChicken => ("emote_chicken", "player_emotes"),
            ControlId::EmoteClap => ("emote_clap", "player_emotes"),
            ControlId::EmoteCome => ("emote_come", "player_emotes"),
            ControlId::EmoteCry => ("emote_cry", "player_emotes"),
            ControlId::EmoteDance => ("emote_dance", "player_emotes"),
            ControlId::EmoteDisagree => ("emote_disagree", "player_emotes"),
            ControlId::EmoteFailure => ("emote_failure", "player_emotes"),
            ControlId::EmoteFlex => ("emote_flex", "player_emotes"),
            ControlId::EmoteFlirt => ("emote_flirt", "player_emotes"),
            ControlId::EmoteGasp => ("emote_gasp", "player_emotes"),
            ControlId::EmoteGloat => ("emote_gloat", "player_emotes"),
            ControlId::EmoteGreet => ("emote_greet", "player_emotes"),
            ControlId::EmoteLaugh => ("emote_laugh", "player_emotes"),
            ControlId::EmoteLaunch => ("emote_launch", "player_emotes"),
            ControlId::EmotePoint => ("emote_point", "player_emotes"),
            ControlId::EmoteRude => ("emote_rude", "player_emotes"),
            ControlId::EmoteSalute => ("emote_salute", "player_emotes"),
            ControlId::EmoteSit => ("emote_sit", "player_emotes"),
            ControlId::EmoteSleep => ("emote_sleep", "player_emotes"),
            ControlId::EmoteSmell => ("emote_smell", "player_emotes"),
            ControlId::EmoteTaunt => ("emote_taunt", "player_emotes"),
            ControlId::EmoteThreaten => ("emote_threaten", "player_emotes"),
            ControlId::EmoteWait => ("emote_wait", "player_emotes"),
            ControlId::EmoteWave => ("emote_wave", "player_emotes"),
            ControlId::EmoteWhistle => ("emote_whistle", "player_emotes"),
            ControlId::GearDown => ("v_deploy_landing_system", "spaceship_movement"),
            ControlId::GearUp => ("v_retract_landing_system", "spaceship_movement"),
            ControlId::ShieldsOn => ("v_power_set_shields_on", "spaceship_power"),
            ControlId::Eject => ("v_eject", "seat_general"),
        }
    }

    /// The action cannot be taken back, so it is sent only after the player held the tile for the
    /// confirm time (the official StarDeck plugin does the same for jettisoning cargo).
    pub fn needs_confirm(self) -> bool {
        matches!(self, ControlId::Jettison | ControlId::Eject)
    }

    fn seat(self) -> Seat {
        match self {
            ControlId::MiningMode
            | ControlId::LaserType
            | ControlId::Module1
            | ControlId::Module2
            | ControlId::Module3
            | ControlId::Jettison
            | ControlId::ScanMode
            | ControlId::RadarPing
            | ControlId::FocusDown
            | ControlId::FocusUp
            | ControlId::SalvageMode
            | ControlId::SalvageGimbal
            | ControlId::SalvageResetGimbal
            | ControlId::SalvageFocusLeft
            | ControlId::SalvageFocusAll
            | ControlId::SalvageFocusRight
            | ControlId::Fracture
            | ControlId::Disintegrate
            | ControlId::SalvageModifier
            | ControlId::SpacingDown
            | ControlId::SpacingUp
            | ControlId::SpacingAxis => Seat::Any,
            ControlId::Starmap
            | ControlId::Mobiglas
            | ControlId::Helmet
            | ControlId::Flashlight
            | ControlId::Inventory
            | ControlId::VisorWipe => Seat::Player,
            control if control.is_emote() => Seat::Player,
            _ => Seat::Pilot,
        }
    }

    fn is_emote(self) -> bool {
        self.action().1 == "player_emotes"
    }

    /// The game reports a state for this control right now. Without one (no ship, or the ship
    /// has no such system) the tile reads N/A and a tap sends nothing.
    /// The action a tap sends right now. The mining, scan and salvage modes are set, not toggled:
    /// in Martin's test a second tap left the seat in the mode (review of pull request 12). So a
    /// tap on the mode the seat is in sets the seat's base mode instead, the one the game itself
    /// returns to in the recording when the player leaves scanning: gunnery in SCM, quantum
    /// navigation in NAV.
    pub fn action_now(self, panel: &PanelState) -> (&'static str, &'static str) {
        let c = &panel.controls;
        let mode = match self {
            ControlId::MiningMode => &c.mining_mode,
            ControlId::ScanMode => &c.scan_mode,
            ControlId::SalvageMode => &c.salvage_mode,
            _ => return self.action(),
        };
        match mode {
            Some(mode) if mode.on && panel.flight.master_mode == Some("NAV") => ControlId::QuantumNav.action(),
            Some(mode) if mode.on => GUNS_MODE,
            _ => self.action(),
        }
    }

    fn has_state(self, panel: &PanelState) -> bool {
        let c = &panel.controls;
        match self {
            ControlId::Gear | ControlId::GearDown | ControlId::GearUp => c.gear.is_some(),
            ControlId::Vtol => c.vtol.is_some(),
            ControlId::Lights => c.lights.is_some(),
            ControlId::Coupled => c.coupled.is_some(),
            ControlId::GSafe => c.g_safe.is_some(),
            ControlId::Esp => c.esp.is_some(),
            ControlId::SpeedLimiter => c.speed_limiter.is_some(),
            ControlId::GravityComp => c.gravity_comp.is_some(),
            ControlId::ProxOn | ControlId::ProxOff => c.prox_assist.is_some(),
            ControlId::Power => c.power.is_some(),
            ControlId::Engines => c.engines.is_some(),
            ControlId::Shields | ControlId::ShieldsOn => c.shields.is_some(),
            ControlId::Weapons => c.weapons.is_some(),
            ControlId::Gimbals => c.gimbals.is_some(),
            ControlId::Pip => c.pip.is_some(),
            ControlId::Stagger => c.stagger.is_some(),
            ControlId::QuantumEngage => panel.quantum.state.is_some(),
            ControlId::NavMode => c.nav_mode.is_some(),
            ControlId::ScmMode => c.scm_mode.is_some(),
            ControlId::QuantumNav => c.quantum_nav.is_some(),
            ControlId::Starmap => c.starmap.is_some(),
            ControlId::AtcRequest => c.atc_request.is_some(),
            ControlId::LoadingArea => c.loading_area.is_some(),
            ControlId::DockingRequest => c.docking_request.is_some(),
            ControlId::Doors => c.doors.is_some(),
            ControlId::DoorLock => c.door_lock.is_some(),
            ControlId::MiningMode => c.mining_mode.is_some(),
            ControlId::ScanMode => c.scan_mode.is_some(),
            ControlId::SalvageMode => c.salvage_mode.is_some(),
            control => match control.seat() {
                Seat::Player => c.player_press.is_some(),
                Seat::Any | Seat::Pilot => c.seat_press.is_some(),
            },
        }
    }
}

/// How the player started an action. There is deliberately no variant for "the data changed" or
/// "a timer ran out": the licence allows only actions that the player starts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlayerInput {
    /// A tap or click on a control of the panel.
    Tap,
    /// The player held the tile of an action that cannot be taken back until the confirm time
    /// was up ([`ControlId::needs_confirm`]), or tapped the blinking EJECT of the strip HULL
    /// CRITICAL. Still one request.
    Confirmed,
}

/// What became of a tap.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum Outcome {
    /// The game took the input (`OK`). Whether it did something shows in the data.
    Sent,
    /// The game blocks actions right now: menu, cutscene or pilot incapacitated (`FILTERED`).
    Blocked,
    /// Sent again within 200 ms, or while the game still holds the key of the last tap (`RATE_LIMITED`).
    TooFast,
    /// The action does not apply in the current situation (`MAP_INACTIVE`), or the player is not
    /// in the seat the action needs.
    NotNow,
    /// The game does not offer this action, or reports no state for the control.
    Unavailable,
    /// The game could not run the action, or the request did not get through.
    Failed,
    /// "Send actions to the game" is off, there is no connection, or an action that cannot be
    /// taken back was tapped instead of held. Nothing was sent.
    Off,
    /// The previous tap on the same control is still waiting for its answer. Nothing was sent.
    Busy,
}

/// The answer to one tap, for the tile.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TapResult {
    pub control: ControlId,
    pub outcome: Outcome,
    /// A request went to the game (or the simulator) for this tap. Never more than one.
    pub requested: bool,
    /// One sentence for the log and the tooltip.
    pub message: String,
}

/// What the panel needs to know about actions.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ActionsView {
    /// `on`: taps are sent. `off`: "send actions to the game" is off. `unlisted`: connected, but
    /// the game offers no actions ("Game Telemetry Actions" is off in the game options).
    /// `idle`: no connection.
    pub status: &'static str,
    /// The controls a tap would send for right now.
    pub tappable: Vec<ControlId>,
}

/// Why a tap on `control` would not be sent, or `None` when it would.
fn refusal(
    control: ControlId,
    sending: bool,
    connected: bool,
    offered: Option<&[TriggerableAction]>,
    panel: &PanelState,
) -> Option<(Outcome, &'static str)> {
    if !sending {
        return Some((Outcome::Off, "\"Send actions to the game\" is off in the settings"));
    }
    let Some(offered) = offered.filter(|_| connected) else {
        return Some((Outcome::Off, "not connected"));
    };
    let (name, _) = control.action_now(panel);
    if !offered.iter().any(|action| action.action_name == name) {
        return Some((Outcome::Unavailable, "the game does not offer this action"));
    }
    if !control.has_state(panel) {
        return Some((Outcome::Unavailable, "the game reports no state for this control"));
    }
    match control.seat() {
        Seat::Pilot if panel.crew.role != Some("PILOT") => Some((Outcome::NotNow, "only from the pilot seat")),
        Seat::Any if panel.crew.role.is_none() => Some((Outcome::NotNow, "only from a seat of the vehicle")),
        _ => None,
    }
}

pub(crate) fn view(
    sending: bool,
    connected: bool,
    offered: Option<&[TriggerableAction]>,
    panel: &PanelState,
) -> ActionsView {
    let status = match (sending, connected, offered) {
        (false, ..) => "off",
        (true, true, Some(list)) if list.is_empty() => "unlisted",
        (true, true, Some(_)) => "on",
        _ => "idle",
    };
    ActionsView {
        status,
        tappable: ControlId::ALL
            .into_iter()
            .filter(|control| refusal(*control, sending, connected, offered, panel).is_none())
            .collect(),
    }
}

/// The view for a state made without a connection (fixtures of the UI, `examples/dump_state`):
/// sending on and every action of the panel offered.
pub fn preview(panel: &PanelState) -> ActionsView {
    view(true, true, Some(&simulator_actions()), panel)
}

/// The seat's gunnery mode, sent to leave the mining, scan or salvage mode in SCM.
const GUNS_MODE: (&str, &str) = ("v_set_guns_mode", "seat_general");

/// Every action the panel can send: the action of each control, and the gunnery mode for leaving
/// a mode.
pub fn sendable_actions() -> Vec<(&'static str, &'static str)> {
    ControlId::ALL.into_iter().map(ControlId::action).chain([GUNS_MODE]).collect()
}

/// The actions the simulator offers: exactly the ones the panel can send.
pub fn simulator_actions() -> Vec<TriggerableAction> {
    sendable_actions()
        .into_iter()
        .map(|(name, category)| TriggerableAction {
            action_name: name.to_owned(),
            category: category.to_owned(),
            holdable: false,
        })
        .collect()
}

/// Taps that wait for the game's answer.
#[derive(Default)]
pub(crate) struct InFlight(std::sync::Mutex<HashSet<ControlId>>);

impl Link {
    /// Switches "send actions to the game" on or off. While off, [`tap`](Self::tap) sends nothing.
    pub fn set_sending(&self, on: bool) {
        self.sending.store(on, Ordering::SeqCst);
    }

    /// Sends the action of `control` to the game because the player tapped it.
    ///
    /// One call sends at most one `TriggerGameAction` request, and none when the gateway refuses
    /// the tap. The answer is reported and the request is never repeated.
    pub async fn tap(&self, control: ControlId, input: PlayerInput) -> TapResult {
        // Both inputs are deliberate acts of the player. A new kind of input must be one too.
        let confirmed = match input {
            PlayerInput::Tap => false,
            PlayerInput::Confirmed => true,
        };
        // Take what is needed and let go of the lock before waiting for the game.
        let (channel, offered, frame): (_, _, Option<TelemetryStreamResponse>) = {
            let session = lock(&self.session);
            match session.as_ref() {
                Some(session) => (
                    session.receivers.channel.borrow().clone(),
                    session.receivers.actions.borrow().clone(),
                    session.receivers.frames.borrow().clone(),
                ),
                None => (None, None, None),
            }
        };
        let panel = frame.as_ref().map_or_else(PanelState::empty, PanelState::from_frame);
        let (name, _) = control.action_now(&panel);
        let result = |outcome, requested, message: &str| TapResult {
            control,
            outcome,
            requested,
            message: format!("{name}: {message}"),
        };
        if control.needs_confirm() && !confirmed {
            return result(Outcome::Off, false, "not sent, hold the tile to confirm");
        }
        let sending = self.sending.load(Ordering::SeqCst);
        if let Some((outcome, why)) = refusal(control, sending, channel.is_some(), offered.as_deref(), &panel) {
            return result(outcome, false, &format!("not sent, {why}"));
        }
        let Some(channel) = channel else {
            return result(Outcome::Off, false, "not sent, not connected");
        };

        if !lock(&self.in_flight.0).insert(control) {
            return result(Outcome::Busy, false, "not sent, the previous tap is still waiting for its answer");
        }
        // Exactly one request, a plain press: never held, even for an action the game lists as
        // holdable (radar ping is a tap, Martin's review of pull request 12). Whatever the answer
        // is, it is not sent again.
        let answer = trigger_game_action(&channel, name, None).await;
        lock(&self.in_flight.0).remove(&control);

        match answer {
            Ok(TriggerGameActionStatus::Ok) => result(Outcome::Sent, true, "the game took the input"),
            Ok(TriggerGameActionStatus::Filtered) => result(
                Outcome::Blocked,
                true,
                "the game blocks actions right now (menu, cutscene or pilot incapacitated)",
            ),
            Ok(TriggerGameActionStatus::RateLimited) => result(
                Outcome::TooFast,
                true,
                "sent again too quickly (the game allows one per 200 ms, and none while it still holds the key)",
            ),
            Ok(TriggerGameActionStatus::MapInactive) => {
                result(Outcome::NotNow, true, "the action does not apply in the current situation")
            }
            Ok(TriggerGameActionStatus::UnknownAction) => {
                result(Outcome::Unavailable, true, "the game does not know this action")
            }
            Ok(status) => result(Outcome::Failed, true, &format!("the game answered {}", status.as_str_name())),
            Err(error) => result(Outcome::Failed, true, &format!("the request failed: {error}")),
        }
    }
}
