//! The connection to the game or to the simulator, on top of the official SDK.
//!
//! [`Link`] owns one SDK game task. The task connects, reads the data stream and reconnects by
//! itself; [`Link::state`] turns its newest frame into what the panel shows.
//!
//! This file only reads. The one code path that sends a game action is the action gateway in
//! [`crate::actions`] (Star Citizen Developer Terms, section 4: an action only when the player
//! deliberately starts it).

use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

use sc_telemetry_client::{stream, ConnectionStatus, Passphrase};
use sc_telemetry_mock::{capture, ListActions, MockServer};
use sc_telemetry_proto::v1::{ContractDetails, TelemetryStreamResponse};
use serde::Serialize;
use tokio::task::JoinHandle;

use crate::actions::{self, ActionsView, InFlight};
use crate::alerts::{Alert, AlertConfig, AlertWatch, Hit, Sound};
use crate::demo;
use crate::panel::{JumpMemory, PanelState};
use crate::situation::{self, Situation, SituationWatch};

/// The port the game listens on by default.
pub const DEFAULT_PORT: u16 = 2942;

/// Without a frame for this long, a connection counts as stale. The game pauses for one to two
/// seconds after a quantum jump (technical test 2), which must not look like a lost connection.
pub const STALE_AFTER: Duration = Duration::from_secs(5);

/// The rate is measured over the frames of this time span.
const RATE_WINDOW: Duration = Duration::from_secs(2);
/// While the game is starting, the SDK retries at short intervals for this long.
const FAST_RETRY: Duration = Duration::from_secs(120);
/// The passphrase of the simulator. It is fixed; the simulator holds no secrets.
const SIMULATOR_PASSPHRASE: &str = "glassorb-simulator";

/// Where the data comes from.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Source {
    /// The game on this computer. The address is always `127.0.0.1`: the passphrase and the data
    /// are not encrypted and must not leave the computer.
    Game { port: u16, passphrase: String },
    /// The simulator with the built-in invented flight, repeated without end.
    Demo,
    /// The simulator replaying a recording (`.sctcap`, the SDK capture format).
    Replay { path: PathBuf, repeat: bool },
}

impl Source {
    fn kind(&self) -> &'static str {
        match self {
            Source::Game { .. } => "game",
            Source::Demo => "demo",
            Source::Replay { .. } => "replay",
        }
    }
}

/// The connection as the top bar shows it.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Conn {
    /// `idle` (nothing started), `connecting`, `live`, `stale`, `offline` or `rejected`
    /// (the game refused the passphrase).
    pub state: &'static str,
    /// `game`, `demo` or `replay`; `None` while idle.
    pub source: Option<&'static str>,
    /// Frames per second over the last two seconds.
    pub rate_hz: Option<f32>,
    /// Whole seconds since the last frame, while stale.
    pub silent_secs: Option<u64>,
    /// A sentence for the settings window, for example why there is no connection.
    pub detail: String,
}

/// Everything the windows draw: the connection and the panel values.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct LinkState {
    pub conn: Conn,
    pub panel: PanelState,
    pub actions: ActionsView,
    /// What the player is doing, the most important first (automatic page change). Empty while it
    /// is not known; the panel then stays on its page.
    pub situations: Vec<Situation>,
    /// The open alerts, the most important first. Only while live: without fresh data nothing is known.
    pub alerts: Vec<Alert>,
    /// The sound to play and the hit to show, each for a moment after it is due.
    pub sound: Option<Sound>,
    pub hit: Option<Hit>,
}

/// What a recording contains, for the settings window.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ReplayInfo {
    pub frames: usize,
    /// Game time from the first to the last frame.
    pub seconds: u64,
    /// The first vehicle in the recording.
    pub ship: Option<String>,
}

pub(crate) struct Session {
    source: &'static str,
    task: stream::GameTask,
    pump: JoinHandle<()>,
    pub(crate) receivers: stream::Receivers,
    simulator: Option<MockServer>,
}

#[derive(Default)]
struct Shared {
    status: Option<ConnectionStatus>,
    /// The game refused the last passphrase; the next attempt waits a second, as the SDK asks.
    rejected: bool,
    arrivals: VecDeque<Instant>,
    last_arrival: Option<Instant>,
    connected_since: Option<Instant>,
    /// The newest frame, kept while the simulator starts its flight again.
    last_frame: Option<TelemetryStreamResponse>,
    /// The details of the tracked contract. The game sends them once per revision and leaves them
    /// out of the other frames, so they are kept here while the player tracks the contract.
    contract: Option<ContractDetails>,
    /// The distance left at the start of the quantum jump under way, for the jump's progress.
    jump: JumpMemory,
    /// What the player is doing. Kept across a lost connection, so the panel stays on its page.
    situation: SituationWatch,
    /// Warnings and feedback. It reads what the panel shows and has no way to send anything.
    alerts: AlertWatch,
}

/// The connection to the game or the simulator.
pub struct Link {
    shared: Arc<Mutex<Shared>>,
    pub(crate) session: Mutex<Option<Session>>,
    /// "Send actions to the game". Off until the app switches it on from its settings.
    pub(crate) sending: AtomicBool,
    pub(crate) in_flight: InFlight,
}

impl Default for Link {
    fn default() -> Self {
        Self::new()
    }
}

pub(crate) fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    // A panic while the lock was held must not take the whole app down with it.
    mutex.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
}

/// Reads a recording. Runs on the calling thread; a recording of 20 minutes is about 15 MB.
pub fn read_recording(path: &Path) -> Result<Vec<TelemetryStreamResponse>, String> {
    let frames = capture::read_file(path)
        .map_err(|error| format!("{} cannot be read as a recording: {error}", path.display()))?;
    if frames.is_empty() {
        return Err(format!("{} contains no frames", path.display()));
    }
    Ok(frames)
}

fn game_time(frame: &TelemetryStreamResponse) -> Option<i64> {
    frame.header.as_ref().map(|h| h.game_time_unix_ms).filter(|ms| *ms > 0)
}

/// Frame count, length and ship of a recording.
pub fn replay_info(frames: &[TelemetryStreamResponse]) -> ReplayInfo {
    let span_ms = match (frames.first().and_then(game_time), frames.last().and_then(game_time)) {
        (Some(first), Some(last)) if last > first => (last - first) as u64,
        _ => 0,
    };
    ReplayInfo {
        frames: frames.len(),
        seconds: span_ms / 1000,
        ship: frames
            .iter()
            .find_map(|f| f.vehicle.as_ref()?.state.as_ref())
            .map(|v| v.name.clone())
            .filter(|name| !name.is_empty()),
    }
}

/// The pace of a recording: its game time divided by its frames, within sensible limits.
/// Capture files carry no arrival times.
fn replay_interval(frames: &[TelemetryStreamResponse]) -> Duration {
    let info = replay_info(frames);
    if info.frames < 2 || info.seconds == 0 {
        return demo::INTERVAL;
    }
    let ms = info.seconds * 1000 / (info.frames as u64 - 1);
    Duration::from_millis(ms.clamp(20, 200))
}

impl Link {
    pub fn new() -> Self {
        Self {
            shared: Arc::new(Mutex::new(Shared::default())),
            session: Mutex::new(None),
            sending: AtomicBool::new(false),
            in_flight: InFlight::default(),
        }
    }

    /// Starts connecting to `source`, after stopping what ran before. Returns once the connection
    /// task runs; the task connects in the background and keeps trying until [`stop`](Self::stop).
    ///
    /// Must be called on a tokio runtime.
    pub async fn start(&self, source: Source) -> Result<(), String> {
        self.stop().await;

        let kind = source.kind();
        let (simulator, port, pasted) = match source {
            Source::Game { port, passphrase } => (None, port, passphrase),
            Source::Demo => {
                let mock = simulator(demo::tour(), demo::INTERVAL, true).await;
                let port = mock.addr().port();
                (Some(mock), port, SIMULATOR_PASSPHRASE.to_owned())
            }
            Source::Replay { path, repeat } => {
                let frames = tokio::task::spawn_blocking(move || read_recording(&path))
                    .await
                    .map_err(|error| format!("reading the recording failed: {error}"))??;
                let interval = replay_interval(&frames);
                let mock = simulator(frames, interval, repeat).await;
                let port = mock.addr().port();
                (Some(mock), port, SIMULATOR_PASSPHRASE.to_owned())
            }
        };

        let passphrase = match Passphrase::parse(&pasted) {
            Ok(Some(passphrase)) => passphrase,
            Ok(None) => return Err("The passphrase is empty. Copy it from the game options.".to_owned()),
            Err(error) => return Err(format!("The passphrase cannot be used: {error}.")),
        };

        let after_rejection = {
            let mut shared = lock(&self.shared);
            let after_rejection = std::mem::take(&mut shared.rejected);
            shared.restart();
            shared.status = Some(ConnectionStatus::Connecting);
            after_rejection
        };

        let (senders, receivers) = stream::channels();
        let task = stream::spawn(
            stream::Dial {
                addr: format!("127.0.0.1:{port}"),
                passphrase: Some(passphrase),
                after_rejection,
                fast_until: Some(tokio::time::Instant::now() + FAST_RETRY),
            },
            senders,
        );
        let pump = tokio::spawn(pump(receivers.clone(), Arc::clone(&self.shared)));

        *lock(&self.session) = Some(Session {
            source: kind,
            task,
            pump,
            receivers,
            simulator,
        });
        Ok(())
    }

    /// Stops the connection task and the simulator. Does nothing when nothing runs.
    pub async fn stop(&self) {
        let Some(session) = lock(&self.session).take() else {
            return;
        };
        session.task.abort();
        session.pump.abort();
        let _ = session.pump.await;
        if let Some(simulator) = session.simulator {
            simulator.shutdown().await;
        }
        lock(&self.shared).restart();
    }

    /// The player's choices for the alerts. Call it at the start and whenever the settings change.
    pub fn set_alerts(&self, config: AlertConfig) {
        lock(&self.shared).alerts.configure(config);
    }

    /// DISMISS on the panel or a tablet: closes an alert until its cause is gone once. This changes
    /// only what is shown.
    pub fn dismiss_alert(&self, id: &str) {
        lock(&self.shared).alerts.dismiss(id);
    }

    /// The state for the windows, as of `now`.
    pub fn state_at(&self, now: Instant) -> LinkState {
        let (source, frame, connected, offered) = {
            let session = lock(&self.session);
            match session.as_ref() {
                Some(session) => (
                    Some(session.source),
                    session.receivers.frames.borrow().clone(),
                    session.receivers.channel.borrow().is_some(),
                    session.receivers.actions.borrow().clone(),
                ),
                None => (None, None, false, None),
            }
        };
        let sending = self.sending.load(Ordering::SeqCst);
        let mut shared = lock(&self.shared);
        let Some(source) = source else {
            return LinkState {
                conn: Conn {
                    state: "idle",
                    source: None,
                    rate_hz: None,
                    silent_secs: None,
                    detail: String::new(),
                },
                panel: PanelState::empty(),
                actions: actions::view(sending, false, None, &PanelState::empty()),
                situations: Vec::new(),
                alerts: Vec::new(),
                sound: None,
                hit: None,
            };
        };
        let is_simulator = source != "game";

        let (state, detail, keep_last) = match shared.status.clone() {
            None | Some(ConnectionStatus::Connecting) => ("connecting", String::new(), is_simulator),
            Some(ConnectionStatus::Connected | ConnectionStatus::Stale) => ("live", String::new(), true),
            Some(ConnectionStatus::Unauthenticated) => (
                "rejected",
                "The game refused the passphrase. Copy it from the game options again.".to_owned(),
                false,
            ),
            // The simulator ends its stream at the end of the flight and the SDK task connects
            // again: that is the repeat, not a lost connection.
            Some(ConnectionStatus::Disconnected { last_error: None }) if is_simulator => {
                ("connecting", "The flight starts again.".to_owned(), true)
            }
            Some(ConnectionStatus::Disconnected { last_error }) => (
                "offline",
                match last_error {
                    Some(error) => format!("{} Trying again.", plain_error(&error)),
                    None => "The data stream ended. Trying again.".to_owned(),
                },
                false,
            ),
        };

        let silent = shared
            .last_arrival
            .or(shared.connected_since)
            .map(|at| now.saturating_duration_since(at));
        let (state, silent_secs) = match (state, silent) {
            ("live", Some(silent)) if silent >= STALE_AFTER => ("stale", Some(silent.as_secs())),
            _ => (state, None),
        };

        // What a tap would do is judged on the live frame only, exactly as `tap` judges it; the
        // frame kept across a simulator restart is for the display.
        let actions = actions::view(
            sending,
            connected,
            offered.as_deref(),
            &frame.as_ref().map_or_else(PanelState::empty, PanelState::from_frame),
        );
        let frame = frame.or_else(|| if keep_last { shared.last_frame.clone() } else { None });
        LinkState {
            conn: Conn {
                state,
                source: Some(source),
                rate_hz: if state == "live" { shared.rate(now) } else { None },
                silent_secs,
                detail,
            },
            panel: frame
                .as_ref()
                .map_or_else(PanelState::empty, |f| {
                    PanelState::from_frame_with(f, shared.contract.as_ref()).with_jump(&shared.jump)
                }),
            actions,
            situations: shared.situation.current(),
            alerts: if state == "live" { shared.alerts.open().to_vec() } else { Vec::new() },
            sound: shared.alerts.sound(now).filter(|_| state == "live").cloned(),
            hit: shared.alerts.hit(now).filter(|_| state == "live"),
        }
    }

    /// The state for the windows, now.
    pub fn state(&self) -> LinkState {
        self.state_at(Instant::now())
    }
}

async fn simulator(frames: Vec<TelemetryStreamResponse>, interval: Duration, repeat: bool) -> MockServer {
    let builder = MockServer::builder()
        .frames(frames)
        .interval(interval)
        .passphrase(SIMULATOR_PASSPHRASE)
        // The simulator takes taps like the game does, but its data does not react to them.
        .list_actions(ListActions::Ok(actions::simulator_actions()));
    // At the end: either end the stream, so that the SDK task connects again and the flight
    // starts over, or keep sending the last frame.
    if repeat { builder.end_stream() } else { builder.freeze() }.start().await
}

/// Follows the SDK's channels. It only reads.
async fn pump(mut receivers: stream::Receivers, shared: Arc<Mutex<Shared>>) {
    loop {
        tokio::select! {
            changed = receivers.frames.changed() => {
                if changed.is_err() { break; }
                let frame = receivers.frames.borrow_and_update().clone();
                let mut shared = lock(&shared);
                if let Some(frame) = frame {
                    if let Some(state) = frame.actor.as_ref().and_then(|a| a.state.as_ref()) {
                        match state.tracked_contract.as_ref() {
                            None => shared.contract = None,
                            Some(tracked) => {
                                if let Some(details) = tracked.details.as_ref() {
                                    shared.contract = Some(details.clone());
                                }
                            }
                        }
                    }
                    shared.jump.observe(&frame);
                    let now = Instant::now();
                    shared.situation.observe(&frame, now);
                    let panel = PanelState::from_frame_with(&frame, shared.contract.as_ref());
                    shared.alerts.observe(&panel, situation::flies(&frame), now);
                    shared.arrivals.push_back(now);
                    shared.trim(now);
                    shared.last_arrival = Some(now);
                    shared.last_frame = Some(frame);
                }
            }
            changed = receivers.status.changed() => {
                if changed.is_err() { break; }
                let status = receivers.status.borrow_and_update().clone();
                let mut shared = lock(&shared);
                match &status {
                    ConnectionStatus::Connected => {
                        shared.connected_since = Some(Instant::now());
                        shared.last_arrival = None;
                    }
                    ConnectionStatus::Unauthenticated => shared.rejected = true,
                    ConnectionStatus::Disconnected { .. } => {
                        shared.contract = None;
                        shared.jump = JumpMemory::default();
                        shared.alerts.reset();
                        shared.connected_since = None;
                        shared.last_arrival = None;
                        shared.arrivals.clear();
                    }
                    ConnectionStatus::Connecting | ConnectionStatus::Stale => {}
                }
                shared.status = Some(status);
            }
        }
    }
}

impl Shared {
    /// Another source starts, or none: everything known is forgotten, except what the app was told.
    fn restart(&mut self) {
        let mut alerts = std::mem::take(&mut self.alerts);
        alerts.reset();
        *self = Self { rejected: self.rejected, alerts, ..Self::default() };
    }

    fn trim(&mut self, now: Instant) {
        while self
            .arrivals
            .front()
            .is_some_and(|at| now.saturating_duration_since(*at) > RATE_WINDOW)
        {
            self.arrivals.pop_front();
        }
    }

    fn rate(&mut self, now: Instant) -> Option<f32> {
        self.trim(now);
        let (first, last) = (self.arrivals.front()?, self.arrivals.back()?);
        let span = last.duration_since(*first).as_secs_f32();
        (self.arrivals.len() >= 2 && span > 0.0).then(|| (self.arrivals.len() - 1) as f32 / span)
    }
}

/// A connection error in plain words.
fn plain_error(error: &str) -> String {
    let lower = error.to_lowercase();
    if lower.contains("refused") || lower.contains("10061") || lower.contains("transport") || lower.contains("connect") {
        "Nothing answers: the game is not running or Game Telemetry is off.".to_owned()
    } else {
        format!("Connection error: {error}.")
    }
}
