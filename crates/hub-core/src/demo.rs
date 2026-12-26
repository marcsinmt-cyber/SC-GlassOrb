//! The built-in demo flight of the simulator: invented data, not recorded from a player.
//!
//! A 90 second loop: take-off in SCM, climb, change to NAV, calibrate, a quantum jump, back to
//! SCM, descent and landing. It exists so that the app shows something without the game and
//! without a private recording. It follows what the recorded flight showed about the real data
//! (no altitude or radar altitude in space, shields off in NAV, destination only during a jump).
//!
//! The simulator plays [`tour`]: the same flight in six ships in turn, with a few seconds on
//! foot in between, so the change of ship, shield picture and theme can be seen without the game.

use std::time::Duration;

use sc_telemetry_proto::v1::{
    countermeasures::CountermeasureType, vehicle_annunciator::AnnunciatorState, ActorCrewRole,
    ActorContract, ActorEnvironment, ActorFrame, ActorLocation, ActorLocomotionState,
    ActorOperatorMode, ActorState, ActorVitals, Availability, ContractDetails, ContractObjective,
    Countermeasures, FrameHeader, GameDebugInfo, GameFrame, GameState, Gauge, LocationName,
    NetworkStats, QuantumTravelState, ServerPerformance,
    TelemetryStreamResponse, VehicleAnnunciator, VehicleComponentDeploymentState, VehicleFlight,
    VehicleFlightInstruments, VehicleFlightSettings, VehicleFlightState, VehicleFrame,
    VehicleDoorState, VehicleMasterMode, VehicleMasterModeState, VehiclePowerState,
    VehicleQuantumTravel, VehicleShields, VehicleState, VehicleThrusterBoost, VehicleType,
    VideoMemory, WeaponsFrame, WeaponsSettings,
};
use sc_telemetry_proto::v1::vehicle_door_state::{DoorLockState, DoorOpenState};

/// The game sends a frame about every 50 ms.
pub const INTERVAL: Duration = Duration::from_millis(50);

const LOOP_SECONDS: f32 = 90.0;
const LOOP_FRAMES: u64 = 1800;

/// The tour starts at this second of the first ship's flight, shortly before its landing. So the
/// first change of ship comes about ten seconds after every start of the simulator.
const TOUR_START: f32 = 80.0;
const ON_FOOT_FRAMES: usize = 100;

struct DemoShip {
    name: &'static str,
    class_name: &'static str,
    manufacturer: &'static str,
}

const RSI: DemoShip = DemoShip {
    name: "Constellation Andromeda",
    class_name: "RSI_Constellation_Andromeda",
    manufacturer: "Roberts Space Industries",
};
const ANVIL: DemoShip = DemoShip {
    name: "F7C Hornet Mk II",
    class_name: "ANVL_Hornet_F7C_Mk2",
    manufacturer: "Anvil Aerospace",
};
const DRAKE: DemoShip = DemoShip {
    name: "Cutlass Black",
    class_name: "DRAK_Cutlass_Black",
    manufacturer: "Drake Interplanetary",
};
const ORIGIN: DemoShip = DemoShip {
    name: "M80",
    class_name: "ORIG_m80",
    manufacturer: "Origin Jumpworks",
};
const GREYS: DemoShip = DemoShip {
    name: "Shiv",
    class_name: "GLSN_Shiv",
    manufacturer: "Grey's Market",
};
/// A ship of a maker without a theme and without a ship model.
const NEUTRAL: DemoShip = DemoShip {
    name: "GlassOrb Demo Ship",
    class_name: "SIM_DemoShip",
    manufacturer: "Simulator",
};

/// One flight, in the neutral demo ship.
pub fn flight() -> Vec<TelemetryStreamResponse> {
    fly(&NEUTRAL)
}

/// What the simulator repeats: landing in the RSI ship, a flight each in the Anvil, the Drake,
/// the Origin, the Grey's Market and the neutral ship, then the RSI ship's flight up to where the tour started.
pub fn tour() -> Vec<TelemetryStreamResponse> {
    let start = (TOUR_START / INTERVAL.as_secs_f32()) as usize;
    let mut rsi = fly(&RSI);
    let mut frames = rsi.split_off(start);
    for next in [fly(&ANVIL), fly(&DRAKE), fly(&ORIGIN), fly(&GREYS), fly(&NEUTRAL), rsi] {
        let landed = frames.last().cloned().expect("a flight has frames");
        frames.extend(std::iter::repeat_n(on_foot(landed), ON_FOOT_FRAMES));
        frames.extend(next);
    }
    for (index, frame) in frames.iter_mut().enumerate() {
        frame.header = Some(header(index as u64));
    }
    frames
}

/// The player has left the seat: the game then sends no ship and no crew role.
fn on_foot(mut frame: TelemetryStreamResponse) -> TelemetryStreamResponse {
    frame.vehicle = None;
    frame.weapons = None;
    if let Some(actor) = frame.actor.as_mut().and_then(|a| a.state.as_mut()) {
        actor.locomotion = ActorLocomotionState::OnFoot.into();
        actor.crew_role = ActorCrewRole::Unspecified.into();
        actor.seat_name = String::new();
        actor.operator_mode = None;
    }
    frame
}

fn fly(ship: &DemoShip) -> Vec<TelemetryStreamResponse> {
    (0..LOOP_FRAMES).map(|index| frame(ship, index)).collect()
}

fn header(index: u64) -> FrameHeader {
    FrameHeader {
        sequence: index + 1,
        game_time_unix_ms: 1_800_000_000_000 + (index as i64) * 50,
    }
}

fn ramp(t: f32, from: f32, to: f32) -> f32 {
    ((t - from) / (to - from)).clamp(0.0, 1.0)
}

fn setting(active: bool) -> Option<Availability> {
    Some(Availability { enabled: true, active })
}

fn frame(ship: &DemoShip, index: u64) -> TelemetryStreamResponse {
    let t = index as f32 * INTERVAL.as_secs_f32();

    // Phases, in seconds: 0 on the pad, doors open · 3 doors closed and locked · 4 take-off ·
    // 8 out of the armistice zone · 24 NAV · 30 calibrated · 34 jump · 54 arrival and cooldown ·
    // 60 SCM · 62 descent · 80 armistice zone · 84 gear down · 88 landed · 89 doors unlocked.
    let nav = (24.0..60.0).contains(&t);
    let in_space = (30.0..62.0).contains(&t);
    let jumping = (34.0..54.0).contains(&t);
    let climb = ramp(t, 4.0, 30.0) - ramp(t, 62.0, 88.0);
    let landed = !(4.0..88.0).contains(&t);

    let gear = match t {
        t if t < 6.0 => VehicleComponentDeploymentState::Deployed,
        t if t < 9.0 => VehicleComponentDeploymentState::Retracting,
        t if t < 81.0 => VehicleComponentDeploymentState::Retracted,
        t if t < 84.0 => VehicleComponentDeploymentState::Deploying,
        _ => VehicleComponentDeploymentState::Deployed,
    };
    let boosting = (10.0..18.0).contains(&t);
    let boost_reserves = 1.0 - 0.9 * ramp(t, 10.0, 18.0) + 0.9 * ramp(t, 18.0, 40.0);
    let shield_level = if nav { 0.0 } else { ramp(t, 60.0, 66.0).max(if t < 24.0 { 1.0 } else { 0.0 }) };
    let rear_hit = (70.0..76.0).contains(&t);

    let way = ramp(t, 34.0, 54.0);
    let quantum = VehicleQuantumTravel {
        state: match t {
            t if (30.0..34.0).contains(&t) => QuantumTravelState::Aligning,
            _ if jumping => QuantumTravelState::Traveling,
            t if (54.0..60.0).contains(&t) => QuantumTravelState::Cooldown,
            _ => QuantumTravelState::Idle,
        }
        .into(),
        spool_ratio: if nav { ramp(t, 24.0, 28.0) } else { 0.0 },
        calibration_ratio: if (26.0..54.0).contains(&t) { ramp(t, 26.0, 30.0) } else { 0.0 },
        destination: (30.0..54.0).contains(&t).then(|| LocationName {
            id: "demo_station".to_owned(),
            display_name: "Demo Station Alpha".to_owned(),
        }),
        eta_seconds: jumping.then_some(54.0 - t),
        // As in the recording: slow at both ends, fast in the middle.
        remaining_distance_m: jumping.then_some(24.0e9 * (1.0 - f64::from(way * way * (3.0 - 2.0 * way)))),
    };

    let instruments = VehicleFlightInstruments {
        speed: if jumping { 310.0 } else { 20.0 + 200.0 * climb },
        hydrogen_fuel: 0.92 - 0.10 * t / LOOP_SECONDS,
        quantum_fuel: Some(0.88 - 0.20 * ramp(t, 34.0, 54.0)),
        g_meter: Some(Gauge {
            current: if landed { 1.0 } else { 1.0 + 1.8 * (t * 0.7).sin().abs() * if boosting { 1.5 } else { 0.4 } },
            max: 4.2,
        }),
        boost: Some(VehicleThrusterBoost {
            engaged: boosting,
            output: if boosting { 1.0 } else { 0.0 },
            reserves: boost_reserves,
            critical: boost_reserves < 0.15,
        }),
        altitude: (!in_space).then_some(140.0 + 9000.0 * climb),
        radar_altitude: if in_space { f32::MAX } else { 8.0 + 9000.0 * climb },
        vertical_speed_indicator: match t {
            t if (4.0..30.0).contains(&t) => 115.0,
            t if (62.0..88.0).contains(&t) => -115.0,
            _ => 0.0,
        },
        atmospheric_density: if in_space { 0.0 } else { 1.3 - 0.9 * climb },
        heading: if in_space { 0.0 } else { (40.0 + t * 2.5) % 360.0 },
    };

    let settings = VehicleFlightSettings {
        // As in the recording: coupled cannot be switched during the jump.
        ifcs_coupled: Some(Availability { enabled: !jumping, active: true }),
        ifcs_esp: setting(!jumping),
        ifcs_gravity_compensation: setting(true),
        ifcs_g_safe: setting(!boosting && !jumping),
        ifcs_cruise_mode: Some(Availability { enabled: false, active: false }),
        ifcs_speed_limiter: setting(t < 24.0),
        ifcs_proximity_assist: setting(t > 62.0),
        ..VehicleFlightSettings::default()
    };

    let annunciators = VehicleAnnunciator {
        pwr: AnnunciatorState::Nominal.into(),
        wpn: if nav { AnnunciatorState::Off } else { AnnunciatorState::Nominal }.into(),
        thr: if jumping { AnnunciatorState::MajorOn } else { AnnunciatorState::Nominal }.into(),
        shld: match () {
            () if nav => AnnunciatorState::Off,
            () if rear_hit => AnnunciatorState::MinorOn,
            () => AnnunciatorState::Nominal,
        }
        .into(),
        cool: AnnunciatorState::Nominal.into(),
        qdrv: if nav { AnnunciatorState::Nominal } else { AnnunciatorState::Off }.into(),
        radr: AnnunciatorState::Nominal.into(),
        prox: if (80.0..88.0).contains(&t) { AnnunciatorState::MinorOn } else { AnnunciatorState::Nominal }.into(),
        hit: if (70.0..72.0).contains(&t) { AnnunciatorState::MajorFlashing } else { AnnunciatorState::Nominal }.into(),
        misl: AnnunciatorState::Nominal.into(),
    };

    let vehicle = VehicleState {
        name: ship.name.to_owned(),
        class_name: ship.class_name.to_owned(),
        manufacturer: ship.manufacturer.to_owned(),
        r#type: VehicleType::Spaceship.into(),
        lights_enabled: !in_space,
        annunciators: Some(annunciators),
        flight: Some(VehicleFlight {
            state: Some(VehicleFlightState {
                is_landed: landed,
                gear: Some(gear.into()),
                vtol: Some(VehicleComponentDeploymentState::Retracted.into()),
                transformation: None,
            }),
            settings: Some(settings),
            instruments: Some(instruments),
        }),
        power: Some(VehiclePowerState {
            powerplants: true,
            engines: true,
            weapons: !nav,
            coolers: true,
            life_support: true,
            gravity_generators: true,
            sensors: true,
            shield_generators: !nav,
            shield_emitters: !nav,
        }),
        shields: Some(VehicleShields {
            level: if rear_hit { shield_level * 0.85 } else { shield_level },
            faces: vec![
                shield_level,
                if rear_hit { shield_level * 0.4 } else { shield_level },
                shield_level,
                shield_level,
            ],
        }),
        // The rear hit at 70 s costs 3 % of the hull, as in Martin's Galaxy recording of 2026-12-22.
        health: Some(if t < 70.0 { 1.0 } else if t < 76.0 { 1.0 - 0.03 * (t - 70.0) / 6.0 } else { 0.97 }),
        master_mode: Some(VehicleMasterModeState {
            mode: if nav { VehicleMasterMode::Navigation } else { VehicleMasterMode::Scm }.into(),
            spooled: !(24.0..25.0).contains(&t) && !(60.0..61.0).contains(&t),
        }),
        quantum_travel: Some(quantum),
        doors: Some(VehicleDoorState {
            open_state: if t < 3.0 { DoorOpenState::Opened } else { DoorOpenState::Closed }.into(),
            lock_state: if (3.0..89.0).contains(&t) { DoorLockState::Locked } else { DoorLockState::Unlocked }.into(),
        }),
        ..VehicleState::default()
    };

    let weapons = WeaponsFrame {
        settings: Some(WeaponsSettings {
            gimbals_locked: t < 66.0,
            staggered_fire: t >= 70.0,
            ..WeaponsSettings::default()
        }),
        countermeasures: vec![
            Countermeasures { r#type: CountermeasureType::Decoy.into(), amount: if t < 72.0 { 24 } else { 22 } },
            Countermeasures { r#type: CountermeasureType::Noise.into(), amount: 18 },
        ],
        ..WeaponsFrame::default()
    };

    let actor = ActorFrame {
        state: Some(ActorState {
            locomotion: ActorLocomotionState::Seated.into(),
            crew_role: ActorCrewRole::Pilot.into(),
            seat_name: "Pilot".to_owned(),
            // As in the recording: the seat is in quantum navigation mode while in NAV.
            operator_mode: Some(if nav { ActorOperatorMode::QuantumNavigation } else { ActorOperatorMode::Flight }.into()),
            location: Some(ActorLocation {
                hierarchy: vec![
                    LocationName { id: "sim_system".to_owned(), display_name: "Simulator System".to_owned() },
                    LocationName { id: "sim_planet".to_owned(), display_name: "Demo Planet".to_owned() },
                    LocationName { id: "sim_field".to_owned(), display_name: "Demo Field".to_owned() },
                ],
                jurisdiction: Some(LocationName { id: "sim_law".to_owned(), display_name: "Demo Authority".to_owned() }),
                armistice_zone: !(8.0..80.0).contains(&t),
            }),
            player_name: "Simulator".to_owned(),
            uec_balance: 184_250,
            tracked_contract: Some(ActorContract {
                revision: 1,
                details: Some(ContractDetails {
                    contract_id: "sim_delivery".to_owned(),
                    title: "Demo delivery to Demo Field".to_owned(),
                    giver_name: "Demo Authority".to_owned(),
                    current_objective: Some(ContractObjective { text: "Deliver 2/3 boxes to Demo Field".to_owned() }),
                    objectives_completed: 1,
                    objectives_total: 3,
                    ends_at_unix_ms: None,
                }),
            }),
            ..ActorState::default()
        }),
        // The pulse goes up with the take-off and the jump and settles after the landing.
        vitals: Some(ActorVitals {
            health: Some(Gauge { current: 100.0, max: 100.0 }),
            oxygen: Some(Gauge { current: 98.0, max: 100.0 }),
            hunger: Some(Gauge { current: 72.0 - t * 0.02, max: 100.0 }),
            thirst: Some(Gauge { current: 64.0 - t * 0.03, max: 100.0 }),
            body_temperature: Some(Gauge { current: 37.0, max: 42.0 }),
            heart_rate: 68.0 + 18.0 * (ramp(t, 3.0, 8.0) - ramp(t, 14.0, 24.0)) + 14.0 * (ramp(t, 33.0, 36.0) - ramp(t, 52.0, 58.0)),
            // In the cabin: the ship's gravity and air.
            gravity: 1.0,
            pressure: 1.0,
            intoxication_level: 0,
        }),
        environment: Some(ActorEnvironment {
            external_temperature: 21.0,
            ambient_radiation_rate: 0.0,
            breathable_atmosphere: true,
        }),
    };

    TelemetryStreamResponse {
        header: Some(header(index)),
        vehicle: Some(VehicleFrame { state: Some(vehicle) }),
        weapons: Some(weapons),
        actor: Some(actor),
        game: Some(GameFrame {
            state: GameState::InGame.into(),
            menu_open: false,
            game_mode: "simulator".to_owned(),
            debug: Some(debug_info(t)),
        }),
        ..TelemetryStreamResponse::default()
    }
}

/// Invented performance values for the top bar. Like the game's own they change once a second.
fn debug_info(t: f32) -> GameDebugInfo {
    let second = t.floor();
    let fps = 88.0 + 14.0 * (second * 0.35).sin();
    let server_fps = 24.0 + 6.0 * (second * 0.2).sin();
    GameDebugInfo {
        fps,
        frame_time_ms: 1000.0 / fps,
        vram: Some(VideoMemory { used_mb: 10_000 + second as u32 * 12, budget_mb: 15_000 }),
        network: Some(NetworkStats { ping_ms: 26.0 + 7.0 * (second * 0.5).sin(), ..NetworkStats::default() }),
        server: Some(ServerPerformance { fps: server_fps, ..ServerPerformance::default() }),
        shard_id: Some("demo-shard-001".to_owned()),
        shard_name: Some("DEMO 001".to_owned()),
        ..GameDebugInfo::default()
    }
}
