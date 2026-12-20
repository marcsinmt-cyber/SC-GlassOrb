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
    ProxAssist,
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
}

impl ControlId {
    /// Every control: the Flight page, then what the Quantum and Landing pages add.
    pub const ALL: [ControlId; 26] = [
        ControlId::Gear,
        ControlId::Vtol,
        ControlId::Lights,
        ControlId::Coupled,
        ControlId::GSafe,
        ControlId::Esp,
        ControlId::SpeedLimiter,
        ControlId::GravityComp,
        ControlId::ProxAssist,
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
    ];

    /// The game action a tap sends, with its category in the game's action list.
    ///
    /// The toggle actions are the ones the SDK field catalog (`fields.toml`, tag `sc-5.0.4`) names
    /// for the data field the tile shows (doors and door lock too). The others are from the
    /// official action list (`sc-stardeck-plugin`, `actions.toml`): quantum engage, the master
    /// modes, quantum navigation mode, starmap and the three requests. The master modes are set,
    /// not toggled, so a tap on the mode the ship is already in changes nothing.
    /// `v_set_quantum_mode` is the seat's "quantum mode" key; whether a second tap leaves the mode
    /// is to be checked in the game.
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
            ControlId::ProxAssist => ("v_ifcs_proximity_assist_toggle", "spaceship_movement"),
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
        }
    }

    /// The game reports a state for this control right now. Without one (no ship, or the ship
    /// has no such system) the tile reads N/A and a tap sends nothing.
    fn has_state(self, panel: &PanelState) -> bool {
        let c = &panel.controls;
        match self {
            ControlId::Gear => c.gear.is_some(),
            ControlId::Vtol => c.vtol.is_some(),
            ControlId::Lights => c.lights.is_some(),
            ControlId::Coupled => c.coupled.is_some(),
            ControlId::GSafe => c.g_safe.is_some(),
            ControlId::Esp => c.esp.is_some(),
            ControlId::SpeedLimiter => c.speed_limiter.is_some(),
            ControlId::GravityComp => c.gravity_comp.is_some(),
            ControlId::ProxAssist => c.prox_assist.is_some(),
            ControlId::Power => c.power.is_some(),
            ControlId::Engines => c.engines.is_some(),
            ControlId::Shields => c.shields.is_some(),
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
        }
    }
}

/// How the player started an action. There is deliberately no variant for "the data changed" or
/// "a timer ran out": the licence allows only actions that the player starts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlayerInput {
    /// A tap or click on a control of the panel.
    Tap,
}

/// What became of a tap.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum Outcome {
    /// The game took the input (`OK`). Whether it did something shows in the data.
    Sent,
    /// The game blocks actions right now: menu, cutscene or pilot incapacitated (`FILTERED`).
    Blocked,
    /// Sent again within 200 ms (`RATE_LIMITED`).
    TooFast,
    /// The action does not apply in the current situation (`MAP_INACTIVE`), or the player is not
    /// in the pilot seat.
    NotNow,
    /// The game does not offer this action, or reports no state for the control.
    Unavailable,
    /// The game could not run the action, or the request did not get through.
    Failed,
    /// "Send actions to the game" is off, or there is no connection. Nothing was sent.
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
    let (name, _) = control.action();
    if !offered.iter().any(|action| action.action_name == name) {
        return Some((Outcome::Unavailable, "the game does not offer this action"));
    }
    if !control.has_state(panel) {
        return Some((Outcome::Unavailable, "the game reports no state for this control"));
    }
    if panel.crew.role != Some("PILOT") {
        return Some((Outcome::NotNow, "only from the pilot seat"));
    }
    None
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
    let offered: Vec<TriggerableAction> = simulator_actions()
        .into_iter()
        .map(|(name, category)| TriggerableAction {
            action_name: name.to_owned(),
            category: category.to_owned(),
            holdable: false,
        })
        .collect();
    view(true, true, Some(&offered), panel)
}

/// The actions the simulator offers: exactly the ones the panel can send.
pub(crate) fn simulator_actions() -> Vec<(&'static str, &'static str)> {
    ControlId::ALL.into_iter().map(ControlId::action).collect()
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
        // The only input there is. A new kind of input must be a deliberate act of the player.
        let PlayerInput::Tap = input;
        let (name, _) = control.action();
        let result = |outcome, requested, message: &str| TapResult {
            control,
            outcome,
            requested,
            message: format!("{name}: {message}"),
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
        // Exactly one request. Whatever the answer is, it is not sent again.
        let answer = trigger_game_action(&channel, name, None).await;
        lock(&self.in_flight.0).remove(&control);

        match answer {
            Ok(TriggerGameActionStatus::Ok) => result(Outcome::Sent, true, "the game took the input"),
            Ok(TriggerGameActionStatus::Filtered) => result(
                Outcome::Blocked,
                true,
                "the game blocks actions right now (menu, cutscene or pilot incapacitated)",
            ),
            Ok(TriggerGameActionStatus::RateLimited) => {
                result(Outcome::TooFast, true, "sent again too quickly (the game allows one per 200 ms)")
            }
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
