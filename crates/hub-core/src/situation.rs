//! What the player is doing right now, as far as it decides which page fits (idea I-005,
//! `docs/concept/auto-page.md`).
//!
//! The hub names every situation that applies, the most important one first. The panel opens the
//! page of the first one that is not switched off. This only changes what is shown; it never
//! sends anything to the game.

use std::time::{Duration, Instant};

use sc_telemetry_proto::v1::{
    ActorCrewRole, ActorOperatorMode, GameState, QuantumTravelState, TelemetryStreamResponse,
    VehicleComponentDeploymentState, VehicleMasterMode, VehicleState, VehicleType,
};
use serde::Serialize;

/// A new situation must hold this long. Cycling through the seat modes passes others for 0.4 to
/// 1.5 s (recorded flight of 2026-12-20).
pub const SETTLE: Duration = Duration::from_secs(1);

/// The quantum situation stays this long while the ship is still in NAV: between two legs the
/// calibration drops to zero for a few seconds.
pub const QUANTUM_LINGER: Duration = Duration::from_secs(5);

/// A situation, named like the page that fits it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Situation {
    OnFoot,
    Quantum,
    Mining,
    Salvage,
    Landing,
    Flight,
}

/// The lines of the rule table in the concept, in their order. Quantum stands there twice: a jump
/// under way comes before everything in the ship, preparing one comes after the landing gear.
const LINES: [Situation; 7] = [
    Situation::OnFoot,
    Situation::Quantum,
    Situation::Mining,
    Situation::Salvage,
    Situation::Landing,
    Situation::Quantum,
    Situation::Flight,
];
const PREPARING_JUMP: usize = 5;

/// Which lines are true for one frame; `None` when the frame does not say (main menu, loading
/// screen, no player character).
fn lines(frame: &TelemetryStreamResponse) -> Option<[bool; 7]> {
    if let Some(game) = frame.game.as_ref() {
        if matches!(game.state(), GameState::FrontEnd | GameState::Loading) {
            return None;
        }
    }
    let actor = frame.actor.as_ref()?.state.as_ref()?;
    let vehicle = frame.vehicle.as_ref().and_then(|v| v.state.as_ref());
    // While the player gets up from a seat or sits down, the game reports the operator mode MINING
    // for about 5 s, in ships that cannot mine too, but neither a crew role nor a vehicle.
    let seat = actor.crew_role() != ActorCrewRole::Unspecified;
    let mode = |mode: ActorOperatorMode| seat && actor.operator_mode == Some(mode.into());

    let travel = vehicle.and_then(|v| v.quantum_travel.as_ref());
    let jump = travel.is_some_and(|q| matches!(q.state(), QuantumTravelState::Aligning | QuantumTravelState::Traveling));
    let calibrating = nav(frame) && travel.is_some_and(|q| q.calibration_ratio > 0.0);
    // A gunner's or crew seat may come without vehicle data; it is still a seat of the ship.
    let in_ship = vehicle.is_some() || seat;
    Some([
        !in_ship,
        jump,
        mode(ActorOperatorMode::Mining),
        mode(ActorOperatorMode::Salvage),
        vehicle.is_some_and(landing),
        jump || calibrating,
        in_ship,
    ])
}

fn nav(frame: &TelemetryStreamResponse) -> bool {
    frame
        .vehicle
        .as_ref()
        .and_then(|v| v.state.as_ref()?.master_mode.as_ref())
        .is_some_and(|m| m.mode() == VehicleMasterMode::Navigation)
}

/// The vehicle the player sits in can fly.
pub(crate) fn flies(frame: &TelemetryStreamResponse) -> bool {
    frame.vehicle.as_ref().and_then(|v| v.state.as_ref()).is_some_and(|vehicle| {
        !matches!(vehicle.r#type(), VehicleType::Ground | VehicleType::Gravlev | VehicleType::Boat)
    })
}

/// The landing gear is down or on its way down. A ship without gear data counts when it stands on
/// a surface. Vehicles that never fly do not land.
fn landing(vehicle: &VehicleState) -> bool {
    if matches!(vehicle.r#type(), VehicleType::Ground | VehicleType::Gravlev | VehicleType::Boat) {
        return false;
    }
    let Some(state) = vehicle.flight.as_ref().and_then(|f| f.state.as_ref()) else {
        return false;
    };
    match state.gear.map(|_| state.gear()) {
        Some(VehicleComponentDeploymentState::Deploying | VehicleComponentDeploymentState::Deployed) => true,
        None | Some(VehicleComponentDeploymentState::Unspecified) => state.is_landed,
        Some(VehicleComponentDeploymentState::Retracted | VehicleComponentDeploymentState::Retracting) => false,
    }
}

/// Follows the stream and keeps the situations calm: each line changes only after its new value
/// has held for its waiting time.
#[derive(Clone, Copy, Debug, Default)]
pub struct SituationWatch {
    shown: Option<[bool; 7]>,
    /// Since when a line differs from what is shown.
    since: [Option<Instant>; 7],
}

impl SituationWatch {
    /// Takes in the next frame of the stream, which arrived at `now`.
    pub fn observe(&mut self, frame: &TelemetryStreamResponse, now: Instant) {
        let Some(seen) = lines(frame) else {
            // Nothing is known: what was shown stays, and a change starts to count anew.
            self.since = [None; 7];
            return;
        };
        // The first frame counts at once.
        let shown = self.shown.get_or_insert(seen);
        for (index, seen) in seen.into_iter().enumerate() {
            if seen == shown[index] {
                self.since[index] = None;
                continue;
            }
            let since = *self.since[index].get_or_insert(now);
            // Leaving NAV is the pilot's decision, often because of a fight: no extra wait then.
            let wait = if index == PREPARING_JUMP && !seen && nav(frame) { QUANTUM_LINGER } else { SETTLE };
            if now.saturating_duration_since(since) >= wait {
                shown[index] = seen;
                self.since[index] = None;
            }
        }
    }

    /// The situations that apply, the most important one first, each once. Empty while nothing is
    /// known.
    #[must_use]
    pub fn current(&self) -> Vec<Situation> {
        let mut out = Vec::new();
        for (situation, on) in LINES.into_iter().zip(self.shown.unwrap_or_default()) {
            if on && !out.contains(&situation) {
                out.push(situation);
            }
        }
        out
    }
}
