//! Simulator: the SDK mock server with a made-up flight.
//!
//! The mock server (`sc-telemetry-mock`) speaks the same protocol as the game. Here it plays a
//! loop of invented frames, so the test tool has something to show without the game. The data is
//! ours, not recorded from a player.

use std::time::Duration;

use sc_telemetry_mock::{ListActions, MockServer};
use sc_telemetry_proto::v1::{
    vehicle_annunciator::AnnunciatorState, ActorCrewRole, ActorFrame, ActorLocation,
    ActorLocomotionState, ActorOperatorMode, ActorState, ActorVitals, FrameHeader, GameFrame,
    GameState, Gauge, LocationName, QuantumTravelState, TelemetryStreamResponse,
    TriggerableAction, VehicleAnnunciator, VehicleComponentDeploymentState, VehicleFlight,
    VehicleFlightInstruments, VehicleFlightState, VehicleFrame, VehicleMasterMode,
    VehicleMasterModeState, VehiclePowerState, VehicleQuantumTravel, VehicleShields, VehicleState,
    VehicleType,
};

/// The passphrase of the simulator. It is fixed; the simulator holds no secrets.
pub const PASSPHRASE: &str = "glassorb-simulator";

/// The game sends a frame every 50 ms by default.
pub const INTERVAL: Duration = Duration::from_millis(50);

/// Length of the invented flight, in frames (60 s), and how often it repeats (10 minutes).
/// After the last frame the mock server keeps sending that frame.
const LOOP_FRAMES: u64 = 1200;
const LOOPS: u64 = 10;

/// A few of the actions the game offers, with their real names and categories, so the action
/// list looks like the real one. The game's own list is the authority; see the test plan.
const ACTIONS: &[(&str, &str, bool)] = &[
    ("v_lights", "lights_controller", false),
    ("v_lights_on", "lights_controller", false),
    ("v_lights_off", "lights_controller", false),
    ("v_flightready", "spaceship_general", false),
    ("v_toggle_landing_system", "spaceship_movement", false),
    ("v_deploy_landing_system", "spaceship_movement", false),
    ("v_retract_landing_system", "spaceship_movement", false),
    ("v_master_mode_cycle", "spaceship_movement", false),
    ("v_master_mode_set_nav", "spaceship_movement", false),
    ("v_master_mode_set_scm", "spaceship_movement", false),
    ("v_atc_request", "spaceship_movement", false),
    ("v_power_toggle", "spaceship_power", false),
    ("v_power_toggle_shields", "spaceship_power", false),
    ("v_power_toggle_thrusters", "spaceship_power", false),
    ("v_power_toggle_weapons", "spaceship_power", false),
    ("v_toggle_qdrive_engagement", "spaceship_quantum", false),
    ("v_invoke_ping", "spaceship_radar", true),
];

/// Starts the mock server on a free local port with the invented flight.
pub async fn start() -> MockServer {
    MockServer::builder()
        .frames(flight())
        .interval(INTERVAL)
        .passphrase(PASSPHRASE)
        .list_actions(ListActions::Ok(actions()))
        .start()
        .await
}

fn actions() -> Vec<TriggerableAction> {
    ACTIONS
        .iter()
        .map(|(name, category, holdable)| TriggerableAction {
            action_name: (*name).to_owned(),
            category: (*category).to_owned(),
            holdable: *holdable,
        })
        .collect()
}

/// The invented flight: take-off, a climb with changing speed, one cooler warning, descent.
pub fn flight() -> Vec<TelemetryStreamResponse> {
    (0..LOOP_FRAMES * LOOPS).map(frame).collect()
}

fn frame(sequence: u64) -> TelemetryStreamResponse {
    // Seconds into the 60 s loop.
    let t = (sequence % LOOP_FRAMES) as f32 * INTERVAL.as_secs_f32();
    let phase = t / 60.0 * std::f32::consts::TAU;
    // 0 at the start and end of the loop, 1 in the middle.
    let climb = (1.0 - phase.cos()) / 2.0;

    let gear = match t {
        t if t < 6.0 => VehicleComponentDeploymentState::Deployed,
        t if t < 9.0 => VehicleComponentDeploymentState::Retracting,
        t if t < 51.0 => VehicleComponentDeploymentState::Retracted,
        t if t < 54.0 => VehicleComponentDeploymentState::Deploying,
        _ => VehicleComponentDeploymentState::Deployed,
    };
    let cooler_warning = (30.0..40.0).contains(&t);
    let fuel_used = sequence as f32 / (LOOP_FRAMES * LOOPS) as f32;

    let annunciators = VehicleAnnunciator {
        pwr: AnnunciatorState::Nominal.into(),
        wpn: AnnunciatorState::Off.into(),
        thr: AnnunciatorState::Nominal.into(),
        shld: AnnunciatorState::Nominal.into(),
        cool: if cooler_warning {
            AnnunciatorState::MinorFlashing.into()
        } else {
            AnnunciatorState::Nominal.into()
        },
        qdrv: AnnunciatorState::Nominal.into(),
        radr: AnnunciatorState::Nominal.into(),
        prox: AnnunciatorState::Nominal.into(),
        hit: AnnunciatorState::Nominal.into(),
        misl: AnnunciatorState::Nominal.into(),
    };

    let flight = VehicleFlight {
        state: Some(VehicleFlightState {
            is_landed: !(3.0..57.0).contains(&t),
            gear: Some(gear.into()),
            vtol: None,
            transformation: None,
        }),
        settings: None,
        instruments: Some(VehicleFlightInstruments {
            speed: 220.0 * climb,
            hydrogen_fuel: 0.90 - 0.25 * fuel_used,
            quantum_fuel: Some(0.94),
            altitude: Some(120.0 + 2400.0 * climb),
            radar_altitude: 2400.0 * climb,
            vertical_speed_indicator: 126.0 * phase.sin(),
            atmospheric_density: 1.1 - 0.3 * climb,
            heading: (90.0 + t * 3.0) % 360.0,
            ..VehicleFlightInstruments::default()
        }),
    };

    let vehicle = VehicleState {
        name: "GlassOrb Simulator Ship".to_owned(),
        class_name: "SIM_TestShip".to_owned(),
        manufacturer: "Roberts Space Industries".to_owned(),
        r#type: VehicleType::Spaceship.into(),
        lights_enabled: true,
        annunciators: Some(annunciators),
        flight: Some(flight),
        power: Some(VehiclePowerState {
            powerplants: true,
            engines: true,
            weapons: false,
            coolers: true,
            life_support: true,
            gravity_generators: true,
            sensors: true,
            shield_generators: true,
            shield_emitters: true,
        }),
        shields: Some(VehicleShields {
            level: 1.0,
            faces: vec![1.0, 1.0, 1.0, 1.0],
        }),
        health: Some(1.0),
        master_mode: Some(VehicleMasterModeState {
            mode: VehicleMasterMode::Scm.into(),
            spooled: true,
        }),
        quantum_travel: Some(VehicleQuantumTravel {
            state: QuantumTravelState::Idle.into(),
            ..VehicleQuantumTravel::default()
        }),
        ..VehicleState::default()
    };

    let actor = ActorFrame {
        vitals: Some(ActorVitals {
            health: Some(Gauge { current: 100.0, max: 100.0 }),
            heart_rate: 78.0 + 14.0 * climb,
            ..ActorVitals::default()
        }),
        state: Some(ActorState {
            locomotion: ActorLocomotionState::Seated.into(),
            crew_role: ActorCrewRole::Pilot.into(),
            seat_name: "Pilot".to_owned(),
            operator_mode: Some(ActorOperatorMode::Flight.into()),
            location: Some(ActorLocation {
                hierarchy: vec![
                    LocationName { id: "sim_system".to_owned(), display_name: "Simulator System".to_owned() },
                    LocationName { id: "sim_field".to_owned(), display_name: "Test Field".to_owned() },
                ],
                jurisdiction: None,
                armistice_zone: false,
            }),
            player_name: "Simulator".to_owned(),
            ..ActorState::default()
        }),
        environment: None,
    };

    TelemetryStreamResponse {
        header: Some(FrameHeader {
            sequence: sequence + 1,
            game_time_unix_ms: 1_800_000_000_000 + (sequence as i64) * 50,
        }),
        vehicle: Some(VehicleFrame { state: Some(vehicle) }),
        actor: Some(actor),
        game: Some(GameFrame {
            state: GameState::InGame.into(),
            menu_open: false,
            game_mode: "simulator".to_owned(),
            debug: None,
        }),
        ..TelemetryStreamResponse::default()
    }
}
