//! Automated tests of the core: the panel state rules and the link against the SDK mock server.
//!
//! The mock server speaks the same protocol as the game, so these tests need no game.
//! They must not assume frame counts or exact timing: Windows timers are coarse and the SDK
//! hands on only the newest frame.

use std::time::{Duration, Instant};

use glassorb_hub_core::link::{read_recording, replay_info, STALE_AFTER};
use glassorb_hub_core::panel::{Control, JumpMemory, PanelState, LAMP_CODES};
use glassorb_hub_core::{demo, Link, LinkState, Source};
use sc_telemetry_mock::{capture, MockServer};
use sc_telemetry_proto::v1::{
    vehicle_annunciator::AnnunciatorState,
    vehicle_door_state::{DoorLockState, DoorOpenState},
    ActorLocomotionState, ActorOperatorMode, ActorState, Availability, Gauge, TelemetryStreamResponse,
    VehicleDoorState, VehicleMasterMode, VehicleState,
};

const WAIT: Duration = Duration::from_secs(15);

/// The demo frame at `seconds` into the flight.
fn demo_frame(seconds: f32) -> TelemetryStreamResponse {
    let index = (seconds / demo::INTERVAL.as_secs_f32()) as usize;
    demo::flight().swap_remove(index)
}

fn vehicle(frame: &mut TelemetryStreamResponse) -> &mut VehicleState {
    frame.vehicle.as_mut().and_then(|v| v.state.as_mut()).expect("the demo flight has a ship")
}

fn actor(frame: &mut TelemetryStreamResponse) -> &mut ActorState {
    frame.actor.as_mut().and_then(|a| a.state.as_mut()).expect("the demo flight has an actor")
}

fn text(control: Option<Control>) -> Option<&'static str> {
    control.map(|c| c.text)
}

async fn wait_for(link: &Link, what: &str, ready: impl Fn(&LinkState) -> bool) -> LinkState {
    let deadline = Instant::now() + WAIT;
    loop {
        let state = link.state();
        if ready(&state) {
            return state;
        }
        assert!(Instant::now() < deadline, "never saw: {what}. Last connection state: {:?}", state.conn);
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
}

// ---------------------------------------------------------------- panel state

#[test]
fn without_data_everything_is_empty() {
    let state = PanelState::empty();
    assert!(state.ship.is_none());
    assert!(state.controls.gear.is_none());
    assert!(state.flight.speed.is_none());
    assert_eq!(state.lamps.len(), 10);
    assert!(state.lamps.iter().all(|lamp| lamp.level == "none" && !lamp.flashing));
    assert_eq!(state.lamps.iter().map(|l| l.code).collect::<Vec<_>>(), LAMP_CODES);
}

#[test]
fn on_foot_there_is_no_ship_but_a_location() {
    let mut frame = demo_frame(10.0);
    frame.vehicle = None;
    frame.weapons = None;
    let state = PanelState::from_frame(&frame);
    assert!(state.ship.is_none());
    assert!(state.controls.lights.is_none());
    assert!(state.controls.gimbals.is_none());
    assert!(state.flight.speed.is_none());
    assert!(state.defence.decoy.is_none());
    assert_eq!(state.crew.location.as_deref(), Some("Demo Field"));
    assert!(state.lamps.iter().all(|lamp| lamp.level == "none"));
}

#[test]
fn near_the_ground_all_instruments_read() {
    let state = PanelState::from_frame(&demo_frame(12.0));
    assert_eq!(state.ship.as_ref().map(|s| s.name.as_str()), Some("GlassOrb Demo Ship"));
    assert_eq!(state.crew.role, Some("PILOT"));
    assert_eq!(state.flight.master_mode, Some("SCM"));
    assert!(state.flight.speed.is_some());
    assert!(state.flight.altitude.is_some());
    assert!(state.flight.radar_altitude.is_some());
    assert!(state.flight.heading.is_some());
    assert!(state.shields.powered);
    assert_eq!(state.shields.faces.len(), 4);
    assert_eq!(state.defence.decoy, Some(24));
    assert_eq!(state.defence.noise, Some(18));
}

#[test]
fn in_space_altitudes_and_heading_are_no_data_not_zero() {
    let state = PanelState::from_frame(&demo_frame(40.0));
    assert_eq!(state.flight.master_mode, Some("NAV"));
    assert_eq!(state.flight.altitude, None);
    assert_eq!(state.flight.radar_altitude, None, "the game's 'no ground' value must not be shown");
    assert_eq!(state.flight.heading, None, "the heading means nothing away from a planet");
    assert!(state.flight.speed.is_some());
    assert!(!state.shields.powered);
    assert_eq!(state.quantum.state, Some("TRAVELING"));
    assert_eq!(state.quantum.destination.as_deref(), Some("Demo Station Alpha"));
    assert!(state.quantum.eta_seconds.is_some());
    assert!(state.quantum.distance_m.is_some());
}

#[test]
fn performance_values_only_with_the_games_debug_info() {
    let mut frame = demo_frame(12.0);
    let perf = PanelState::from_frame(&frame).perf;
    assert!(perf.server_fps.is_some() && perf.fps.is_some() && perf.ping_ms.is_some() && perf.vram_mb.is_some());
    assert_eq!(perf.shard.as_deref(), Some("DEMO 001"));

    // In the main menu: no game server, so no ping, no server FPS and no shard, but FPS.
    let debug = frame.game.as_mut().unwrap().debug.as_mut().unwrap();
    debug.network = None;
    debug.server = None;
    debug.shard_name = Some(" ".to_owned());
    let menu = PanelState::from_frame(&frame).perf;
    assert!(menu.fps.is_some());
    assert_eq!((menu.server_fps, menu.ping_ms), (None, None), "no data, never zero");
    assert_eq!(menu.shard.as_deref(), Some("demo-shard-001"), "the id stands in for a missing name");

    // The game option "Game Telemetry Debug Info" is off.
    frame.game.as_mut().unwrap().debug = None;
    assert_eq!(PanelState::from_frame(&frame).perf, Default::default());
}

#[test]
fn quantum_target_only_while_the_game_sends_one() {
    let state = PanelState::from_frame(&demo_frame(12.0));
    assert_eq!(state.quantum.state, Some("IDLE"));
    assert_eq!(state.quantum.destination, None);
    assert_eq!(state.quantum.eta_seconds, None);
    assert_eq!(state.quantum.distance_m, None);
}

#[test]
fn a_jump_shows_its_progress_by_distance_from_its_first_frame() {
    let mut jump = JumpMemory::default();
    let mut at = |seconds: f32| {
        let frame = demo_frame(seconds);
        jump.observe(&frame);
        PanelState::from_frame(&frame).with_jump(&jump).quantum.progress
    };
    assert_eq!(at(20.0), None, "no jump");
    assert_eq!(at(31.0), Some(0.0), "aligning");
    assert_eq!(at(35.0), Some(0.0), "the first frame of the jump is its start");
    // The demo jump starts slowly: 99.3 % of its 24 Gm are left at 35 s, half of them at 44 s.
    let under_way = at(44.0).expect("under way");
    assert!((under_way - (1.0 - 0.5 / 0.99275)).abs() < 0.01, "{under_way}");
    assert_eq!(at(56.0), None, "cooling down");
}

#[test]
fn a_jump_without_its_start_shows_no_progress_and_ends_full() {
    let travelling = demo_frame(44.0);
    assert_eq!(PanelState::from_frame(&travelling).quantum.progress, None, "the start is not known");

    let mut jump = JumpMemory::default();
    jump.observe(&travelling);
    let mut cleared = travelling.clone();
    let travel = vehicle(&mut cleared).quantum_travel.as_mut().unwrap();
    (travel.eta_seconds, travel.remaining_distance_m) = (None, None);
    jump.observe(&cleared);
    let progress = PanelState::from_frame(&cleared).with_jump(&jump).quantum.progress;
    assert_eq!(progress, Some(1.0), "the game cleared the distance left at the end of the jump");

    jump.observe(&demo_frame(20.0));
    assert_eq!(jump, JumpMemory::default(), "the next jump starts afresh");
}

#[test]
fn a_jump_counts_the_route_not_the_clock() {
    let mut start = demo_frame(35.0);
    let mut later = demo_frame(44.0);
    // As in the game: the time runs evenly, the ship has covered only a tenth of the route.
    let first = vehicle(&mut start).quantum_travel.as_mut().unwrap().remaining_distance_m.unwrap();
    vehicle(&mut later).quantum_travel.as_mut().unwrap().remaining_distance_m = Some(first * 0.9);
    let mut jump = JumpMemory::default();
    jump.observe(&start);
    jump.observe(&later);
    let progress = PanelState::from_frame(&later).with_jump(&jump).quantum.progress.unwrap();
    assert!((progress - 0.1).abs() < 1e-4, "{progress}");
}

#[test]
fn a_setting_shows_its_state_even_when_it_cannot_be_switched() {
    let mut frame = demo_frame(12.0);
    let settings = vehicle(&mut frame).flight.as_mut().unwrap().settings.as_mut().unwrap();
    settings.ifcs_coupled = Some(Availability { enabled: false, active: true });
    settings.ifcs_esp = Some(Availability { enabled: true, active: false });
    settings.ifcs_g_safe = None;
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!(controls.coupled, Some(Control { text: "ON", on: true, switchable: false }));
    assert_eq!(controls.esp, Some(Control { text: "OFF", on: false, switchable: true }));
    assert_eq!(controls.g_safe, None);
}

#[test]
fn gear_shows_every_deployment_state() {
    let texts: Vec<_> = [5.0, 7.0, 20.0, 82.0, 86.0]
        .into_iter()
        .map(|t| PanelState::from_frame(&demo_frame(t)).controls.gear.expect("gear state").text)
        .collect();
    assert_eq!(texts, ["DOWN", "RETRACTING", "UP", "DEPLOYING", "DOWN"]);
}

#[test]
fn master_mode_tiles_show_the_mode_and_its_spooling() {
    let mut frame = demo_frame(40.0);
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!(controls.nav_mode, Some(Control { text: "ON", on: true, switchable: true }));
    assert_eq!(controls.scm_mode, Some(Control { text: "OFF", on: false, switchable: true }));

    let mode = vehicle(&mut frame).master_mode.as_mut().unwrap();
    mode.mode = VehicleMasterMode::Scm.into();
    mode.spooled = false;
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!(text(controls.nav_mode), Some("OFF"));
    assert_eq!(controls.scm_mode, Some(Control { text: "SPOOLING", on: true, switchable: true }));

    vehicle(&mut frame).master_mode = None;
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!((controls.nav_mode, controls.scm_mode), (None, None), "a ship without master modes");
}

#[test]
fn quantum_nav_follows_the_operator_mode_of_the_seat() {
    let mut frame = demo_frame(40.0);
    assert_eq!(text(PanelState::from_frame(&frame).controls.quantum_nav), Some("ON"));
    actor(&mut frame).operator_mode = Some(ActorOperatorMode::Flight.into());
    assert_eq!(text(PanelState::from_frame(&frame).controls.quantum_nav), Some("OFF"));
    actor(&mut frame).operator_mode = None;
    assert_eq!(PanelState::from_frame(&frame).controls.quantum_nav, None, "not seated: no state");
}

#[test]
fn doors_show_what_the_game_reports_and_the_lock_only_tap() {
    let mut frame = demo_frame(1.0);
    let tap = Some(Control { text: "TAP", on: false, switchable: true });
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!(controls.doors, Some(Control { text: "OPEN", on: true, switchable: true }));
    assert_eq!(controls.door_lock, tap, "the game does not report the lock (B-001)");

    let controls = PanelState::from_frame(&demo_frame(40.0)).controls;
    assert_eq!(controls.doors, Some(Control { text: "CLOSED", on: false, switchable: true }));
    assert_eq!(controls.door_lock, tap, "LOCKED from the game is not shown either");

    vehicle(&mut frame).doors = Some(VehicleDoorState {
        open_state: DoorOpenState::Unspecified.into(),
        lock_state: DoorLockState::Unspecified.into(),
    });
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!(text(controls.doors), Some("—"), "neither open nor closed is not shown as closed");
    assert_eq!(controls.door_lock, tap);

    vehicle(&mut frame).doors = None;
    let controls = PanelState::from_frame(&frame).controls;
    assert_eq!((controls.doors, controls.door_lock), (None, None), "a ship without doors");
}

#[test]
fn vtol_shows_its_state_or_tap_when_the_game_sends_none() {
    let mut frame = demo_frame(40.0);
    assert_eq!(text(PanelState::from_frame(&frame).controls.vtol), Some("OFF"));
    vehicle(&mut frame).flight.as_mut().unwrap().state.as_mut().unwrap().vtol = None;
    assert_eq!(text(PanelState::from_frame(&frame).controls.vtol), Some("TAP"), "the RSI Galaxy sends none (B-003)");
    frame.vehicle = None;
    assert_eq!(PanelState::from_frame(&frame).controls.vtol, None, "no vehicle, no VTOL");
}

#[test]
fn hull_is_the_ships_overall_health() {
    assert_eq!(PanelState::from_frame(&demo_frame(40.0)).hull, Some(1.0));
    let hull = PanelState::from_frame(&demo_frame(80.0)).hull.unwrap();
    assert!((hull - 0.97).abs() < 1e-4, "after the rear hit of the demo: {hull}");
    let mut frame = demo_frame(40.0);
    vehicle(&mut frame).health = None;
    assert_eq!(PanelState::from_frame(&frame).hull, None, "no health source for the vehicle");
    vehicle(&mut frame).health = Some(1.2);
    assert_eq!(PanelState::from_frame(&frame).hull, Some(1.0));
    frame.vehicle = None;
    assert_eq!(PanelState::from_frame(&frame).hull, None, "no ship");
}

#[test]
fn proximity_assist_shows_no_state_only_that_the_ship_has_it() {
    let mut frame = demo_frame(70.0);
    assert_eq!(text(PanelState::from_frame(&frame).controls.prox_assist), Some("TAP"), "on in the demo, still no state (B-004)");
    vehicle(&mut frame).flight.as_mut().unwrap().settings.as_mut().unwrap().ifcs_proximity_assist = None;
    assert_eq!(PanelState::from_frame(&frame).controls.prox_assist, None, "a ship without proximity assist");
}

#[test]
fn actions_without_data_show_tap_where_they_apply() {
    let tap = Some(Control { text: "TAP", on: false, switchable: true });
    let controls = PanelState::from_frame(&demo_frame(40.0)).controls;
    for control in [
        controls.starmap,
        controls.atc_request,
        controls.loading_area,
        controls.docking_request,
        controls.seat_press,
        controls.player_press,
    ] {
        assert_eq!(control, tap);
    }
    // On foot: the vehicle's actions are gone, the player's stay (starmap and mobiGlas work anywhere).
    let mut frame = demo_frame(40.0);
    frame.vehicle = None;
    let controls = PanelState::from_frame(&frame).controls;
    assert!(controls.atc_request.is_none() && controls.doors.is_none() && controls.seat_press.is_none());
    assert!(controls.nav_mode.is_none() && controls.quantum_nav.is_none());
    assert_eq!((controls.starmap, controls.player_press), (tap.clone(), tap));
    // Without a player character (menus, loading) nothing applies.
    frame.actor = None;
    let controls = PanelState::from_frame(&frame).controls;
    assert!(controls.starmap.is_none() && controls.player_press.is_none());
}

#[test]
fn mining_scan_and_salvage_modes_follow_the_operator_mode_of_the_seat() {
    let mut frame = demo_frame(10.0);
    let modes = |frame: &TelemetryStreamResponse| {
        let c = PanelState::from_frame(frame).controls;
        [text(c.mining_mode), text(c.scan_mode), text(c.salvage_mode)]
    };
    assert_eq!(modes(&frame), [Some("OFF"); 3]);
    actor(&mut frame).operator_mode = Some(ActorOperatorMode::Mining.into());
    assert_eq!(modes(&frame), [Some("ON"), Some("OFF"), Some("OFF")]);
    actor(&mut frame).operator_mode = Some(ActorOperatorMode::Scanning.into());
    assert_eq!(modes(&frame), [Some("OFF"), Some("ON"), Some("OFF")]);
    actor(&mut frame).operator_mode = Some(ActorOperatorMode::Salvage.into());
    assert_eq!(modes(&frame), [Some("OFF"), Some("OFF"), Some("ON")]);
    actor(&mut frame).operator_mode = None;
    assert_eq!(modes(&frame), [None; 3], "not seated: no state");
}

#[test]
fn vitals_are_shares_of_their_maximum_and_absent_without_data() {
    let mut frame = demo_frame(10.0);
    {
        let actor = frame.actor.as_mut().unwrap();
        let vitals = actor.vitals.as_mut().unwrap();
        vitals.health = Some(Gauge { current: 50.0, max: 200.0 });
        vitals.oxygen = Some(Gauge { current: 3.0, max: 0.0 });
        vitals.thirst = None;
        vitals.intoxication_level = 2;
        actor.state.as_mut().unwrap().locomotion = ActorLocomotionState::OnFoot.into();
    }
    let player = PanelState::from_frame(&frame).player;
    let vitals = player.vitals.expect("the demo sends vitals");
    assert_eq!(vitals.health, Some(0.25));
    assert_eq!(vitals.oxygen, None, "a maximum of 0 is no reading");
    assert_eq!(vitals.thirst, None);
    assert_eq!(vitals.body_temp, Some(37.0));
    assert_eq!(vitals.intoxication, 2);
    assert_eq!(player.name.as_deref(), Some("Simulator"));
    assert_eq!(player.balance, Some(184_250));
    assert!(player.environment.is_some_and(|e| e.breathable));

    frame.actor.as_mut().unwrap().vitals = None;
    assert!(PanelState::from_frame(&frame).player.vitals.is_none());
    frame.actor = None;
    let player = PanelState::from_frame(&frame).player;
    assert!(player.name.is_none() && player.balance.is_none() && player.contract.is_none());
}

#[test]
fn the_tracked_contract_uses_kept_details_only_while_it_is_tracked() {
    let mut frame = demo_frame(10.0);
    let details = actor(&mut frame).tracked_contract.as_ref().unwrap().details.clone().unwrap();
    let contract = PanelState::from_frame(&frame).player.contract.expect("details in this frame");
    assert_eq!(contract.title, "Demo delivery to Demo Field");
    assert_eq!(contract.objective.as_deref(), Some("Deliver 2/3 boxes to Demo Field"));
    assert_eq!((contract.completed, contract.total, contract.ends_at_ms), (1, 3, None));

    actor(&mut frame).tracked_contract.as_mut().unwrap().details = None;
    assert!(PanelState::from_frame(&frame).player.contract.is_none(), "no details in this frame");
    let kept = PanelState::from_frame_with(&frame, Some(&details)).player.contract;
    assert_eq!(kept.map(|c| c.title), Some(details.title.clone()));
    actor(&mut frame).tracked_contract = None;
    assert!(PanelState::from_frame_with(&frame, Some(&details)).player.contract.is_none(), "no longer tracked");
}

#[test]
fn place_has_the_path_the_law_and_the_armistice_zone() {
    let state = PanelState::from_frame(&demo_frame(1.0));
    assert_eq!(state.place.path, ["Simulator System", "Demo Planet", "Demo Field"]);
    assert_eq!(state.place.jurisdiction.as_deref(), Some("Demo Authority"));
    assert_eq!(state.place.armistice, Some(true));
    assert_eq!(PanelState::from_frame(&demo_frame(40.0)).place.armistice, Some(false));

    let mut frame = demo_frame(1.0);
    let location = actor(&mut frame).location.as_mut().unwrap();
    location.jurisdiction = None;
    location.hierarchy[1].display_name.clear();
    let place = PanelState::from_frame(&frame).place;
    assert_eq!(place.path, ["Simulator System", "Demo Field"], "an empty name is left out");
    assert_eq!(place.jurisdiction, None);

    actor(&mut frame).location = None;
    let place = PanelState::from_frame(&frame).place;
    assert!(place.path.is_empty());
    assert_eq!(place.armistice, None, "no location: the zone is unknown, not open");
}

#[test]
fn power_tile_follows_the_power_plants_not_the_weapons() {
    let mut frame = demo_frame(12.0);
    vehicle(&mut frame).power.as_mut().unwrap().weapons = false;
    let controls = PanelState::from_frame(&frame).controls;
    assert!(controls.power.unwrap().on);
    assert!(!controls.weapons.unwrap().on);
}

#[test]
fn lamps_carry_level_and_flashing() {
    let mut frame = demo_frame(12.0);
    let lamps = vehicle(&mut frame).annunciators.as_mut().unwrap();
    lamps.wpn = AnnunciatorState::Off.into();
    lamps.shld = AnnunciatorState::MinorOn.into();
    lamps.hit = AnnunciatorState::MajorFlashing.into();
    lamps.misl = 99; // a value a later game version might add
    let state = PanelState::from_frame(&frame);
    let lamp = |code: &str| state.lamps.iter().find(|l| l.code == code).unwrap();
    assert_eq!((lamp("PWR").level, lamp("PWR").flashing), ("nominal", false));
    assert_eq!(lamp("WPN").level, "off");
    assert_eq!(lamp("SHLD").level, "minor");
    assert_eq!((lamp("HIT").level, lamp("HIT").flashing), ("major", true));
    assert_eq!(lamp("MISL").level, "none", "an unknown lamp state is not shown as nominal");
}

#[test]
fn the_state_serialises_with_the_names_the_ui_reads() {
    let json = serde_json::to_value(PanelState::from_frame(&demo_frame(12.0))).unwrap();
    assert!(json["flight"]["masterMode"].is_string());
    assert!(json["flight"]["radarAltitude"].is_number());
    assert!(json["controls"]["speedLimiter"]["switchable"].is_boolean());
    assert!(json["quantum"]["etaSeconds"].is_null());
    assert!(json["quantum"]["progress"].is_null());
    assert_eq!(json["lamps"][0]["code"], "PWR");
    assert!(json["controls"]["doorLock"]["text"].is_string());
    assert!(json["controls"]["quantumNav"]["on"].is_boolean());
    assert!(json["place"]["path"].is_array());
    assert!(json["place"]["armistice"].is_boolean());
    assert_eq!(json["ship"]["className"], "SIM_DemoShip");
    assert!(json["controls"]["miningMode"]["on"].is_boolean());
    assert!(json["controls"]["seatPress"]["text"].is_string());
    assert!(json["controls"]["playerPress"]["text"].is_string());
    assert!(json["player"]["vitals"]["heartRate"].is_number());
    assert!(json["player"]["vitals"]["bodyTemp"].is_number());
    assert!(json["player"]["environment"]["externalTemp"].is_number());
    assert!(json["player"]["crimeStat"].is_number());
    assert_eq!(json["player"]["contract"]["title"], "Demo delivery to Demo Field");
    assert!(json["player"]["contract"]["endsAtMs"].is_null());
}

// ---------------------------------------------------------------- link

#[tokio::test]
async fn idle_until_started() {
    let link = Link::new();
    let state = link.state();
    assert_eq!(state.conn.state, "idle");
    assert_eq!(state.conn.source, None);
    assert_eq!(state.panel, PanelState::empty());
}

#[test]
fn the_demo_changes_ships_with_a_walk_in_between() {
    let mut seen: Vec<Option<String>> = Vec::new();
    for frame in demo::tour() {
        let state = PanelState::from_frame(&frame);
        assert_eq!(state.ship.is_some(), state.crew.role == Some("PILOT"));
        let class = state.ship.map(|s| s.class_name);
        if seen.last() != Some(&class) {
            seen.push(class);
        }
    }
    let seen: Vec<_> = seen.iter().map(Option::as_deref).collect();
    let rsi = Some("RSI_Constellation_Andromeda");
    let anvil = Some("ANVL_Hornet_F7C_Mk2");
    let drake = Some("DRAK_Cutlass_Black");
    let origin = Some("ORIG_m80");
    let greys = Some("GLSN_Shiv");
    let neutral = Some("SIM_DemoShip");
    assert_eq!(seen, [rsi, None, anvil, None, drake, None, origin, None, greys, None, neutral, None, rsi]);

    let sequence: Vec<u64> = demo::tour().iter().map(|f| f.header.as_ref().unwrap().sequence).collect();
    assert!(sequence.windows(2).all(|pair| pair[1] == pair[0] + 1));
}

#[tokio::test]
async fn demo_flight_goes_live_and_stops() {
    let link = Link::new();
    link.start(Source::Demo).await.expect("the demo starts");
    let state = wait_for(&link, "live demo data", |s| s.conn.state == "live" && s.panel.ship.is_some()).await;
    assert_eq!(state.conn.source, Some("demo"));

    link.stop().await;
    let state = link.state();
    assert_eq!(state.conn.state, "idle");
    assert!(state.panel.ship.is_none());
}

#[tokio::test]
async fn game_source_reads_frames_with_the_right_passphrase() {
    let mock = MockServer::builder()
        .frames(demo::flight())
        .interval(Duration::from_millis(10))
        .passphrase("test-passphrase")
        .start()
        .await;
    let link = Link::new();
    link.start(Source::Game { port: mock.addr().port(), passphrase: "test-passphrase".to_owned() })
        .await
        .expect("connect starts");
    let state = wait_for(&link, "live data with a rate", |s| s.conn.state == "live" && s.conn.rate_hz.is_some()).await;
    assert_eq!(state.conn.source, Some("game"));
    assert!(state.panel.ship.is_some());
    link.stop().await;
}

#[tokio::test]
async fn wrong_passphrase_is_shown_as_rejected() {
    let mock = MockServer::builder()
        .frames(demo::flight())
        .passphrase("test-passphrase")
        .start()
        .await;
    let link = Link::new();
    link.start(Source::Game { port: mock.addr().port(), passphrase: "wrong".to_owned() })
        .await
        .expect("connect starts");
    let state = wait_for(&link, "rejected", |s| s.conn.state == "rejected").await;
    assert!(state.panel.ship.is_none());
    link.stop().await;
}

#[tokio::test]
async fn empty_passphrase_is_refused_before_connecting() {
    let link = Link::new();
    let error = link
        .start(Source::Game { port: 1, passphrase: "   ".to_owned() })
        .await
        .expect_err("an empty passphrase cannot connect");
    assert!(error.contains("empty"), "{error}");
    assert_eq!(link.state().conn.state, "idle");
}

#[tokio::test]
async fn no_game_is_offline_and_keeps_trying() {
    // A port nothing listens on: bind one, note it, close it.
    let port = {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.local_addr().unwrap().port()
    };
    let link = Link::new();
    link.start(Source::Game { port, passphrase: "test-passphrase".to_owned() })
        .await
        .expect("connect starts");
    let state = wait_for(&link, "offline", |s| s.conn.state == "offline").await;
    assert!(!state.conn.detail.is_empty());
    assert!(state.panel.ship.is_none());
    link.stop().await;
}

#[tokio::test]
async fn a_silent_connection_turns_stale_and_keeps_the_last_values() {
    // The mock sends its frames and then nothing more, while the connection stays open.
    let mock = MockServer::builder()
        .frames(demo::flight().into_iter().take(5))
        .interval(Duration::from_millis(10))
        .passphrase("test-passphrase")
        .hang()
        .start()
        .await;
    let link = Link::new();
    link.start(Source::Game { port: mock.addr().port(), passphrase: "test-passphrase".to_owned() })
        .await
        .expect("connect starts");
    wait_for(&link, "the first frames", |s| s.conn.state == "live" && s.panel.ship.is_some()).await;
    tokio::time::sleep(Duration::from_millis(200)).await;

    // Shortly after the last frame it is still live: the game pauses after a quantum jump.
    assert_eq!(link.state_at(Instant::now() + Duration::from_secs(2)).conn.state, "live");
    let later = link.state_at(Instant::now() + STALE_AFTER + Duration::from_secs(2));
    assert_eq!(later.conn.state, "stale");
    assert!(later.conn.silent_secs.is_some_and(|secs| secs >= STALE_AFTER.as_secs()));
    assert!(later.panel.ship.is_some(), "stale values stay on the panel");
    link.stop().await;
}

#[tokio::test]
async fn the_link_keeps_the_contract_details_the_game_sends_once() {
    // The game sends the details in the first frame of a revision only. Later frames (here with a
    // different balance, to see when they arrive) leave them out.
    let first: Vec<_> = demo::flight().into_iter().take(20).collect();
    let mut later = first.clone();
    for frame in &mut later {
        let state = actor(frame);
        state.uec_balance = 1;
        state.tracked_contract.as_mut().unwrap().details = None;
    }
    let mock = MockServer::builder()
        .frames(first.into_iter().chain(later))
        .interval(Duration::from_millis(10))
        .passphrase("test-passphrase")
        .freeze()
        .start()
        .await;
    let link = Link::new();
    link.start(Source::Game { port: mock.addr().port(), passphrase: "test-passphrase".to_owned() })
        .await
        .expect("connect starts");
    wait_for(&link, "the contract", |s| s.panel.player.contract.is_some()).await;
    let state = wait_for(&link, "the frames without details", |s| s.panel.player.balance == Some(1)).await;
    assert_eq!(state.panel.player.contract.map(|c| c.title).as_deref(), Some("Demo delivery to Demo Field"));
    link.stop().await;
}

#[tokio::test]
async fn a_recording_replays_and_starts_again_at_its_end() {
    let path = std::env::temp_dir().join(format!("glassorb-hub-core-test-{}.sctcap", std::process::id()));
    let frames: Vec<_> = demo::flight().into_iter().take(40).collect();
    capture::write_file(&path, &frames).expect("write the recording");

    let read = read_recording(&path).expect("the recording reads back");
    let info = replay_info(&read);
    assert_eq!(info.frames, 40);
    assert_eq!(info.ship.as_deref(), Some("GlassOrb Demo Ship"));

    let link = Link::new();
    link.start(Source::Replay { path: path.clone(), repeat: true }).await.expect("replay starts");
    let state = wait_for(&link, "live replay", |s| s.conn.state == "live" && s.panel.ship.is_some()).await;
    assert_eq!(state.conn.source, Some("replay"));

    // 40 frames at 50 ms last two seconds. The flight then starts again; the panel never
    // falls back to "no data" and the connection never reads offline in between.
    let deadline = Instant::now() + Duration::from_secs(6);
    let mut restarts = 0;
    let mut was_live = true;
    while Instant::now() < deadline {
        let state = link.state();
        assert_ne!(state.conn.state, "offline");
        assert!(state.panel.ship.is_some(), "values stay while the flight starts again");
        let live = state.conn.state == "live";
        if live && !was_live {
            restarts += 1;
        }
        was_live = live;
        tokio::time::sleep(Duration::from_millis(20)).await;
    }
    assert!(restarts >= 1, "the replay started again at least once");
    link.stop().await;
    std::fs::remove_file(&path).ok();
}

#[tokio::test]
async fn a_file_that_is_no_recording_is_refused_with_a_message() {
    let path = std::env::temp_dir().join(format!("glassorb-hub-core-test-bad-{}.sctcap", std::process::id()));
    std::fs::write(&path, b"this is not a recording").unwrap();
    let link = Link::new();
    let error = link
        .start(Source::Replay { path: path.clone(), repeat: false })
        .await
        .expect_err("garbage is not a recording");
    assert!(error.contains("cannot be read"), "{error}");
    assert_eq!(link.state().conn.state, "idle");
    std::fs::remove_file(&path).ok();

    let missing = link.start(Source::Replay { path, repeat: false }).await.expect_err("a missing file");
    assert!(missing.contains("cannot be read"), "{missing}");
}

/// Runs over a real recording when `GLASSORB_CAPTURE` names one. Recordings are private and not
/// in the repository, so this test does nothing in the automated build.
#[test]
fn a_real_recording_converts_without_panic() {
    let Some(path) = std::env::var_os("GLASSORB_CAPTURE") else {
        return;
    };
    let frames = read_recording(std::path::Path::new(&path)).expect("the recording reads");
    let mut with_ship = 0;
    for frame in &frames {
        let state = PanelState::from_frame(frame);
        if state.ship.is_some() {
            with_ship += 1;
            assert!(state.flight.radar_altitude.is_none_or(|m| m < 1_000_000.0));
            assert!(state.flight.heading.is_none() || state.flight.altitude.is_some());
        } else {
            assert!(state.lamps.iter().all(|lamp| lamp.level == "none"));
        }
    }
    println!("{} frames, {with_ship} with a ship, {:?}", frames.len(), replay_info(&frames));
}
