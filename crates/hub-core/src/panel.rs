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
    vehicle_door_state::{DoorLockState, DoorOpenState},
    ActorCrewRole, ActorLocomotionState, ActorOperatorMode, ActorState, Availability, LocationName,
    QuantumTravelState, TelemetryStreamResponse, VehicleComponentDeploymentState,
    VehicleMasterMode, VehicleState, WeaponsFrame,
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
    pub quantum: Quantum,
    pub defence: Defence,
    pub lamps: Vec<Lamp>,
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
    pub vtol: Option<Control>,
    pub lights: Option<Control>,
    pub coupled: Option<Control>,
    pub g_safe: Option<Control>,
    pub esp: Option<Control>,
    pub speed_limiter: Option<Control>,
    pub gravity_comp: Option<Control>,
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
    pub door_lock: Option<Control>,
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

impl PanelState {
    /// The state without any data: every value a dash, every lamp without state.
    pub fn empty() -> Self {
        Self {
            lamps: lamps(None),
            ..Self::default()
        }
    }

    /// The state for one frame.
    pub fn from_frame(frame: &TelemetryStreamResponse) -> Self {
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
            controls: controls(vehicle, weapons, actor),
            flight: vehicle.map(flight).unwrap_or_default(),
            shields: vehicle.map(shields).unwrap_or_default(),
            quantum: vehicle.map(quantum).unwrap_or_default(),
            defence: weapons.map(defence).unwrap_or_default(),
            lamps: lamps(vehicle),
        }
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

fn controls(vehicle: Option<&VehicleState>, weapons: Option<&WeaponsFrame>, actor: Option<&ActorState>) -> Controls {
    let mut out = Controls::default();
    if let Some(v) = vehicle {
        out.lights = Some(on_off(v.lights_enabled));
        out.starmap = press();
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
        }
        if let Some(doors) = v.doors.as_ref() {
            out.doors = Some(match doors.open_state() {
                DoorOpenState::Opened => Control { text: "OPEN", on: true, switchable: true },
                DoorOpenState::Closed => Control { text: "CLOSED", on: false, switchable: true },
                DoorOpenState::Unspecified => Control { text: "—", on: false, switchable: true },
            });
            out.door_lock = Some(match doors.lock_state() {
                DoorLockState::Locked => Control { text: "LOCKED", on: true, switchable: true },
                DoorLockState::Unlocked => Control { text: "UNLOCKED", on: false, switchable: true },
                DoorLockState::Unspecified => Control { text: "—", on: false, switchable: true },
            });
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
                out.prox_assist = setting(s.ifcs_proximity_assist.as_ref());
            }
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
