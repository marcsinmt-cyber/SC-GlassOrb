//! Turns one telemetry frame into the state the panel draws.
//!
//! The panel shows what the game reports and nothing else ("honest state", UI concept section 2).
//! A value the game does not send is `None` here and a dash on the panel; it is never zero.
//! Numbers stay raw (metres, seconds, fractions from 0 to 1); the UI formats them.
//!
//! What the recorded flight of 2026-12-20 taught us about the data is noted at each rule below.

use sc_telemetry_proto::v1::{
    countermeasures::CountermeasureType,
    vehicle_annunciator::AnnunciatorState,
    vehicle_door_state::DoorOpenState,
    ActorCrewRole, ActorEnvironment, ActorFrame, ActorLocomotionState, ActorOperatorMode, ActorState,
    ActorVitals, Availability, ContractDetails, GameDebugInfo, Gauge, LocationName, QuantumTravelState,
    TelemetryStreamResponse, VehicleComponentDeploymentState, VehicleMasterMode, VehicleState,
    WeaponsFrame,
};
use serde::Serialize;

/// The game writes this (the largest `f32`) into the radar altitude when there is no ground below.
/// Same limit as the SDK field catalog: a million metres or more is "no reading".
const NO_READING: f32 = 1_000_000.0;

/// The ten annunciator lamps, in the order of the bottom row.
pub const LAMP_CODES: [&str; 10] = [
    "PWR", "WPN", "THR", "SHLD", "COOL", "QDRV", "RADR", "PROX", "HIT", "MISL",
];

/// Everything the pages of the panel show for one frame.
#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PanelState {
    /// The vehicle the player sits in, or `None` on foot and in menus.
    pub ship: Option<Ship>,
    pub crew: Crew,
    pub place: Place,
    pub controls: Controls,
    pub flight: Flight,
    pub shields: Shields,
    /// Overall health of the ship, 0 to 1 (`vehicle.state.health`: all its items plus Maelstrom
    /// damage, 1 = undamaged). `None` without a ship or when the game has no health source for it.
    /// The game has no value per part (idea I-036).
    pub hull: Option<f32>,
    pub quantum: Quantum,
    pub defence: Defence,
    pub lamps: Vec<Lamp>,
    /// The player character: vitals, surroundings, credits, tracked contract (On foot page).
    pub player: Player,
    pub perf: Perf,
}

/// Performance of the game and its server, for the top bar. The game sends it only while its option
/// "Game Telemetry Debug Info" is on, and refreshes it about once a second.
#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Perf {
    /// `None` until the game server has reported its statistics.
    pub server_fps: Option<f32>,
    pub fps: Option<f32>,
    /// Milliseconds; `None` while not connected to a game server.
    pub ping_ms: Option<f32>,
    /// Dedicated video memory in use, MiB.
    pub vram_mb: Option<u32>,
    /// The shard's display name, or its id while it has no name.
    pub shard: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Ship {
    pub name: String,
    pub manufacturer: String,
    /// The game's internal name, for example `RSI_Constellation_Mk5_Centaurus`. The panel picks the
    /// ship model of the shield overview by it.
    pub class_name: String,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Crew {
    /// `PILOT`, `GUNNER`, `CREW`, or `None` outside a seat.
    pub role: Option<&'static str>,
    /// `ON FOOT`, `EVA`, `SEATED`.
    pub locomotion: Option<&'static str>,
    /// The innermost named place, for example `microTech`.
    pub location: Option<String>,
}

/// Where the player is and which law applies there (Landing page).
#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Place {
    /// Outermost first, as the game names it, for example `Stanton System`, `Stanton`,
    /// `microTech`. Empty while the game does not know the location.
    pub path: Vec<String>,
    /// The law jurisdiction as the HUD names it; `None` outside any.
    pub jurisdiction: Option<String>,
    /// Inside an armistice zone. `None` while the game sends no location.
    pub armistice: Option<bool>,
}

/// One control tile: the state the game reports for it.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Control {
    /// The word on the tile, for example `ON`, `UP`, `DEPLOYING`.
    pub text: &'static str,
    /// Lit or not.
    pub on: bool,
    /// `false` when the game says the setting cannot be switched right now. The state is still
    /// shown. Seen in the recording: `ifcs_coupled` during quantum travel.
    pub switchable: bool,
}

/// The controls of the pages. `None`: the game sends no state for it (no vehicle, or the ship has
/// no such system).
///
/// Some actions have no data field that shows their effect (technical test 2: `v_starmap`). Their
/// tile shows `TAP` while the player sits in a ship, and never an on or off state.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Controls {
    pub gear: Option<Control>,
    /// The VTOL state, or `TAP` in a vehicle that does not report one (bug B-003).
    pub vtol: Option<Control>,
    pub lights: Option<Control>,
    pub coupled: Option<Control>,
    pub g_safe: Option<Control>,
    pub esp: Option<Control>,
    pub speed_limiter: Option<Control>,
    pub gravity_comp: Option<Control>,
    /// `TAP` when the ship has proximity assist: the game reports no usable state (bug B-004).
    pub prox_assist: Option<Control>,
    pub power: Option<Control>,
    pub engines: Option<Control>,
    pub shields: Option<Control>,
    pub weapons: Option<Control>,
    pub gimbals: Option<Control>,
    pub pip: Option<Control>,
    pub stagger: Option<Control>,
    /// Master mode NAV: `ON` once the ship is in it, `SPOOLING` while it changes into it.
    pub nav_mode: Option<Control>,
    pub scm_mode: Option<Control>,
    /// The seat is in quantum navigation mode (`actor.state.operator_mode`).
    pub quantum_nav: Option<Control>,
    pub starmap: Option<Control>,
    pub atc_request: Option<Control>,
    pub loading_area: Option<Control>,
    pub docking_request: Option<Control>,
    /// All doors of the ship: `OPEN`, `CLOSED`, or a dash when the game reports neither.
    pub doors: Option<Control>,
    /// `TAP` when the ship has doors: the game does not report the lock (bug B-001).
    pub door_lock: Option<Control>,
    /// The seat's operator modes (`actor.state.operator_mode`), like `quantum_nav`.
    pub mining_mode: Option<Control>,
    pub scan_mode: Option<Control>,
    pub salvage_mode: Option<Control>,
    /// `TAP` while the player controls a vehicle: the mining, scanning and salvage actions, which
    /// have no data field (the API has no mining or salvage telemetry).
    pub seat_press: Option<Control>,
    /// `TAP` while the game reports a player character: the personal actions and the emotes.
    pub player_press: Option<Control>,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Flight {
    /// Metres per second.
    pub speed: Option<f32>,
    /// `NAV`, `SCM` or `STEALTH`.
    pub master_mode: Option<&'static str>,
    /// `false` while the ship is still changing into the master mode.
    pub mode_ready: bool,
    pub g_force: Option<f32>,
    /// Metres per second, positive is up.
    pub vertical_speed: Option<f32>,
    /// Degrees. Only near a planet, see [`flight`].
    pub heading: Option<f32>,
    /// Metres above sea level; only near a planet.
    pub altitude: Option<f32>,
    /// Metres above the ground; only with ground below.
    pub radar_altitude: Option<f32>,
    /// Atmospheric density in kg/m³.
    pub atmosphere: Option<f32>,
    pub boost: Option<Boost>,
    /// 0 to 1.
    pub hydrogen: Option<f32>,
    /// 0 to 1; `None` for a ship without a quantum fuel tank.
    pub quantum_fuel: Option<f32>,
    pub landed: Option<bool>,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Boost {
    /// Reserves, 0 to 1.
    pub reserves: f32,
    pub engaged: bool,
    /// The game's own flag: reserves below the threshold, boost cannot be used.
    pub critical: bool,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Shields {
    /// The shield generators are powered. In NAV mode they are off and every level reads 0, so the
    /// panel shows "OFF" instead of an empty shield.
    pub powered: bool,
    /// 0 to 1.
    pub level: Option<f32>,
    /// 0 to 1 per face, in the game's order: front, back, left, right. One, two or four faces.
    pub faces: Vec<f32>,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Quantum {
    /// `OFF`, `IDLE`, `ALIGNING`, `TRAVELING`, `COOLDOWN`.
    pub state: Option<&'static str>,
    /// 0 to 1.
    pub spool: Option<f32>,
    /// 0 to 1.
    pub calibration: Option<f32>,
    /// Only while aligning or travelling to a named place.
    pub destination: Option<String>,
    /// Only while travelling.
    pub eta_seconds: Option<f32>,
    /// Only while travelling.
    pub distance_m: Option<f64>,
    /// How far the jump has come, 0 to 1, by distance (Martin, 2026-12-23): 0 while aligning,
    /// then the share of the jump's route behind the ship. `None` outside a jump and while it is
    /// not known: the game sends the distance left only, so the distance at the start of the jump
    /// comes from [`JumpMemory`].
    pub progress: Option<f32>,
}

/// Remembers the distance left at the start of a quantum jump. The game sends the time left and
/// the distance left, never the whole jump, so the progress of a jump needs its first value. A
/// link that joins a jump under way counts from there.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct JumpMemory {
    start_m: Option<f64>,
}

impl JumpMemory {
    /// Takes in the next frame of the stream.
    pub fn observe(&mut self, frame: &TelemetryStreamResponse) {
        let travel = frame
            .vehicle
            .as_ref()
            .and_then(|v| v.state.as_ref())
            .and_then(|v| v.quantum_travel.as_ref());
        match travel {
            Some(q) if q.state() == QuantumTravelState::Traveling => {
                if let Some(left) = q.remaining_distance_m.filter(|m| m.is_finite() && *m > 0.0) {
                    // A larger value than the first one would read as negative progress.
                    self.start_m = Some(self.start_m.map_or(left, |start| start.max(left)));
                }
            }
            _ => self.start_m = None,
        }
    }

    /// The jump's progress for the quantum state of the same frame (see [`Quantum::progress`]).
    #[must_use]
    pub fn progress(&self, quantum: &Quantum) -> Option<f32> {
        match quantum.state {
            Some("ALIGNING") => Some(0.0),
            Some("TRAVELING") => {
                let start = self.start_m?;
                Some(match quantum.distance_m.filter(|m| m.is_finite()) {
                    #[allow(clippy::cast_possible_truncation)]
                    Some(left) => (1.0 - left / start).clamp(0.0, 1.0) as f32,
                    // The game clears the distance left when the jump ends; the state follows later.
                    None => 1.0,
                })
            }
            _ => None,
        }
    }
}

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Defence {
    pub decoy: Option<u32>,
    pub noise: Option<u32>,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Lamp {
    pub code: &'static str,
    /// `nominal`, `off`, `minor`, `major`, or `none` when the game sends no state.
    pub level: &'static str,
    pub flashing: bool,
}

/// The player character. The game sends it in a seat too, not only on foot.
#[derive(Clone, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Player {
    /// The player's handle; `None` until the server sends it.
    pub name: Option<String>,
    pub vitals: Option<Vitals>,
    pub environment: Option<Environment>,
    /// aUEC. `None` while the game sends no player state.
    pub balance: Option<i64>,
    /// In the jurisdiction the player is in; 0 when none.
    pub crime_stat: Option<u32>,
    /// Only while the player tracks a contract.
    pub contract: Option<Contract>,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Vitals {
    /// 0 to 1 of the maximum. `None` when the game sends no gauge or a maximum of 0.
    pub health: Option<f32>,
    /// Blood oxygen, 0 to 1.
    pub oxygen: Option<f32>,
    /// 0 to 1; goes down over time and up by eating, so 1 is not hungry at all.
    pub hunger: Option<f32>,
    /// 0 to 1; goes down over time and up by drinking.
    pub thirst: Option<f32>,
    /// Degrees Celsius.
    pub body_temp: Option<f32>,
    /// Beats per minute.
    pub heart_rate: f32,
    /// G (1.0 is Earth gravity).
    pub gravity: f32,
    /// Atmospheres.
    pub pressure: f32,
    /// 0 sober, 1 mildly intoxicated, 2 intoxicated, 3 overdosed.
    pub intoxication: i32,
}

#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Environment {
    /// Degrees Celsius outside the suit, as the player feels it.
    pub external_temp: f32,
    /// The game's radiation exposure rate at the player's position (no unit documented).
    pub radiation: f32,
    /// Safe to breathe without a helmet.
    pub breathable: bool,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Contract {
    pub title: String,
    pub giver: Option<String>,
    /// The top objective of the HUD list.
    pub objective: Option<String>,
    pub completed: u32,
    pub total: u32,
    /// UTC milliseconds since the Unix epoch; `None` without a time limit.
    pub ends_at_ms: Option<i64>,
}

impl PanelState {
    /// The state without any data: every value a dash, every lamp without state.
    pub fn empty() -> Self {
        Self {
            lamps: lamps(None),
            ..Self::default()
        }
    }

    /// The same state with the progress of a quantum jump, which needs earlier frames.
    #[must_use]
    pub fn with_jump(mut self, jump: &JumpMemory) -> Self {
        self.quantum.progress = jump.progress(&self.quantum);
        self
    }

    /// The state for one frame. A jump under way shows no progress: see [`Self::with_jump`].
    pub fn from_frame(frame: &TelemetryStreamResponse) -> Self {
        Self::from_frame_with(frame, None)
    }

    /// The state for one frame, with the details of the tracked contract kept from an earlier
    /// frame. The game sends the details once per revision only and leaves them out of the other
    /// frames ("keep the last details received", `types.proto`); [`Link`](crate::Link) keeps them.
    pub fn from_frame_with(frame: &TelemetryStreamResponse, kept_contract: Option<&ContractDetails>) -> Self {
        let vehicle = frame.vehicle.as_ref().and_then(|v| v.state.as_ref());
        let weapons = frame.weapons.as_ref();
        let actor = frame.actor.as_ref().and_then(|a| a.state.as_ref());
        Self {
            ship: vehicle.map(|v| Ship {
                name: v.name.clone(),
                manufacturer: v.manufacturer.clone(),
                class_name: v.class_name.clone(),
            }),
            crew: crew(actor),
            place: actor.map(place).unwrap_or_default(),
            controls: controls(vehicle, weapons, actor, frame.actor.is_some()),
            flight: vehicle.map(flight).unwrap_or_default(),
            shields: vehicle.map(shields).unwrap_or_default(),
            hull: vehicle.and_then(|v| v.health).filter(|h| h.is_finite()).map(|h| h.clamp(0.0, 1.0)),
            quantum: vehicle.map(quantum).unwrap_or_default(),
            defence: weapons.map(defence).unwrap_or_default(),
            lamps: lamps(vehicle),
            player: frame.actor.as_ref().map(|a| player(a, kept_contract)).unwrap_or_default(),
            perf: frame.game.as_ref().and_then(|g| g.debug.as_ref()).map(perf).unwrap_or_default(),
        }
    }
}

fn perf(debug: &GameDebugInfo) -> Perf {
    let reading = |value: f32| Some(value).filter(|v| v.is_finite() && *v >= 0.0);
    let text = |value: &Option<String>| value.as_deref().map(str::trim).filter(|t| !t.is_empty()).map(str::to_owned);
    Perf {
        server_fps: debug.server.as_ref().and_then(|s| reading(s.fps)),
        fps: reading(debug.fps),
        ping_ms: debug.network.as_ref().and_then(|n| reading(n.ping_ms)),
        vram_mb: debug.vram.as_ref().map(|v| v.used_mb),
        shard: text(&debug.shard_name).or_else(|| text(&debug.shard_id)),
    }
}

fn crew(actor: Option<&ActorState>) -> Crew {
    let Some(state) = actor else {
        return Crew::default();
    };
    Crew {
        role: match state.crew_role() {
            ActorCrewRole::Pilot => Some("PILOT"),
            ActorCrewRole::Gunner => Some("GUNNER"),
            ActorCrewRole::Crew => Some("CREW"),
            ActorCrewRole::Unspecified => None,
        },
        locomotion: match state.locomotion() {
            ActorLocomotionState::OnFoot => Some("ON FOOT"),
            ActorLocomotionState::Eva => Some("EVA"),
            ActorLocomotionState::Seated => Some("SEATED"),
            ActorLocomotionState::Unspecified => None,
        },
        location: state
            .location
            .as_ref()
            .and_then(|l| l.hierarchy.last())
            .map(|name| name.display_name.clone())
            .filter(|name| !name.is_empty()),
    }
}

fn place(state: &ActorState) -> Place {
    let Some(location) = state.location.as_ref() else {
        return Place::default();
    };
    let name = |n: &LocationName| Some(n.display_name.clone()).filter(|n| !n.is_empty());
    Place {
        path: location.hierarchy.iter().filter_map(name).collect(),
        jurisdiction: location.jurisdiction.as_ref().and_then(name),
        armistice: Some(location.armistice_zone),
    }
}

fn on_off(on: bool) -> Control {
    Control {
        text: if on { "ON" } else { "OFF" },
        on,
        switchable: true,
    }
}

/// An IFCS setting. `active` is the state. `enabled` is documented as "installed and can be
/// toggled", and in the recording it changes during the flight (coupled: `false` during quantum
/// travel), so it is read as "can be switched right now", not as "not installed".
fn setting(value: Option<&Availability>) -> Option<Control> {
    value.map(|a| Control {
        switchable: a.enabled,
        ..on_off(a.active)
    })
}

fn deployment(state: Option<i32>, retracted: &'static str, deployed: &'static str) -> Option<Control> {
    let state = VehicleComponentDeploymentState::try_from(state?).ok()?;
    let (text, on) = match state {
        VehicleComponentDeploymentState::Unspecified => return None,
        VehicleComponentDeploymentState::Retracted => (retracted, false),
        VehicleComponentDeploymentState::Deploying => ("DEPLOYING", true),
        VehicleComponentDeploymentState::Deployed => (deployed, true),
        VehicleComponentDeploymentState::Retracting => ("RETRACTING", false),
    };
    Some(Control { text, on, switchable: true })
}

/// A tile for an action without a data field: it can only say that a tap sends it.
fn press() -> Option<Control> {
    Some(Control { text: "TAP", on: false, switchable: true })
}

/// One master mode tile. Recording: the mode changes at once and `spooled` follows about 0.3 s
/// later, so `SPOOLING` shows only briefly.
fn master_mode(mode: VehicleMasterMode, spooled: bool, tile: VehicleMasterMode) -> Control {
    match (mode == tile, spooled) {
        (true, true) => on_off(true),
        (true, false) => Control { text: "SPOOLING", on: true, switchable: true },
        (false, _) => on_off(false),
    }
}

fn controls(
    vehicle: Option<&VehicleState>,
    weapons: Option<&WeaponsFrame>,
    actor: Option<&ActorState>,
    player: bool,
) -> Controls {
    let mut out = Controls::default();
    if player {
        out.player_press = press();
        out.starmap = press();
    }
    if let Some(v) = vehicle {
        out.lights = Some(on_off(v.lights_enabled));
        out.starmap = press();
        out.seat_press = press();
        out.atc_request = press();
        out.loading_area = press();
        out.docking_request = press();
        if let Some(mode) = v.master_mode.as_ref() {
            let current = mode.mode();
            if current != VehicleMasterMode::Unspecified {
                out.nav_mode = Some(master_mode(current, mode.spooled, VehicleMasterMode::Navigation));
                out.scm_mode = Some(master_mode(current, mode.spooled, VehicleMasterMode::Scm));
            }
        }
        // The operator mode is only set while seated; the recording shows it in every seat it has.
        if let Some(seat) = actor.and_then(|a| a.operator_mode.map(|_| a.operator_mode())) {
            out.quantum_nav = Some(on_off(seat == ActorOperatorMode::QuantumNavigation));
            out.mining_mode = Some(on_off(seat == ActorOperatorMode::Mining));
            out.scan_mode = Some(on_off(seat == ActorOperatorMode::Scanning));
            out.salvage_mode = Some(on_off(seat == ActorOperatorMode::Salvage));
        }
        if let Some(doors) = v.doors.as_ref() {
            out.doors = Some(match doors.open_state() {
                DoorOpenState::Opened => Control { text: "OPEN", on: true, switchable: true },
                DoorOpenState::Closed => Control { text: "CLOSED", on: false, switchable: true },
                DoorOpenState::Unspecified => Control { text: "—", on: false, switchable: true },
            });
            // The game does not report the lock (bug B-001, live test 2026-12-22 with the RSI Galaxy):
            // the toggle locked and unlocked the doors, `lock_state` stayed UNLOCKED. So the tile
            // shows no state and only says that a tap sends the toggle.
            out.door_lock = press();
        }
        if let Some(flight) = v.flight.as_ref() {
            if let Some(state) = flight.state.as_ref() {
                out.gear = deployment(state.gear, "UP", "DOWN");
                out.vtol = deployment(state.vtol, "OFF", "ON");
            }
            if let Some(s) = flight.settings.as_ref() {
                out.coupled = setting(s.ifcs_coupled.as_ref());
                out.g_safe = setting(s.ifcs_g_safe.as_ref());
                out.esp = setting(s.ifcs_esp.as_ref());
                out.speed_limiter = setting(s.ifcs_speed_limiter.as_ref());
                out.gravity_comp = setting(s.ifcs_gravity_compensation.as_ref());
                // Proximity assist (bug B-004, live test 2026-12-22): the game reports it as off
                // whatever it is in the ship, and it ignores the toggle from the API; the separate
                // ON and OFF actions work. So the tile shows no state, only that the ship has it, and
                // offers both actions.
                out.prox_assist = s.ifcs_proximity_assist.as_ref().and_then(|_| press());
            }
        }
        // Ships whose VTOL works but which send no VTOL state (bug B-003: the RSI Galaxy in the live
        // test of 2026-12-22): the tile only says that a tap sends the toggle.
        if out.vtol.is_none() {
            out.vtol = press();
        }
        if let Some(p) = v.power.as_ref() {
            // POWER is the power plants: the tile must not read OFF only because the weapons are.
            out.power = Some(on_off(p.powerplants));
            out.engines = Some(on_off(p.engines));
            out.shields = Some(on_off(p.shield_generators));
            out.weapons = Some(on_off(p.weapons));
        }
    }
    if let Some(s) = weapons.and_then(|w| w.settings.as_ref()) {
        out.gimbals = Some(Control {
            text: if s.gimbals_locked { "LOCK" } else { "FREE" },
            on: s.gimbals_locked,
            switchable: true,
        });
        out.pip = Some(Control {
            text: if s.use_lag_pips { "LAG" } else { "LEAD" },
            on: s.use_lag_pips,
            switchable: true,
        });
        out.stagger = Some(on_off(s.staggered_fire));
    }
    out
}

fn fraction(gauge: Option<&Gauge>) -> Option<f32> {
    gauge
        .filter(|g| g.max > 0.0 && g.current.is_finite())
        .map(|g| (g.current / g.max).clamp(0.0, 1.0))
}

fn vitals(v: &ActorVitals) -> Vitals {
    Vitals {
        health: fraction(v.health.as_ref()),
        oxygen: fraction(v.oxygen.as_ref()),
        hunger: fraction(v.hunger.as_ref()),
        thirst: fraction(v.thirst.as_ref()),
        body_temp: v.body_temperature.as_ref().and_then(|g| reading(g.current)),
        heart_rate: v.heart_rate,
        gravity: v.gravity,
        pressure: v.pressure,
        intoxication: v.intoxication_level,
    }
}

fn environment(e: &ActorEnvironment) -> Environment {
    Environment {
        external_temp: e.external_temperature,
        radiation: e.ambient_radiation_rate,
        breathable: e.breathable_atmosphere,
    }
}

fn contract(d: &ContractDetails) -> Contract {
    let text = |s: &str| Some(s.to_owned()).filter(|s| !s.is_empty());
    Contract {
        title: d.title.clone(),
        giver: text(&d.giver_name),
        objective: d.current_objective.as_ref().and_then(|o| text(&o.text)),
        completed: d.objectives_completed,
        total: d.objectives_total,
        ends_at_ms: d.ends_at_unix_ms,
    }
}

fn player(a: &ActorFrame, kept_contract: Option<&ContractDetails>) -> Player {
    let state = a.state.as_ref();
    Player {
        name: state.map(|s| s.player_name.clone()).filter(|n| !n.is_empty()),
        vitals: a.vitals.as_ref().map(vitals),
        environment: a.environment.as_ref().map(environment),
        balance: state.map(|s| s.uec_balance),
        crime_stat: state.map(|s| s.crime_stat),
        // Only while the player tracks a contract; the details of this frame, else the kept ones.
        contract: state
            .and_then(|s| s.tracked_contract.as_ref())
            .and_then(|c| c.details.as_ref().or(kept_contract))
            .map(contract),
    }
}

fn reading(value: f32) -> Option<f32> {
    (value.is_finite() && value.abs() < NO_READING).then_some(value)
}

fn flight(v: &VehicleState) -> Flight {
    let mut out = Flight::default();
    if let Some(mode) = v.master_mode.as_ref() {
        out.master_mode = match mode.mode() {
            VehicleMasterMode::Navigation => Some("NAV"),
            VehicleMasterMode::Scm => Some("SCM"),
            VehicleMasterMode::Stealth => Some("STEALTH"),
            VehicleMasterMode::Unspecified => None,
        };
        out.mode_ready = mode.spooled;
    }
    let Some(flight) = v.flight.as_ref() else {
        return out;
    };
    out.landed = flight.state.as_ref().map(|s| s.is_landed);
    let Some(i) = flight.instruments.as_ref() else {
        return out;
    };
    out.speed = reading(i.speed);
    out.g_force = i.g_meter.as_ref().and_then(|g| reading(g.current));
    out.vertical_speed = reading(i.vertical_speed_indicator);
    out.altitude = i.altitude.and_then(reading);
    out.radar_altitude = reading(i.radar_altitude);
    // Away from a planet the game leaves the heading at 0 or at its last value (recording: 0
    // before the first planet, frozen at 222° after leaving microTech). The altitude is only sent
    // near a planet, so it decides whether the heading means anything.
    out.heading = out.altitude.and_then(|_| reading(i.heading));
    out.atmosphere = reading(i.atmospheric_density);
    out.boost = i.boost.as_ref().map(|b| Boost {
        reserves: b.reserves,
        engaged: b.engaged,
        critical: b.critical,
    });
    out.hydrogen = reading(i.hydrogen_fuel);
    out.quantum_fuel = i.quantum_fuel.and_then(reading);
    out
}

fn shields(v: &VehicleState) -> Shields {
    let powered = v.power.as_ref().is_some_and(|p| p.shield_generators);
    match v.shields.as_ref() {
        Some(s) => Shields {
            powered,
            level: Some(s.level),
            faces: s.faces.clone(),
        },
        None => Shields {
            powered,
            ..Shields::default()
        },
    }
}

fn quantum(v: &VehicleState) -> Quantum {
    let Some(q) = v.quantum_travel.as_ref() else {
        return Quantum::default();
    };
    Quantum {
        state: match q.state() {
            QuantumTravelState::Unspecified => None,
            QuantumTravelState::Off => Some("OFF"),
            QuantumTravelState::Idle => Some("IDLE"),
            QuantumTravelState::Aligning => Some("ALIGNING"),
            QuantumTravelState::Traveling => Some("TRAVELING"),
            QuantumTravelState::Cooldown => Some("COOLDOWN"),
        },
        spool: Some(q.spool_ratio),
        calibration: Some(q.calibration_ratio),
        destination: q
            .destination
            .as_ref()
            .map(|d| d.display_name.clone())
            .filter(|name| !name.is_empty()),
        eta_seconds: q.eta_seconds,
        distance_m: q.remaining_distance_m,
        progress: (q.state() == QuantumTravelState::Aligning).then_some(0.0),
    }
}

fn defence(w: &WeaponsFrame) -> Defence {
    let amount = |kind: CountermeasureType| {
        w.countermeasures
            .iter()
            .find(|c| c.r#type() == kind)
            .map(|c| c.amount)
    };
    Defence {
        decoy: amount(CountermeasureType::Decoy),
        noise: amount(CountermeasureType::Noise),
    }
}

fn lamps(vehicle: Option<&VehicleState>) -> Vec<Lamp> {
    let states = vehicle.and_then(|v| v.annunciators.as_ref()).map(|a| {
        [
            a.pwr(), a.wpn(), a.thr(), a.shld(), a.cool(), a.qdrv(), a.radr(), a.prox(), a.hit(), a.misl(),
        ]
    });
    LAMP_CODES
        .iter()
        .enumerate()
        .map(|(index, code)| {
            let (level, flashing) = match states.map(|s| s[index]) {
                Some(AnnunciatorState::Nominal) => ("nominal", false),
                Some(AnnunciatorState::Off) => ("off", false),
                Some(AnnunciatorState::MinorOn) => ("minor", false),
                Some(AnnunciatorState::MinorFlashing) => ("minor", true),
                Some(AnnunciatorState::MajorOn) => ("major", false),
                Some(AnnunciatorState::MajorFlashing) => ("major", true),
                Some(AnnunciatorState::Unspecified) | None => ("none", false),
            };
            Lamp { code, level, flashing }
        })
        .collect()
}
