//! Automated tests of the situations behind the automatic page change (docs/concept/auto-page.md).

use std::time::{Duration, Instant};

use glassorb_hub_core::link::read_recording;
use glassorb_hub_core::situation::{QUANTUM_LINGER, SETTLE};
use glassorb_hub_core::Situation::{self, Flight, Landing, Mining, OnFoot, Quantum, Salvage};
use glassorb_hub_core::{demo, SituationWatch};
use sc_telemetry_proto::v1::{
    ActorCrewRole, ActorLocomotionState, ActorOperatorMode, ActorState, GameFrame, GameState, QuantumTravelState,
    TelemetryStreamResponse, VehicleComponentDeploymentState as Gear, VehicleFlightState, VehicleMasterMode,
    VehicleState, VehicleType,
};

/// The demo frame at `seconds` into the flight: 12 in SCM, 24.5 in NAV without calibration, 28
/// calibrating, 40 jumping, 89 landed.
fn demo_frame(seconds: f32) -> TelemetryStreamResponse {
    let index = (seconds / demo::INTERVAL.as_secs_f32()) as usize;
    demo::flight().swap_remove(index)
}

fn vehicle(frame: &mut TelemetryStreamResponse) -> &mut VehicleState {
    frame.vehicle.as_mut().and_then(|v| v.state.as_mut()).expect("the demo flight has a ship")
}

fn flight_state(frame: &mut TelemetryStreamResponse) -> &mut VehicleFlightState {
    vehicle(frame).flight.as_mut().and_then(|f| f.state.as_mut()).expect("the demo flight has a flight state")
}

fn actor(frame: &mut TelemetryStreamResponse) -> &mut ActorState {
    frame.actor.as_mut().and_then(|a| a.state.as_mut()).expect("the demo flight has an actor")
}

fn with_mode(mut frame: TelemetryStreamResponse, mode: ActorOperatorMode) -> TelemetryStreamResponse {
    actor(&mut frame).operator_mode = Some(mode.into());
    frame
}

fn on_foot() -> TelemetryStreamResponse {
    let mut frame = demo_frame(12.0);
    frame.vehicle = None;
    frame.weapons = None;
    let state = actor(&mut frame);
    state.locomotion = ActorLocomotionState::OnFoot.into();
    state.crew_role = ActorCrewRole::Unspecified.into();
    state.operator_mode = None;
    frame
}

/// The situations of a single frame.
fn of(frame: &TelemetryStreamResponse) -> Vec<Situation> {
    let mut watch = SituationWatch::default();
    watch.observe(frame, Instant::now());
    watch.current()
}

/// Plays frames against a clock of its own.
struct Player {
    watch: SituationWatch,
    now: Instant,
}

impl Player {
    fn new(first: &TelemetryStreamResponse) -> Self {
        let mut player = Self { watch: SituationWatch::default(), now: Instant::now() };
        player.watch.observe(first, player.now);
        player
    }

    /// Shows the same frame for `time` and returns the first situation after it.
    fn hold(&mut self, frame: &TelemetryStreamResponse, time: Duration) -> Situation {
        let end = self.now + time;
        while self.now < end {
            self.now += demo::INTERVAL;
            self.watch.observe(frame, self.now);
        }
        self.watch.current()[0]
    }
}

/// The first situation over a whole flight, with the second at which each one came.
fn course(frames: &[TelemetryStreamResponse]) -> Vec<(f64, Situation)> {
    let time = |f: &TelemetryStreamResponse| f.header.as_ref().map_or(0, |h| h.game_time_unix_ms);
    let (base, first) = (Instant::now(), time(&frames[0]));
    let mut watch = SituationWatch::default();
    let mut out: Vec<(f64, Situation)> = Vec::new();
    for frame in frames {
        let ms = (time(frame) - first).max(0) as u64;
        watch.observe(frame, base + Duration::from_millis(ms));
        if let Some(&now) = watch.current().first() {
            if out.last().map(|(_, last)| *last) != Some(now) {
                out.push((ms as f64 / 1000.0, now));
            }
        }
    }
    out
}

#[test]
fn nothing_is_known_without_data() {
    assert!(SituationWatch::default().current().is_empty());
    assert!(of(&TelemetryStreamResponse::default()).is_empty());
}

#[test]
fn each_situation_is_seen() {
    assert_eq!(of(&on_foot()), [OnFoot]);
    assert_eq!(of(&demo_frame(12.0)), [Flight]);
    assert_eq!(of(&demo_frame(24.5)), [Flight], "NAV alone is flying");
    assert_eq!(of(&demo_frame(28.0)), [Quantum, Flight], "calibrating");
    assert_eq!(of(&demo_frame(40.0)), [Quantum, Flight], "jumping");
    assert_eq!(of(&demo_frame(82.0)), [Landing, Flight], "the gear is on its way down");
    assert_eq!(of(&demo_frame(89.0)), [Landing, Flight], "on the ground");
    assert_eq!(of(&with_mode(demo_frame(12.0), ActorOperatorMode::Mining)), [Mining, Flight]);
    assert_eq!(of(&with_mode(demo_frame(12.0), ActorOperatorMode::Salvage)), [Salvage, Flight]);
    for mode in [ActorOperatorMode::Combat, ActorOperatorMode::Missile, ActorOperatorMode::Scanning, ActorOperatorMode::Refuel] {
        assert_eq!(of(&with_mode(demo_frame(12.0), mode)), [Flight], "{mode:?} has no page of its own");
    }
}

#[test]
fn getting_up_is_not_mining() {
    // As recorded: no vehicle and no crew role, still SEATED, and the operator mode reads MINING.
    let mut frame = on_foot();
    let state = actor(&mut frame);
    state.locomotion = ActorLocomotionState::Seated.into();
    state.operator_mode = Some(ActorOperatorMode::Mining.into());
    assert_eq!(of(&frame), [OnFoot]);
}

#[test]
fn a_crew_seat_without_vehicle_data_is_still_in_the_ship() {
    let mut frame = with_mode(on_foot(), ActorOperatorMode::Mining);
    actor(&mut frame).crew_role = ActorCrewRole::Crew.into();
    assert_eq!(of(&frame), [Mining, Flight]);
    actor(&mut frame).operator_mode = Some(ActorOperatorMode::Turret.into());
    assert_eq!(of(&frame), [Flight]);
}

#[test]
fn the_gear_comes_before_the_calibration_and_the_jump_before_the_gear() {
    let mut calibrating = demo_frame(28.0);
    flight_state(&mut calibrating).gear = Some(Gear::Deployed.into());
    assert_eq!(of(&calibrating), [Landing, Quantum, Flight]);
    let mut jumping = demo_frame(40.0);
    flight_state(&mut jumping).gear = Some(Gear::Deployed.into());
    assert_eq!(of(&jumping), [Quantum, Landing, Flight]);
}

#[test]
fn landing_without_gear_data_goes_by_the_ground_and_only_for_ships_that_fly() {
    let mut frame = demo_frame(12.0);
    flight_state(&mut frame).gear = None;
    assert_eq!(of(&frame), [Flight]);
    flight_state(&mut frame).is_landed = true;
    assert_eq!(of(&frame), [Landing, Flight]);
    vehicle(&mut frame).r#type = VehicleType::Ground.into();
    assert_eq!(of(&frame), [Flight], "a rover is always on the ground");
}

#[test]
fn calibration_counts_in_nav_only() {
    let mut frame = demo_frame(28.0);
    vehicle(&mut frame).master_mode.as_mut().unwrap().mode = VehicleMasterMode::Scm.into();
    vehicle(&mut frame).quantum_travel.as_mut().unwrap().state = QuantumTravelState::Idle.into();
    assert_eq!(of(&frame), [Flight]);
}

#[test]
fn a_mode_passed_on_the_way_changes_nothing() {
    let flying = demo_frame(12.0);
    let mining = with_mode(demo_frame(12.0), ActorOperatorMode::Mining);
    let mut player = Player::new(&flying);
    assert_eq!(player.hold(&mining, SETTLE - Duration::from_millis(100)), Flight);
    assert_eq!(player.hold(&flying, Duration::from_millis(100)), Flight);
    assert_eq!(player.hold(&mining, SETTLE - Duration::from_millis(100)), Flight, "the time counts anew");
    assert_eq!(player.hold(&mining, Duration::from_millis(200)), Mining);
}

#[test]
fn between_two_legs_the_quantum_page_stays_but_not_in_scm() {
    let calibrating = demo_frame(28.0);
    let nav = demo_frame(24.5);
    let scm = demo_frame(12.0);

    let mut player = Player::new(&calibrating);
    assert_eq!(player.hold(&nav, QUANTUM_LINGER - Duration::from_millis(100)), Quantum);
    assert_eq!(player.hold(&calibrating, Duration::from_millis(100)), Quantum);
    assert_eq!(player.hold(&nav, QUANTUM_LINGER + Duration::from_millis(100)), Flight);

    let mut player = Player::new(&calibrating);
    assert_eq!(player.hold(&scm, SETTLE + Duration::from_millis(100)), Flight);
}

#[test]
fn a_menu_or_loading_screen_keeps_what_was_shown() {
    let mut player = Player::new(&demo_frame(89.0));
    let mut menu = on_foot();
    menu.game = Some(GameFrame { state: GameState::FrontEnd.into(), ..GameFrame::default() });
    assert_eq!(player.hold(&menu, Duration::from_secs(20)), Landing);
    assert_eq!(player.hold(&on_foot(), SETTLE + Duration::from_millis(100)), OnFoot);
}

#[test]
fn the_demo_flight_shows_every_change_it_can() {
    let course: Vec<_> = course(&demo::tour()).into_iter().map(|(_, s)| s).collect();
    let flight = [OnFoot, Landing, Flight, Quantum, Flight, Landing];
    let mut expected = vec![Flight, Landing];
    // A whole flight each in the Anvil, the Drake, the Origin, the Grey's Market and the neutral ship.
    for _ in 0..5 {
        expected.extend(flight);
    }
    // The first ship's flight comes last and ends where the tour started, before its landing.
    expected.extend(&flight[..5]);
    assert_eq!(course, expected);
}

/// The names the UI reads (`Situation` in `ui/src/lib/types.ts`).
#[test]
fn situations_are_named_like_the_pages() {
    let json = serde_json::to_string(&[OnFoot, Quantum, Mining, Salvage, Landing, Flight]).unwrap();
    assert_eq!(json, r#"["onfoot","quantum","mining","salvage","landing","flight"]"#);
}

/// Prints the course of a real recording when `GLASSORB_CAPTURE` names one, and checks that no
/// page flashes by. Recordings are private, so this does nothing in the automated build.
#[test]
fn a_real_recording_changes_calmly() {
    let Some(path) = std::env::var_os("GLASSORB_CAPTURE") else {
        return;
    };
    let course = course(&read_recording(std::path::Path::new(&path)).expect("the recording reads"));
    println!("{course:?}");
    assert!(course.windows(2).all(|pair| pair[1].0 - pair[0].0 >= 5.0), "a page shown for less than 5 s");
}
