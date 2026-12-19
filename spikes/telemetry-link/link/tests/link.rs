//! Technical test 2, automated part: the link against the SDK mock server.
//!
//! The mock server speaks the same protocol as the game, so these tests need no game. They run
//! in GitHub Actions on Windows before the EXE is built.

use std::time::Duration;

use glassorb_link_spike::{
    simulator, view, without_player_data, PlayerInput, Snapshot, Source, TelemetryLink,
};
use sc_telemetry_mock::{capture, sample_frames, MockServer};
use sc_telemetry_proto::v1::{
    vehicle_annunciator::AnnunciatorState, TelemetryStreamResponse, TriggerGameActionStatus,
};

const PASSPHRASE: &str = "test-passphrase";
const WAIT: Duration = Duration::from_secs(10);

fn game(mock: &MockServer, passphrase: &str) -> Source {
    Source::Game {
        port: mock.addr().port(),
        passphrase: passphrase.to_owned(),
    }
}

/// A mock server that behaves like the game with one action on offer.
async fn mock_game(frames: Vec<TelemetryStreamResponse>) -> MockServer {
    MockServer::builder()
        .frames(frames)
        .interval(Duration::from_millis(10))
        .passphrase(PASSPHRASE)
        .actions([("v_lights", "lights_controller")])
        .start()
        .await
}

/// Waits until the snapshot meets `ready`; panics with the last snapshot after [`WAIT`].
async fn wait_for(link: &TelemetryLink, what: &str, ready: impl Fn(&Snapshot) -> bool) -> Snapshot {
    let deadline = tokio::time::Instant::now() + WAIT;
    loop {
        let snapshot = link.snapshot();
        if ready(&snapshot) {
            return snapshot;
        }
        assert!(
            tokio::time::Instant::now() < deadline,
            "never saw: {what}. Last state: {} {} · {} frames, {} missing · log: {:?}",
            snapshot.status,
            snapshot.detail,
            snapshot.frames,
            snapshot.gaps,
            snapshot.log
        );
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
}

async fn connected(link: &TelemetryLink) -> Snapshot {
    wait_for(link, "connected with frames and the action list", |s| {
        s.status == "connected" && s.frames > 0 && s.action_count.is_some()
    })
    .await
}

fn value<'a>(snapshot: &'a Snapshot, id: &str) -> &'a str {
    &snapshot
        .values
        .iter()
        .find(|value| value.id == id)
        .unwrap_or_else(|| panic!("the panel has no value `{id}`"))
        .text
}

#[tokio::test]
async fn connects_reads_frames_and_lists_actions() {
    let mock = mock_game(simulator::flight()).await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");

    let snapshot = connected(&link).await;
    assert_eq!(snapshot.action_count, Some(1));
    assert_eq!(link.actions()[0].name, "v_lights");
    assert_eq!(value(&snapshot, "veh_manufacturer"), "Roberts Space Industries");
    assert_eq!(value(&snapshot, "game_state"), "IN GAME");
    assert_ne!(value(&snapshot, "speed"), "—", "the speed is read through the field catalog");
    assert_eq!(snapshot.lamps.len(), 10);

    wait_for(&link, "a measured frame rate", |s| s.rate.is_some() && s.frames > 20).await;

    link.disconnect().await;
    assert_eq!(link.snapshot().status, "idle");
}

/// The SDK hands on only the newest frame. When frames arrive in a burst, the panel must end
/// up on the newest one, and the skipped ones must be counted as missing, not lost track of.
#[tokio::test]
async fn a_burst_ends_on_the_newest_frame_and_counts_skipped_ones_as_missing() {
    const SENT: u64 = 100;
    let mut frames = simulator::flight();
    frames.truncate(SENT as usize);
    let newest = view::values(frames.last());
    let mock = MockServer::builder()
        .frames(frames)
        // Far faster than the game, so that bursts happen on every system.
        .interval(Duration::from_micros(200))
        .passphrase(PASSPHRASE)
        .hang()
        .start()
        .await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");

    let snapshot = wait_for(&link, "the newest frame counted", |s| s.sequence == Some(SENT)).await;
    assert_eq!(snapshot.values, newest, "the panel shows the newest frame");
    assert!(snapshot.frames >= 1);
    assert!(
        snapshot.frames + snapshot.gaps <= SENT,
        "{} received + {} missing is more than the {SENT} sent",
        snapshot.frames,
        snapshot.gaps
    );
    link.disconnect().await;
}

#[tokio::test]
async fn a_wrong_passphrase_is_reported_and_not_retried() {
    let mock = mock_game(sample_frames(50)).await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, "wrong")).await.expect("connect starts");

    wait_for(&link, "passphrase refused", |s| s.status == "unauthenticated").await;
    let calls = mock.counters().rejected_calls;
    tokio::time::sleep(Duration::from_millis(1500)).await;
    assert_eq!(
        mock.counters().rejected_calls,
        calls,
        "a refused passphrase must not be sent again and again"
    );
    link.disconnect().await;
}

#[tokio::test]
async fn an_empty_passphrase_is_refused_before_anything_is_sent() {
    let mock = mock_game(sample_frames(5)).await;
    let link = TelemetryLink::new();
    let error = link.connect(game(&mock, "   ")).await.expect_err("no passphrase, no connection");
    assert!(error.contains("empty"), "{error}");
    assert_eq!(mock.counters().stream_opens, 0);
    assert!(!link.snapshot().active);
}

/// Licence guard: one input of the player is exactly one request to the game.
#[tokio::test]
async fn one_player_input_sends_exactly_one_action() {
    let mock = mock_game(sample_frames(1000)).await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");
    connected(&link).await;

    let result = link
        .send_action("v_lights", PlayerInput::Button, None)
        .await
        .expect("the request is sent");
    assert!(result.ok);
    assert_eq!(result.status, "OK");

    // Give a wrongly repeated request the time to show up.
    tokio::time::sleep(Duration::from_millis(500)).await;
    assert_eq!(mock.counters().trigger_calls, ["v_lights"]);
    assert_eq!(mock.counters().trigger_holds, [None], "a tap, not a hold");

    let counters = link.snapshot().counters;
    assert_eq!((counters.sent, counters.ok, counters.refused), (1, 1, 0));

    link.send_action("v_lights", PlayerInput::Key, Some("active window: test"))
        .await
        .expect("the second request is sent");
    assert_eq!(mock.counters().trigger_calls.len(), 2, "two inputs, two requests");
    link.disconnect().await;
}

/// Licence guard: the data alone never sends an action, not even when a warning lamp is on.
#[tokio::test]
async fn telemetry_alone_never_sends_an_action() {
    let mut frames = simulator::flight();
    frames.truncate(400);
    for frame in &mut frames {
        let annunciators = frame
            .vehicle
            .as_mut()
            .and_then(|vehicle| vehicle.state.as_mut())
            .and_then(|state| state.annunciators.as_mut())
            .expect("the invented flight has warning lamps");
        annunciators.set_shld(AnnunciatorState::MajorFlashing);
        annunciators.set_misl(AnnunciatorState::MajorOn);
    }
    let mock = mock_game(frames).await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");

    let snapshot = wait_for(&link, "200 frames with warnings", |s| s.frames >= 200).await;
    let lamp = |id: &str| snapshot.lamps.iter().find(|lamp| lamp.id == id).expect("lamp").state;
    assert_eq!(lamp("ann_shld"), "major blink");
    assert_eq!(lamp("ann_misl"), "major");

    assert!(mock.counters().trigger_calls.is_empty(), "no input, no action");
    assert_eq!(link.snapshot().counters.sent, 0);
    link.disconnect().await;
}

/// A refused action is shown to the player and not sent again.
#[tokio::test]
async fn a_refused_action_is_reported_and_not_repeated() {
    let mock = MockServer::builder()
        .frames(sample_frames(1000))
        .interval(Duration::from_millis(10))
        .passphrase(PASSPHRASE)
        .actions([("v_lights", "lights_controller")])
        .trigger_status(TriggerGameActionStatus::RateLimited)
        .start()
        .await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");
    connected(&link).await;

    let result = link
        .send_action("v_lights", PlayerInput::Button, None)
        .await
        .expect("the request is sent");
    assert!(!result.ok);
    assert_eq!(result.status, "RATE_LIMITED");

    tokio::time::sleep(Duration::from_millis(500)).await;
    assert_eq!(mock.counters().trigger_calls.len(), 1, "no retry");
    let counters = link.snapshot().counters;
    assert_eq!((counters.sent, counters.ok, counters.refused), (1, 0, 1));
    link.disconnect().await;
}

#[tokio::test]
async fn nothing_is_sent_without_a_connection_or_for_an_unlisted_action() {
    let link = TelemetryLink::new();
    link.send_action("v_lights", PlayerInput::Button, None)
        .await
        .expect_err("not connected");

    let mock = mock_game(sample_frames(1000)).await;
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");
    connected(&link).await;
    link.send_action("v_self_destruct", PlayerInput::Button, None)
        .await
        .expect_err("the game does not list this action");

    assert!(mock.counters().trigger_calls.is_empty());
    assert_eq!(link.snapshot().counters.sent, 0);
    link.disconnect().await;
}

/// The game closes the stream (for example when it is restarted): the link notices and comes back.
#[tokio::test]
async fn reconnects_after_the_stream_drops() {
    let mock = MockServer::builder()
        .frames(sample_frames(20))
        .interval(Duration::from_millis(10))
        .passphrase(PASSPHRASE)
        .actions([("v_lights", "lights_controller")])
        .abort()
        .start()
        .await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");

    let dropped = wait_for(&link, "a lost connection", |s| s.drops >= 1).await;
    mock.wait_for_stream_opens(2, WAIT).await;
    wait_for(&link, "frames after the reconnect", |s| s.frames > dropped.frames).await;
    link.disconnect().await;
}

/// A recording holds the frames without the player's name and balance, and the SDK reads it back.
#[tokio::test]
async fn a_recording_leaves_out_the_player_name_and_balance() {
    let mut frames = simulator::flight();
    frames.truncate(300);
    for frame in &mut frames {
        let state = frame
            .actor
            .as_mut()
            .and_then(|actor| actor.state.as_mut())
            .expect("the invented flight has a player");
        state.player_name = "RealPlayerName".to_owned();
        state.uec_balance = 1_234_567;
    }
    let mock = mock_game(frames.clone()).await;
    let link = TelemetryLink::new();
    link.connect(game(&mock, PASSPHRASE)).await.expect("connect starts");
    connected(&link).await;

    let dir = std::env::temp_dir().join(format!("glassorb-capture-test-{}", std::process::id()));
    std::fs::create_dir_all(&dir).expect("temp dir");
    let path = link.start_recording(&dir).expect("recording starts");
    wait_for(&link, "50 recorded frames", |s| s.capture.frames >= 50).await;
    link.stop_recording();
    let written = link.snapshot().capture;
    assert!(!written.recording);

    let bytes = std::fs::read(&path).expect("the capture file exists");
    assert_eq!(bytes.len() as u64, written.bytes);
    assert!(
        !bytes.windows(14).any(|window| window == b"RealPlayerName"),
        "the player name must not be in the file"
    );
    let recorded = capture::read_file(&path).expect("the SDK reads the capture");
    assert_eq!(recorded.len() as u64, written.frames);
    for frame in &recorded {
        let state = frame.actor.as_ref().and_then(|actor| actor.state.as_ref()).expect("player");
        assert_eq!(state.player_name, "");
        assert_eq!(state.uec_balance, 0);
        assert_eq!(state.seat_name, "Pilot", "everything else stays");
    }

    let cleaned = without_player_data(&frames[0]);
    assert_eq!(cleaned.vehicle, frames[0].vehicle, "ship data is recorded unchanged");
    assert_eq!(cleaned.header, frames[0].header);

    link.disconnect().await;
    std::fs::remove_dir_all(&dir).expect("clean up");
}

/// The simulator of the test tool: connect, read, send, and count what arrived.
#[tokio::test]
async fn the_simulator_answers_like_the_game() {
    let link = TelemetryLink::new();
    link.connect(Source::Simulator).await.expect("the simulator starts");

    let snapshot = connected(&link).await;
    assert_eq!(value(&snapshot, "veh_name"), "GlassOrb Simulator Ship");
    assert!(snapshot.action_count.unwrap_or(0) > 10);

    let result = link
        .send_action("v_lights", PlayerInput::Button, None)
        .await
        .expect("the request is sent");
    assert!(result.ok);
    assert_eq!(link.snapshot().counters.simulator, 1);

    let report = link.report("test");
    assert!(report.contains("v_lights -> OK"));
    assert!(report.contains("ACTIONS OFFERED BY THE GAME"));
    assert!(!report.contains(simulator::PASSPHRASE), "the passphrase is never written");

    link.disconnect().await;
    let after = link.report("test");
    assert!(after.contains("v_toggle_landing_system"), "the action list stays in the report");
    assert!(after.contains("GlassOrb Simulator Ship"), "the last values stay in the report");
}
