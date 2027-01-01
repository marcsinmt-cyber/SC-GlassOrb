//! The rules of the alerts (`docs/concept/alerts.md`), driven frame by frame like the link does it.

use std::time::{Duration, Instant};

use glassorb_hub_core::alerts::{Alert, AlertConfig, AlertWatch, HitKind, Level};
use glassorb_hub_core::panel::{Control, Ship, Vitals};
use glassorb_hub_core::settings::Settings;
use glassorb_hub_core::{demo, ControlId, PanelState, Sound};
use sc_telemetry_proto::v1::TelemetryStreamResponse;

fn control(text: &'static str, on: bool) -> Option<Control> {
    Some(Control { text, on, switchable: true })
}

/// Level flight in SCM, high above a planet, everything in order.
fn cruising() -> PanelState {
    let mut p = PanelState::empty();
    p.ship = Some(Ship { name: "Test".into(), manufacturer: "Test".into(), class_name: "TEST".into() });
    p.hull = Some(1.0);
    p.flight.speed = Some(150.0);
    p.flight.vertical_speed = Some(0.0);
    p.flight.master_mode = Some("SCM");
    p.flight.altitude = Some(5000.0);
    p.flight.radar_altitude = Some(3000.0);
    p.flight.landed = Some(false);
    p.flight.hydrogen = Some(0.9);
    p.flight.quantum_fuel = Some(0.9);
    p.shields.powered = true;
    p.shields.level = Some(1.0);
    p.shields.faces = vec![1.0; 4];
    p.quantum.state = Some("IDLE");
    p.controls.gear = control("UP", false);
    p.controls.power = control("ON", true);
    p.controls.engines = control("ON", true);
    p.controls.shields = control("ON", true);
    p.controls.prox_assist = control("TAP", false);
    p.place.armistice = Some(false);
    p.player.crime_stat = Some(0);
    p.player.vitals = Some(Vitals {
        health: Some(1.0), oxygen: Some(1.0), hunger: None, thirst: None, body_temp: None,
        heart_rate: 70.0, gravity: 1.0, pressure: 1.0, intoxication: 0,
    });
    for lamp in &mut p.lamps {
        lamp.level = "nominal";
    }
    p
}

fn lamp(panel: &mut PanelState, code: &str, level: &'static str) {
    panel.lamps.iter_mut().find(|lamp| lamp.code == code).unwrap().level = level;
}

fn space(panel: &mut PanelState) {
    panel.flight.altitude = None;
    panel.flight.radar_altitude = None;
}

struct Run {
    watch: AlertWatch,
    now: Instant,
    panel: PanelState,
    /// Every sound: tone, clips, and the seconds since the start.
    heard: Vec<(String, Vec<String>, f32)>,
    hits: Vec<(HitKind, Option<usize>)>,
    start: Instant,
    seq: (u64, u64),
}

impl Run {
    fn new(settings: &Settings) -> Self {
        let start = Instant::now();
        let mut watch = AlertWatch::default();
        watch.configure(AlertConfig::new(settings));
        let mut run = Self { watch, now: start, panel: cruising(), heard: Vec::new(), hits: Vec::new(), start, seq: (0, 0) };
        // Nothing speaks up meanwhile.
        run.fly(40.0);
        assert!(run.open().is_empty() && run.heard.is_empty() && run.hits.is_empty(), "{:?} {:?}", run.open(), run.heard);
        run
    }

    fn normal() -> Self {
        Self::new(&Settings::default())
    }

    /// The state as it is now, for this long, at 20 frames a second.
    fn fly(&mut self, secs: f32) -> &mut Self {
        #[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
        for _ in 0..(secs * 20.0).round() as usize {
            self.now += Duration::from_millis(50);
            self.watch.observe(&self.panel, true, self.now);
            if let Some(sound) = self.watch.sound(self.now).filter(|sound| sound.seq > self.seq.0) {
                self.seq.0 = sound.seq;
                self.heard.push((sound.tone.clone(), sound.clips.clone(), (self.now - self.start).as_secs_f32()));
            }
            if let Some(hit) = self.watch.hit(self.now).filter(|hit| hit.seq > self.seq.1) {
                self.seq.1 = hit.seq;
                self.hits.push((hit.kind, hit.face));
            }
        }
        self
    }

    fn open(&self) -> Vec<&str> {
        self.watch.open().iter().map(|alert| alert.id.as_str()).collect()
    }

    fn alert(&self, id: &str) -> &Alert {
        self.watch.open().iter().find(|alert| alert.id == id).unwrap_or_else(|| panic!("{id} is not open: {:?}", self.open()))
    }

    fn tones(&self) -> Vec<&str> {
        self.heard.iter().map(|(tone, ..)| tone.as_str()).collect()
    }
}

#[test]
fn a_dive_warns_early_then_urgently_and_again_while_it_lasts() {
    let mut run = Run::normal();
    run.panel.flight.vertical_speed = Some(-60.0);
    run.panel.flight.radar_altitude = Some(330.0);
    run.fly(0.5);
    assert_eq!(run.open(), ["collisionWarning.ground"]);
    run.panel.flight.radar_altitude = Some(140.0);
    run.fly(0.5);
    assert_eq!(run.alert("collision.ground").title, "COLLISION ALERT");
    assert_eq!(run.alert("collision.ground").detail, "2.3 s to the ground · 140 m");
    assert_eq!(run.alert("collision.ground").level, Level::Critical);
    assert_eq!(run.heard.last().unwrap().1, ["collision", "collision"]);
    let before = run.heard.len();
    run.fly(8.0);
    assert_eq!(run.heard.len() - before, 2, "again every 3.5 s: {:?}", run.heard);
    run.panel.flight.vertical_speed = Some(20.0);
    run.fly(2.5);
    assert!(run.open().is_empty());
}

#[test]
fn hopping_in_a_hangar_is_no_collision() {
    // As recorded on 2026-12-28 in Levski: from 23 m down at up to 20 m/s, braked hard at the end.
    for gear in [control("DOWN", true), control("UP", false)] {
        let mut run = Run::normal();
        run.panel.controls.gear = gear;
        run.panel.flight.altitude = None;
        run.panel.flight.speed = Some(0.0);
        run.panel.flight.vertical_speed = Some(0.0);
        run.fly(5.0);
        run.heard.clear();
        let (mut height, mut sink) = (23.0_f32, 0.0_f32);
        while height > 0.5 {
            sink = (sink + if height > 12.0 { 1.0 } else { -0.8 }).max(5.0);
            height -= sink * 0.05;
            run.panel.flight.radar_altitude = Some(height);
            run.panel.flight.vertical_speed = Some(-sink);
            run.panel.flight.speed = Some(sink);
            run.fly(0.05);
            assert!(run.open().is_empty(), "{:?} at {height:.0} m, {sink:.0} m/s", run.open());
        }
    }
}

#[test]
fn with_the_gear_down_only_a_real_dive_is_a_collision() {
    let mut run = Run::normal();
    run.panel.controls.gear = control("DOWN", true);
    run.fly(5.0);
    run.panel.flight.speed = Some(45.0);
    run.panel.flight.vertical_speed = Some(-30.0);
    run.panel.flight.radar_altitude = Some(60.0);
    run.fly(1.0);
    assert!(run.open().is_empty(), "a brisk approach: {:?}", run.open());
    run.panel.flight.vertical_speed = Some(-60.0);
    run.panel.flight.radar_altitude = Some(100.0);
    run.fly(0.5);
    assert_eq!(run.open(), ["collision.ground"]);
}

#[test]
fn a_gentle_landing_is_no_collision() {
    let mut run = Run::normal();
    run.panel.controls.gear = control("DOWN", true);
    run.panel.flight.speed = Some(8.0);
    for height in (0..60).rev() {
        run.panel.flight.radar_altitude = Some(height as f32);
        run.panel.flight.vertical_speed = Some(-2.0);
        run.fly(0.25);
    }
    assert!(run.open().is_empty(), "{:?}", run.open());
}

#[test]
fn in_space_the_prox_lamp_warns_only_when_it_turns_red_at_speed() {
    let mut run = Run::normal();
    space(&mut run.panel);
    run.fly(1.0);
    lamp(&mut run.panel, "PROX", "major");
    run.fly(0.5);
    assert_eq!(run.open(), ["collision.space"]);
    assert_eq!(run.alert("collision.space").action, None);
    run.fly(12.0);
    assert!(run.open().is_empty(), "a lamp that stays red is no news");

    let mut slow = Run::normal();
    space(&mut slow.panel);
    slow.panel.flight.speed = Some(20.0);
    slow.fly(1.0);
    lamp(&mut slow.panel, "PROX", "major");
    slow.fly(3.0);
    assert!(slow.open().is_empty());

    // The recorded fight: both lamps turn red together and stay red for minutes.
    let mut blind = Run::normal();
    space(&mut blind.panel);
    blind.fly(1.0);
    lamp(&mut blind.panel, "RADR", "major");
    lamp(&mut blind.panel, "PROX", "major");
    blind.fly(3.0);
    assert!(blind.open().is_empty());
}

/// As recorded on a fast pass at a large object: yellow, two seconds later red, then turned away.
#[test]
fn a_pass_in_space_is_announced_before_the_lamp_turns_red() {
    let mut run = Run::normal();
    space(&mut run.panel);
    run.fly(1.0);
    lamp(&mut run.panel, "PROX", "minor");
    run.fly(0.5);
    assert_eq!(run.open(), ["collisionWarning.space"]);
    run.fly(1.5);
    lamp(&mut run.panel, "PROX", "major");
    run.fly(1.0);
    assert_eq!(run.open(), ["collision.space"]);
    lamp(&mut run.panel, "PROX", "minor");
    run.fly(0.3);
    lamp(&mut run.panel, "PROX", "nominal");
    run.fly(3.0);
    assert!(run.open().is_empty());
    assert_eq!(run.tones(), ["caution", "collision"], "each heard once");
}

#[test]
fn hits_have_three_colours() {
    let mut run = Run::normal();
    // The shields take it: the second face loses charge.
    lamp(&mut run.panel, "HIT", "major");
    run.panel.shields.faces[1] = 0.98;
    run.fly(1.0);
    assert_eq!(run.hits, [(HitKind::Shield, Some(1))]);
    assert_eq!(run.alert("fire.hit").hit, Some(HitKind::Shield));
    lamp(&mut run.panel, "HIT", "nominal");
    run.fly(1.0);
    // The shields are off.
    run.panel.shields.powered = false;
    run.panel.shields.level = Some(0.0);
    run.panel.shields.faces = vec![0.0; 4];
    run.fly(1.0);
    assert_eq!(run.hits.len(), 1, "switched off is no hit");
    lamp(&mut run.panel, "HIT", "major");
    run.fly(1.0);
    assert_eq!(run.hits[1], (HitKind::Down, None));
    assert_eq!(run.alert("shields.off").hit, Some(HitKind::Down));
    // The hull, with or without the lamp.
    lamp(&mut run.panel, "HIT", "nominal");
    run.panel.hull = Some(0.99);
    run.fly(1.0);
    assert_eq!(run.hits[2], (HitKind::Hull, None));
    assert_eq!(run.alert("fire.hull").hit, Some(HitKind::Hull));
}

#[test]
fn steady_fire_flashes_less_than_three_times_a_second() {
    let mut run = Run::normal();
    lamp(&mut run.panel, "HIT", "major");
    for step in 1..60 {
        run.panel.shields.faces[0] = 1.0 - step as f32 * 0.01;
        run.fly(0.05);
    }
    assert!((6..=8).contains(&run.hits.len()), "{}", run.hits.len());
}

#[test]
fn one_fight_is_announced_once() {
    let mut run = Run::normal();
    for _ in 0..6 {
        lamp(&mut run.panel, "HIT", "major");
        run.fly(1.5);
        lamp(&mut run.panel, "HIT", "nominal");
        run.fly(8.0);
    }
    assert_eq!(run.tones(), ["caution"]);
    run.fly(61.0);
    lamp(&mut run.panel, "HIT", "major");
    run.fly(1.0);
    assert_eq!(run.tones(), ["caution", "caution"]);
}

#[test]
fn hits_without_shields_suggest_what_brings_them_back() {
    let mut run = Run::normal();
    run.panel.shields.powered = false;
    run.panel.shields.level = Some(0.0);
    run.panel.flight.master_mode = Some("NAV");
    lamp(&mut run.panel, "HIT", "major");
    run.fly(1.0);
    assert_eq!(run.alert("shields.off").action, Some(ControlId::ScmMode));
    run.panel.flight.master_mode = Some("SCM");
    run.fly(0.1);
    assert_eq!(run.alert("shields.off").action, Some(ControlId::ShieldsOn));
}

#[test]
fn shields_that_still_load_are_not_low() {
    let mut run = Run::normal();
    run.panel.shields.powered = false;
    run.panel.shields.level = Some(0.0);
    run.fly(1.0);
    run.panel.shields.powered = true;
    run.panel.shields.level = Some(0.1);
    run.fly(2.0);
    assert!(run.open().is_empty());
    run.panel.shields.level = Some(1.0);
    run.fly(1.0);
    run.panel.shields.level = Some(0.2);
    run.fly(1.0);
    assert_eq!(run.open(), ["shields.low"]);
    assert_eq!(run.alert("shields.low").detail, "Shields 20 %");
    // Feedback does not wait for a long call to end, so give it time.
    run.fly(2.0);
    run.panel.shields.level = Some(1.0);
    run.fly(4.0);
    assert_eq!(run.tones(), ["shields", "feedback"], "low, then back at full");
}

#[test]
fn the_missile_interrupts_a_lesser_sound_and_offers_no_action() {
    let mut run = Run::normal();
    run.panel.flight.hydrogen = Some(0.1);
    run.fly(2.1);
    assert_eq!(run.tones(), ["caution"]);
    lamp(&mut run.panel, "MISL", "major");
    run.fly(0.3);
    assert_eq!(run.tones(), ["caution", "missile"]);
    assert_eq!(run.open()[0], "missile", "the worst first");
    assert_eq!(run.alert("missile").action, None);
}

#[test]
fn eject_is_suggested_only_for_a_ship_about_to_be_lost() {
    let mut run = Run::normal();
    run.panel.hull = Some(0.25);
    run.fly(30.0);
    assert!(!run.open().contains(&"hull"));
    run.panel.hull = Some(0.15);
    run.fly(1.5);
    assert_eq!(run.alert("hull").action, Some(ControlId::Eject));
    // It says so again, but at longer and longer intervals.
    let before = run.tones().iter().filter(|tone| **tone == "hull").count();
    run.fly(60.0);
    let calls = run.tones().iter().filter(|tone| **tone == "hull").count() - before;
    assert_eq!(calls, 3, "after 8, 24 and 56 s");
}

#[test]
fn a_ship_about_to_be_lost_comes_before_everything_else() {
    // In a fight the shields are down and a missile is on its way: EJECT must still be in reach (B-016).
    let mut run = Run::normal();
    run.fly(1.0);
    run.panel.shields.level = Some(0.0);
    lamp(&mut run.panel, "HIT", "major");
    lamp(&mut run.panel, "MISL", "major");
    run.fly(1.0);
    assert_eq!(run.open()[0], "missile");
    run.panel.hull = Some(0.15);
    run.fly(1.5);
    assert!(run.open().contains(&"shields.down"), "{:?}", run.open());
    assert_eq!(run.open()[0], "hull");
    assert_eq!(run.heard.last().map(|(tone, ..)| tone.as_str()), Some("hull"));
}

#[test]
fn only_a_jump_the_player_did_not_end_is_an_interdiction() {
    let jump = |left_secs: f32, left_metres: f64, own: bool| {
        let mut run = Run::normal();
        space(&mut run.panel);
        run.panel.flight.master_mode = Some("NAV");
        run.panel.shields.powered = false;
        run.panel.quantum.state = Some("TRAVELING");
        run.panel.quantum.eta_seconds = Some(left_secs);
        run.panel.quantum.distance_m = Some(left_metres);
        run.fly(5.0);
        if own {
            // One frame before the end, as in the recording.
            run.panel.flight.master_mode = Some("SCM");
            run.fly(0.05);
        }
        run.panel.quantum.eta_seconds = None;
        run.panel.quantum.distance_m = None;
        run.panel.quantum.state = Some("IDLE");
        run.fly(0.2);
        run.panel.quantum.state = Some("COOLDOWN");
        run.fly(1.0);
        run
    };
    let pulled_out = jump(25.0, 4.0e9, false);
    assert_eq!(pulled_out.alert("jump").title, "INTERDICTION");
    assert_eq!(pulled_out.alert("jump").detail, "25 s before the arrival");
    assert_eq!(pulled_out.alert("jump").action, Some(ControlId::ScmMode));
    assert_eq!(pulled_out.tones(), ["jump"]);
    assert_eq!(pulled_out.heard[0].1, ["interdiction", "interdiction"]);
    let ended = jump(133.0, 3.4e10, true);
    assert!(ended.open().is_empty() && ended.heard.is_empty(), "neither a warning nor an arrival: {:?}", ended.heard);
    for own in [false, true] {
        let arrived = jump(0.2, 900.0, own);
        assert!(arrived.open().is_empty());
        assert_eq!(arrived.tones(), ["feedback"]);
    }
}

#[test]
fn just_seated_or_just_taken_off_nothing_nags() {
    let mut run = Run::normal();
    let ship = run.panel.ship.take();
    run.fly(1.0);
    run.panel.ship = ship;
    // One frame of zero after sitting down, as in the recording.
    run.panel.flight.hydrogen = Some(0.0);
    run.fly(0.05);
    run.panel.flight.hydrogen = Some(0.9);
    run.panel.flight.radar_altitude = Some(20.0);
    run.panel.flight.speed = Some(5.0);
    run.fly(20.0);
    assert!(run.open().is_empty(), "{:?}", run.open());
    assert!(run.heard.is_empty());
}

#[test]
fn dismissed_stays_closed_until_the_cause_was_gone() {
    let mut run = Run::normal();
    run.panel.hull = Some(0.15);
    run.fly(2.0);
    run.watch.dismiss("hull");
    assert!(!run.open().contains(&"hull"));
    let calls = |run: &Run| run.tones().iter().filter(|tone| **tone == "hull").count();
    run.fly(40.0);
    assert!(run.open().is_empty() && calls(&run) == 1, "silent too");
    run.panel.hull = Some(0.9);
    run.fly(4.0);
    run.panel.hull = Some(0.15);
    run.fly(8.0);
    assert!(run.open().contains(&"hull"));
}

#[test]
fn a_caution_folds_away_by_itself() {
    let mut run = Run::normal();
    run.panel.flight.hydrogen = Some(0.1);
    run.fly(25.0);
    assert_eq!(run.open(), ["fuel.hydrogen"]);
    run.fly(10.0);
    assert!(run.open().is_empty());
    assert_eq!(run.tones(), ["caution"]);
}

#[test]
fn lamps_that_are_red_by_design_say_nothing() {
    let mut run = Run::normal();
    run.panel.quantum.state = Some("TRAVELING");
    lamp(&mut run.panel, "THR", "major");
    run.fly(10.0);
    assert!(run.open().is_empty(), "the thruster lamp in a quantum jump");
    run.panel.quantum.state = Some("IDLE");
    lamp(&mut run.panel, "THR", "nominal");
    lamp(&mut run.panel, "WPN", "major");
    run.fly(1.0);
    lamp(&mut run.panel, "WPN", "nominal");
    run.fly(1.0);
    assert!(run.open().is_empty(), "the weapon lamp while they power up");
    lamp(&mut run.panel, "COOL", "major");
    run.fly(2.5);
    assert_eq!(run.alert("system.COOL").title, "COOLER FAULT");
}

#[test]
fn a_drive_that_was_ready_before_is_no_news() {
    let mut run = Run::normal();
    run.panel.flight.master_mode = Some("NAV");
    run.panel.quantum.state = Some("IDLE".into());
    run.panel.quantum.spool = Some(1.0);
    run.panel.quantum.calibration = Some(1.0);
    run.watch.reset();
    run.fly(3.0);
    assert!(run.heard.is_empty(), "{:?}: the app was started with a calibrated drive", run.heard);
}

#[test]
fn feedback_is_heard_once_and_shows_nothing() {
    let mut run = Run::normal();
    run.panel.flight.master_mode = Some("NAV");
    run.fly(1.0);
    run.panel.quantum.spool = Some(1.0);
    run.panel.quantum.calibration = Some(1.0);
    run.fly(5.0);
    run.panel.place.armistice = Some(true);
    run.fly(3.0);
    run.panel.player.crime_stat = Some(1);
    run.fly(3.0);
    assert!(run.open().is_empty());
    let clips: Vec<_> = run.heard.iter().map(|(_, clips, _)| clips.concat()).collect();
    assert_eq!(clips, ["quantumReady", "", ""], "spoken only where the rule says so");
}

#[test]
fn outputs_and_limits_of_the_player_count() {
    let mut settings = Settings::default();
    settings.alert_outputs.insert("fuel".into(), "show".into());
    settings.alert_outputs.insert("missile".into(), "off".into());
    settings.alert_outputs.insert("hull".into(), "tone".into());
    settings.alert_outputs.insert("ruleOfTheFuture".into(), "sing".into());
    settings.alert_limits.insert("fuel".into(), 50.0);
    // Out of range: the nearest that is allowed.
    settings.alert_limits.insert("hull".into(), 900.0);
    let mut run = Run::new(&settings);
    run.panel.flight.hydrogen = Some(0.4);
    lamp(&mut run.panel, "MISL", "major");
    run.fly(3.0);
    assert_eq!(run.open(), ["fuel.hydrogen"]);
    assert!(run.heard.is_empty());
    run.panel.hull = Some(0.9);
    run.fly(1.5);
    assert!(run.heard.iter().any(|(tone, clips, _)| tone == "hull" && clips.is_empty()));
}

#[test]
fn an_own_rule_waits_shows_speaks_and_rests() {
    let mut settings = Settings::default();
    settings.own_alerts = vec![
        serde_json::json!({
            "id": "own1", "name": "TOO FAST", "level": "critical", "output": "voice", "tone": "own2",
            "when": [{ "field": "speed", "op": "above", "value": 200 }, { "field": "masterMode", "op": "is", "value": "SCM" }],
            "holdSecs": 2, "againSecs": 20, "action": "gearDown",
        }),
        serde_json::json!({ "id": "own2", "aRule": "of a newer version" }),
    ];
    let mut run = Run::new(&settings);
    run.panel.flight.speed = Some(1250.0);
    run.fly(1.5);
    assert!(run.open().is_empty());
    run.fly(1.0);
    let alert = run.alert("own1");
    assert_eq!((alert.title.as_str(), alert.detail.as_str(), alert.action), ("TOO FAST", "SPEED 1,250 m/s", Some(ControlId::GearDown)));
    assert_eq!(run.heard[0].0, "own2");
    assert_eq!(run.heard[0].1, ["speed-high", "speed-high"]);
    run.panel.flight.speed = Some(100.0);
    run.fly(1.5);
    assert!(run.open().is_empty());
    run.panel.flight.speed = Some(1250.0);
    run.fly(5.0);
    assert!(run.open().is_empty(), "it rests for 20 s");
    run.fly(15.0);
    assert_eq!(run.open(), ["own1"]);
}

/// The alerts have no way to send anything (Developer Terms, section 4).
#[test]
fn the_alert_code_cannot_reach_the_action_gateway() {
    for source in [include_str!("../src/alerts.rs"), include_str!("../src/own_rules.rs")] {
        let code: String = source.lines().filter(|line| !line.trim_start().starts_with("//")).collect();
        for word in ["Link", "tap(", "PlayerInput", "trigger_game_action", "sc_telemetry_client", "Channel"] {
            assert!(!code.contains(word), "{word} in the alert code");
        }
    }
}

/// What the alerts make of a flight: the ids of the strips, the sounds and the kinds of the hits.
/// With `-- --nocapture` it prints the course.
fn course(frames: &[TelemetryStreamResponse]) -> (Vec<String>, Vec<Sound>, Vec<HitKind>) {
    let time = |frame: &TelemetryStreamResponse| frame.header.as_ref().map_or(0, |header| header.game_time_unix_ms);
    let mut watch = AlertWatch::default();
    let start = Instant::now();
    let (mut strips, mut sounds, mut hits) = (Vec::new(), Vec::<Sound>::new(), Vec::new());
    let (mut open, mut last_hit): (Vec<String>, u64) = (Vec::new(), 0);
    for frame in frames {
        #[allow(clippy::cast_sign_loss)]
        let ms = (time(frame) - time(&frames[0])).max(0) as u64;
        let now = start + Duration::from_millis(ms);
        let panel = PanelState::from_frame(frame);
        watch.observe(&panel, panel.ship.is_some(), now);
        let t = ms as f32 / 1000.0;
        for alert in watch.open().iter().filter(|alert| !open.contains(&alert.id)) {
            strips.push(alert.id.clone());
            println!("{t:7.1} {:?} {} · {} · {:?}", alert.level, alert.title, alert.detail, alert.action);
        }
        open = watch.open().iter().map(|alert| alert.id.clone()).collect();
        if let Some(sound) = watch.sound(now).filter(|sound| sounds.last().is_none_or(|last| sound.seq > last.seq)) {
            println!("{t:7.1}    heard: {} {}", sound.tone, sound.clips.join(" "));
            sounds.push(sound.clone());
        }
        if let Some(hit) = watch.hit(now).filter(|hit| hit.seq > last_hit) {
            last_hit = hit.seq;
            println!("{t:7.1}    hit: {:?} {:?}", hit.kind, hit.face);
            hits.push(hit.kind);
        }
    }
    println!("{} alerts, {} urgent sounds, {} hits", strips.len(), sounds.iter().filter(|sound| sound.level == Level::Critical).count(), hits.len());
    (strips, sounds, hits)
}

/// The simulator shows the three colours of the hits and what goes with them, and nothing by mistake.
#[test]
fn the_demo_flight_shows_each_kind_of_hit() {
    let (strips, _, hits) = course(&demo::flight());
    assert_eq!(strips, ["fire.hit", "shields.down", "fire.hull"]);
    assert!([HitKind::Shield, HitKind::Down, HitKind::Hull].iter().all(|kind| hits.contains(kind)), "{hits:?}");
}

/// Prints what a real recording would have shown when `GLASSORB_CAPTURE` names one. Recordings are
/// private, so this does nothing in the automated build.
#[test]
fn a_real_recording_stays_calm() {
    if let Some(path) = std::env::var_os("GLASSORB_CAPTURE") {
        course(&glassorb_hub_core::link::read_recording(std::path::Path::new(&path)).expect("the recording reads"));
    }
}
