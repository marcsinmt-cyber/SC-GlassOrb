//! Tests of the action gateway against the SDK mock server, which counts every request it gets.
//!
//! The licence guard (Star Citizen Developer Terms, section 4): one tap produces exactly one
//! action request, and nothing else produces any.
//!
//! As in `core.rs`, no test assumes frame counts or exact timing.

use std::collections::HashSet;
use std::path::Path;
use std::time::{Duration, Instant};

use glassorb_hub_core::{actions, demo, ControlId, Link, LinkState, Outcome, PlayerInput, Source};
use sc_telemetry_mock::{ListActions, MockServer, MockServerBuilder};
use sc_telemetry_proto::v1::{
    ActorCrewRole, ActorLocomotionState, ActorOperatorMode, TelemetryStreamResponse, TriggerGameActionStatus,
    VehicleMasterMode,
};
use tonic::Code;

const WAIT: Duration = Duration::from_secs(15);
/// Long enough for a wrongly repeated request to arrive (answers take a few milliseconds).
const SETTLE: Duration = Duration::from_millis(400);
const PASSPHRASE: &str = "test-passphrase";

/// One frame of the demo flight in NAV mode, repeated: the state does not change by itself.
fn steady_flight() -> Vec<TelemetryStreamResponse> {
    let frame = demo::flight().swap_remove((12.0 / demo::INTERVAL.as_secs_f32()) as usize);
    vec![frame; 50]
}

fn all_actions() -> Vec<(&'static str, &'static str)> {
    actions::sendable_actions()
}

fn game(frames: Vec<TelemetryStreamResponse>) -> MockServerBuilder {
    MockServer::builder()
        .frames(frames)
        .interval(Duration::from_millis(10))
        .passphrase(PASSPHRASE)
        .actions(all_actions())
}

async fn wait_for(link: &Link, what: &str, ready: impl Fn(&LinkState) -> bool) -> LinkState {
    let deadline = Instant::now() + WAIT;
    loop {
        let state = link.state();
        if ready(&state) {
            return state;
        }
        assert!(
            Instant::now() < deadline,
            "never saw: {what}. Last state: {:?} {:?}",
            state.conn,
            state.actions
        );
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
}

/// A link to `mock` with sending switched on, once it shows live data.
async fn connect(mock: &MockServer) -> Link {
    let link = Link::new();
    link.set_sending(true);
    link.start(Source::Game { port: mock.addr().port(), passphrase: PASSPHRASE.to_owned() })
        .await
        .expect("connect starts");
    wait_for(&link, "live data", |s| s.conn.state == "live" && s.panel.ship.is_some()).await;
    link
}

async fn connect_ready(mock: &MockServer) -> Link {
    let link = connect(mock).await;
    wait_for(&link, "tappable controls", |s| s.actions.status == "on" && !s.actions.tappable.is_empty()).await;
    link
}

/// The requests the mock received, after giving a wrong repeat time to arrive.
async fn requests(mock: &MockServer) -> Vec<String> {
    tokio::time::sleep(SETTLE).await;
    mock.counters().trigger_calls
}

// ---------------------------------------------------------------- licence guard

#[tokio::test]
async fn one_tap_sends_exactly_one_request() {
    let mock = game(steady_flight()).start().await;
    let link = connect_ready(&mock).await;

    let result = link.tap(ControlId::Gear, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Sent);
    assert!(result.requested);
    assert_eq!(requests(&mock).await, ["v_toggle_landing_system"]);
    assert_eq!(mock.counters().trigger_holds, [None], "a tap never holds an action");
    link.stop().await;
}

#[tokio::test]
async fn nothing_is_sent_without_a_tap() {
    // A whole flight with changing data, warnings and mode changes: the data alone sends nothing.
    let mock = game(demo::flight()).start().await;
    let link = connect_ready(&mock).await;
    mock.wait_for_frames_sent(100, WAIT).await;
    for _ in 0..50 {
        let _ = link.state();
        tokio::time::sleep(Duration::from_millis(5)).await;
    }
    assert!(mock.counters().trigger_calls.is_empty());
    link.stop().await;
    assert!(mock.counters().trigger_calls.is_empty(), "connecting, reading and stopping send nothing");
}

#[tokio::test]
async fn an_answer_other_than_ok_is_reported_and_not_repeated() {
    let cases = [
        (TriggerGameActionStatus::Filtered, Outcome::Blocked),
        (TriggerGameActionStatus::RateLimited, Outcome::TooFast),
        (TriggerGameActionStatus::MapInactive, Outcome::NotNow),
        (TriggerGameActionStatus::UnknownAction, Outcome::Unavailable),
        (TriggerGameActionStatus::Failed, Outcome::Failed),
        (TriggerGameActionStatus::HoldNotAllowed, Outcome::Failed),
    ];
    for (status, outcome) in cases {
        let mock = game(steady_flight()).trigger_status(status).start().await;
        let link = connect_ready(&mock).await;
        let result = link.tap(ControlId::Lights, PlayerInput::Tap).await;
        assert_eq!(result.outcome, outcome, "{status:?}");
        assert!(result.requested);
        assert_eq!(requests(&mock).await, ["v_lights"], "{status:?} must not be sent again");
        link.stop().await;
    }
}

#[tokio::test]
async fn a_failed_request_is_reported_and_not_repeated() {
    let mock = game(steady_flight()).fail_trigger(Code::Unavailable, "the game went away").start().await;
    let link = connect_ready(&mock).await;
    let result = link.tap(ControlId::Power, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Failed);
    assert_eq!(requests(&mock).await, ["v_power_toggle"]);
    link.stop().await;
}

#[tokio::test]
async fn with_sending_off_a_tap_sends_nothing() {
    let mock = game(steady_flight()).start().await;
    let link = connect_ready(&mock).await;
    link.set_sending(false);

    let state = link.state();
    assert_eq!(state.actions.status, "off");
    assert!(state.actions.tappable.is_empty());
    let result = link.tap(ControlId::Gear, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Off);
    assert!(!result.requested);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

#[tokio::test]
async fn sending_is_off_until_it_is_switched_on() {
    let mock = game(steady_flight()).start().await;
    let link = Link::new();
    link.start(Source::Game { port: mock.addr().port(), passphrase: PASSPHRASE.to_owned() })
        .await
        .expect("connect starts");
    wait_for(&link, "live data", |s| s.conn.state == "live" && s.panel.ship.is_some()).await;
    assert_eq!(link.tap(ControlId::Gear, PlayerInput::Tap).await.outcome, Outcome::Off);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

#[tokio::test]
async fn without_a_connection_a_tap_sends_nothing() {
    let link = Link::new();
    link.set_sending(true);
    let state = link.state();
    assert_eq!(state.actions.status, "idle");
    assert!(state.actions.tappable.is_empty());
    let result = link.tap(ControlId::Gear, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Off);
    assert!(!result.requested);
}

#[tokio::test]
async fn an_action_the_game_does_not_list_is_not_sent() {
    let listed: Vec<_> = all_actions().into_iter().filter(|(name, _)| *name != "v_vtol_toggle").collect();
    let mock = game(steady_flight()).actions(listed).start().await;
    let link = connect_ready(&mock).await;

    let state = link.state();
    assert!(!state.actions.tappable.contains(&ControlId::Vtol));
    assert!(state.actions.tappable.contains(&ControlId::Gear));
    let result = link.tap(ControlId::Vtol, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Unavailable);
    assert!(!result.requested);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

#[tokio::test]
async fn vtol_is_sent_although_the_game_reports_no_state_for_it() {
    // The RSI Galaxy in the live test of 2026-12-22 (bug B-003): VTOL works, the field is missing.
    let mut frames = steady_flight();
    for frame in &mut frames {
        let state = frame.vehicle.as_mut().and_then(|v| v.state.as_mut()).unwrap();
        state.flight.as_mut().unwrap().state.as_mut().unwrap().vtol = None;
    }
    let mock = game(frames).start().await;
    let link = connect_ready(&mock).await;

    assert!(link.state().actions.tappable.contains(&ControlId::Vtol));
    let result = link.tap(ControlId::Vtol, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Sent);
    assert_eq!(requests(&mock).await, ["v_vtol_toggle"]);
    link.stop().await;
}

#[tokio::test]
async fn proximity_assist_sends_on_and_off_never_the_toggle() {
    let mock = game(steady_flight()).start().await;
    let link = connect_ready(&mock).await;

    for control in [ControlId::ProxOn, ControlId::ProxOff] {
        assert_eq!(link.tap(control, PlayerInput::Tap).await.outcome, Outcome::Sent, "{control:?}");
    }
    assert_eq!(requests(&mock).await, ["v_ifcs_proximity_assist_on", "v_ifcs_proximity_assist_off"]);
    assert!(!all_actions().iter().any(|(name, _)| *name == "v_ifcs_proximity_assist_toggle"));
    link.stop().await;
}

#[tokio::test]
async fn a_game_that_offers_no_actions_is_shown_as_unlisted() {
    let mock = game(steady_flight()).actions([]).start().await;
    let link = connect(&mock).await;
    let state = wait_for(&link, "the empty action list", |s| s.actions.status == "unlisted").await;
    assert!(state.actions.tappable.is_empty());
    assert_eq!(link.tap(ControlId::Gear, PlayerInput::Tap).await.outcome, Outcome::Unavailable);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

#[tokio::test]
async fn outside_the_pilot_seat_a_tap_sends_nothing() {
    // Technical test 2: the game answers MAP_INACTIVE to flight actions outside the pilot seat.
    let mut frames = steady_flight();
    for frame in &mut frames {
        let actor = frame.actor.as_mut().and_then(|a| a.state.as_mut()).expect("the demo flight has an actor");
        actor.crew_role = ActorCrewRole::Gunner.into();
    }
    let mock = game(frames).start().await;
    let link = connect(&mock).await;
    let state = wait_for(&link, "the action list", |s| s.actions.status == "on").await;
    for control in PILOT_CONTROLS {
        assert!(!state.actions.tappable.contains(&control), "{control:?}");
    }
    assert!(state.panel.controls.gear.is_some(), "the state is still shown");

    let result = link.tap(ControlId::Gear, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::NotNow);
    assert!(!result.requested);
    assert!(requests(&mock).await.is_empty());

    // The seat's own controls (scanning, mining, salvage) and the player's work in any seat.
    for control in [ControlId::ScanMode, ControlId::RadarPing, ControlId::SalvageFocusAll, ControlId::Mobiglas] {
        assert!(state.actions.tappable.contains(&control), "{control:?}");
    }
    assert_eq!(link.tap(ControlId::ScanMode, PlayerInput::Tap).await.outcome, Outcome::Sent);
    assert_eq!(requests(&mock).await, ["v_set_scan_mode"]);
    link.stop().await;
}

/// Controls of the Flight, Quantum and Landing pages: only from the pilot seat.
const PILOT_CONTROLS: [ControlId; 8] = [
    ControlId::Gear,
    ControlId::Lights,
    ControlId::Power,
    ControlId::Gimbals,
    ControlId::QuantumEngage,
    ControlId::NavMode,
    ControlId::AtcRequest,
    ControlId::Doors,
];

#[tokio::test]
async fn without_a_ship_a_tap_sends_nothing() {
    let mut frames = steady_flight();
    for frame in &mut frames {
        frame.vehicle = None;
        frame.weapons = None;
    }
    let mock = game(frames).start().await;
    let link = Link::new();
    link.set_sending(true);
    link.start(Source::Game { port: mock.addr().port(), passphrase: PASSPHRASE.to_owned() })
        .await
        .expect("connect starts");
    let state = wait_for(&link, "live data and the action list", |s| {
        s.conn.state == "live" && s.actions.status == "on"
    })
    .await;
    for control in PILOT_CONTROLS.into_iter().chain([ControlId::MiningMode, ControlId::Jettison, ControlId::FocusUp]) {
        assert!(!state.actions.tappable.contains(&control), "{control:?}");
    }
    let result = link.tap(ControlId::Lights, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Unavailable);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

#[tokio::test]
async fn on_foot_the_personal_controls_and_emotes_send() {
    let mut frames = steady_flight();
    for frame in &mut frames {
        frame.vehicle = None;
        frame.weapons = None;
        let actor = frame.actor.as_mut().and_then(|a| a.state.as_mut()).expect("the demo flight has an actor");
        actor.locomotion = ActorLocomotionState::OnFoot.into();
        actor.crew_role = ActorCrewRole::Unspecified.into();
        actor.operator_mode = None;
    }
    let mock = game(frames).start().await;
    let link = Link::new();
    link.set_sending(true);
    link.start(Source::Game { port: mock.addr().port(), passphrase: PASSPHRASE.to_owned() })
        .await
        .expect("connect starts");
    let state = wait_for(&link, "tappable personal controls", |s| s.actions.tappable.contains(&ControlId::Mobiglas)).await;
    for control in [ControlId::Helmet, ControlId::Starmap, ControlId::VisorWipe, ControlId::EmoteWave, ControlId::EmoteAtEase] {
        assert!(state.actions.tappable.contains(&control), "{control:?}");
    }
    assert!(!state.actions.tappable.contains(&ControlId::ScanMode));
    assert_eq!(link.tap(ControlId::EmoteWave, PlayerInput::Tap).await.outcome, Outcome::Sent);
    assert_eq!(link.tap(ControlId::Mobiglas, PlayerInput::Tap).await.outcome, Outcome::Sent);
    assert_eq!(requests(&mock).await, ["emote_wave", "mobiglas"]);
    link.stop().await;
}

// ---------------------------------------------------------------- operator modes

/// The demo flight with the seat in `seat` mode and the ship in `master` mode.
fn seat_in(seat: ActorOperatorMode, master: VehicleMasterMode) -> Vec<TelemetryStreamResponse> {
    let mut frames = steady_flight();
    for frame in &mut frames {
        let actor = frame.actor.as_mut().and_then(|a| a.state.as_mut()).expect("the demo flight has an actor");
        actor.operator_mode = Some(seat.into());
        let vehicle = frame.vehicle.as_mut().and_then(|v| v.state.as_mut()).expect("the demo flight has a ship");
        vehicle.master_mode.as_mut().expect("the demo flight has a master mode").mode = master.into();
    }
    frames
}

#[tokio::test]
async fn a_tap_on_an_inactive_mode_sets_it() {
    let mock = game(seat_in(ActorOperatorMode::Combat, VehicleMasterMode::Scm)).start().await;
    let link = connect_ready(&mock).await;
    for control in [ControlId::MiningMode, ControlId::ScanMode, ControlId::SalvageMode] {
        assert_eq!(link.tap(control, PlayerInput::Tap).await.outcome, Outcome::Sent, "{control:?}");
    }
    assert_eq!(requests(&mock).await, ["v_set_mining_mode", "v_set_scan_mode", "v_set_salvage_mode"]);
    link.stop().await;
}

#[tokio::test]
async fn a_tap_on_the_active_mode_leaves_it_for_the_base_mode() {
    // Martin's test: a second tap left the seat in the mode. The game's own base mode in the
    // recording is gunnery in SCM and quantum navigation in NAV.
    for (seat, control) in [
        (ActorOperatorMode::Mining, ControlId::MiningMode),
        (ActorOperatorMode::Scanning, ControlId::ScanMode),
        (ActorOperatorMode::Salvage, ControlId::SalvageMode),
    ] {
        for (master, leave) in [(VehicleMasterMode::Scm, "v_set_guns_mode"), (VehicleMasterMode::Navigation, "v_set_quantum_mode")] {
            let mock = game(seat_in(seat, master)).start().await;
            let link = connect_ready(&mock).await;
            assert_eq!(link.tap(control, PlayerInput::Tap).await.outcome, Outcome::Sent, "{control:?} in {master:?}");
            assert_eq!(requests(&mock).await, [leave], "{control:?} in {master:?}");
            link.stop().await;
        }
    }
}

#[tokio::test]
async fn leaving_a_mode_needs_the_game_to_offer_the_base_mode() {
    let offered: Vec<_> = actions::sendable_actions().into_iter().filter(|(name, _)| *name != "v_set_guns_mode").collect();
    let mock = game(seat_in(ActorOperatorMode::Mining, VehicleMasterMode::Scm)).actions(offered).start().await;
    let link = connect_ready(&mock).await;
    assert!(!link.state().actions.tappable.contains(&ControlId::MiningMode));
    assert_eq!(link.tap(ControlId::MiningMode, PlayerInput::Tap).await.outcome, Outcome::Unavailable);
    assert!(requests(&mock).await.is_empty());
    link.stop().await;
}

// ---------------------------------------------------------------- confirmed and plain actions

#[tokio::test]
async fn jettisoning_the_cargo_needs_the_held_tile() {
    let mock = game(steady_flight()).start().await;
    let link = connect_ready(&mock).await;
    assert!(link.state().actions.tappable.contains(&ControlId::Jettison));

    let result = link.tap(ControlId::Jettison, PlayerInput::Tap).await;
    assert_eq!(result.outcome, Outcome::Off);
    assert!(!result.requested);
    assert!(requests(&mock).await.is_empty(), "a plain tap sends nothing");

    let result = link.tap(ControlId::Jettison, PlayerInput::ConfirmedHold).await;
    assert_eq!(result.outcome, Outcome::Sent);
    assert_eq!(requests(&mock).await, ["v_jettison_volatile_cargo"]);
    assert_eq!(mock.counters().trigger_holds, [None]);
    link.stop().await;
}

#[tokio::test]
async fn a_tap_is_never_held_even_when_the_game_lists_the_action_holdable() {
    // The game lists radar ping as holdable; Martin wants it sent as a plain tap (PR 12 review).
    let offered = actions::simulator_actions()
        .into_iter()
        .map(|mut action| {
            action.holdable = action.action_name == "v_invoke_ping";
            action
        })
        .collect();
    let mock = game(steady_flight()).list_actions(ListActions::Ok(offered)).start().await;
    let link = connect_ready(&mock).await;
    assert_eq!(link.tap(ControlId::RadarPing, PlayerInput::Tap).await.outcome, Outcome::Sent);
    assert_eq!(requests(&mock).await, ["v_invoke_ping"]);
    assert_eq!(mock.counters().trigger_holds, [None]);
    link.stop().await;
}

// ---------------------------------------------------------------- controls

#[tokio::test]
async fn every_tappable_control_sends_its_own_action() {
    let mock = game(steady_flight()).start().await;
    let link = connect_ready(&mock).await;
    let tappable = link.state().actions.tappable;
    // At 12 s into the demo flight: the nine flight controls, the four power controls, quantum
    // engage and the nine controls of the Quantum and Landing pages.
    assert!(tappable.len() >= 23, "tappable: {tappable:?}");
    for control in [ControlId::NavMode, ControlId::QuantumNav, ControlId::Starmap, ControlId::AtcRequest, ControlId::Doors, ControlId::DoorLock] {
        assert!(tappable.contains(&control), "{control:?}");
    }

    let mut expected = Vec::new();
    for control in tappable {
        let input = if control.needs_confirm() { PlayerInput::ConfirmedHold } else { PlayerInput::Tap };
        let result = link.tap(control, input).await;
        assert_eq!(result.outcome, Outcome::Sent, "{control:?}");
        expected.push(control.action().0.to_owned());
    }
    assert_eq!(requests(&mock).await, expected);
    link.stop().await;
}

#[test]
fn every_control_has_its_own_action() {
    let names: HashSet<_> = ControlId::ALL.into_iter().map(|control| control.action().0).collect();
    assert_eq!(names.len(), ControlId::ALL.len());
}

#[test]
fn control_names_serialise_as_the_ui_writes_them() {
    let names: Vec<String> = ControlId::ALL
        .into_iter()
        .map(|control| serde_json::to_value(control).unwrap().as_str().unwrap().to_owned())
        .collect();
    assert_eq!(names[0], "gear");
    assert!(names.contains(&"gSafe".to_owned()));
    assert!(names.contains(&"speedLimiter".to_owned()));
    assert!(names.contains(&"quantumEngage".to_owned()));
    for name in [
        "navMode", "scmMode", "quantumNav", "starmap", "atcRequest", "loadingArea", "dockingRequest", "doors", "doorLock",
        "miningMode", "module1", "radarPing", "salvageFocusAll", "spacingAxis", "visorWipe", "emoteWave", "emoteAtEase",
    ] {
        assert!(names.contains(&name.to_owned()), "{name}");
    }
    let back: ControlId = serde_json::from_str("\"proxOn\"").unwrap();
    assert_eq!(back, ControlId::ProxOn);
    assert!(names.contains(&"proxOff".to_owned()));
    assert!(!names.contains(&"proxAssist".to_owned()), "proximity assist has no toggle (B-004)");
}

#[tokio::test]
async fn the_simulator_takes_taps() {
    let link = Link::new();
    link.set_sending(true);
    link.start(Source::Demo).await.expect("the simulator starts");
    wait_for(&link, "tappable controls", |s| s.actions.status == "on" && !s.actions.tappable.is_empty()).await;
    // The simulator restarts its flight now and then; a tap in that moment is refused, not lost.
    let deadline = Instant::now() + WAIT;
    loop {
        let result = link.tap(ControlId::Lights, PlayerInput::Tap).await;
        if result.outcome == Outcome::Sent {
            assert!(result.requested);
            break;
        }
        assert!(Instant::now() < deadline, "never sent: {result:?}");
        tokio::time::sleep(Duration::from_millis(20)).await;
    }
    link.stop().await;
}

// ---------------------------------------------------------------- one way out

fn rust_sources(dir: &Path, out: &mut Vec<(String, String)>) {
    for entry in std::fs::read_dir(dir).expect("a source folder") {
        let path = entry.expect("a folder entry").path();
        if path.is_dir() {
            rust_sources(&path, out);
        } else if path.extension().is_some_and(|ext| ext == "rs") {
            out.push((path.display().to_string(), std::fs::read_to_string(&path).expect("a source file")));
        }
    }
}

/// The source files that call `needle`, with the number of calls.
fn callers(dir: &Path, needle: &str) -> Vec<(String, usize)> {
    let mut sources = Vec::new();
    rust_sources(dir, &mut sources);
    sources
        .into_iter()
        .map(|(path, text)| (path, text.matches(needle).count()))
        .filter(|(_, count)| *count > 0)
        .collect()
}

#[test]
fn the_gateway_is_the_only_way_out() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));

    // The SDK's send function is called once, in the gateway.
    let sends = callers(&root.join("src"), "trigger_game_action(");
    assert_eq!(sends.len(), 1, "{sends:?}");
    assert!(sends[0].0.ends_with("actions.rs") && sends[0].1 == 1, "{sends:?}");

    // The app sends nothing by itself and calls the gateway once: in the command a tap invokes.
    let app = root.join("../../apps/desktop/src");
    assert!(callers(&app, "trigger_game_action").is_empty());
    assert!(callers(&app, "sc_telemetry_client").is_empty());
    let taps = callers(&app, ".tap(");
    assert_eq!(taps.len(), 1, "{taps:?}");
    assert_eq!(taps[0].1, 1, "{taps:?}");
}
