//! Technical test 2 (spike): connect to the Star Citizen telemetry service, read the data
//! stream and send one action when the player asks for it.
//!
//! Everything that talks to the game is in this crate, on top of the official SDK crates. The
//! test window (`src-tauri`) only draws [`Snapshot`] and forwards the player's input.
//!
//! Licence rule built into the design (Star Citizen Developer Terms, section 4): a game action
//! is sent only when the player deliberately starts it. [`TelemetryLink::send_action`] is the
//! only place that sends one, it needs a [`PlayerInput`], it sends exactly one request and it
//! never repeats a request on its own. Nothing in the frame handling calls it.

pub mod simulator;
pub mod view;

use std::collections::VecDeque;
use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

use sc_field_catalog::FieldDef;
use sc_telemetry_client::{stream, trigger_game_action, ConnectionStatus, Passphrase};
use sc_telemetry_mock::{capture, MockServer};
use sc_telemetry_proto::v1::{TelemetryStreamResponse, TriggerGameActionStatus, TriggerableAction};
use serde::Serialize;
use tokio::task::JoinHandle;

pub use view::{LampView, ValueView};

/// The port the game listens on by default (`grpc.client.server.port`).
pub const DEFAULT_PORT: u16 = 2942;

/// How long the data is watched for a change after an action was sent.
const MIRROR_WINDOW: Duration = Duration::from_secs(3);
/// The rate is measured over the frames of this time span.
const RATE_WINDOW: Duration = Duration::from_secs(2);
/// A recording stops by itself at this many frames (30 minutes at 20 frames per second).
const CAPTURE_MAX_FRAMES: u64 = 36_000;
/// Log lines sent to the panel with every snapshot.
const LOG_SHOWN: usize = 40;
/// While the game is starting, the SDK retries at short intervals for this long.
const FAST_RETRY: Duration = Duration::from_secs(120);

/// Where to connect.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Source {
    /// The SDK mock server with an invented flight, started inside this process.
    Simulator,
    /// The game on this computer. The address is always `127.0.0.1`: the passphrase and the data
    /// are not encrypted and must not leave the computer.
    Game { port: u16, passphrase: String },
}

/// How the player started an action. There is deliberately no variant for "the data changed" or
/// "a timer ran out": the licence allows only actions that the player starts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PlayerInput {
    /// A click or tap on the send button.
    Button,
    /// A press of the key chosen in the panel.
    Key,
}

/// One action from the game's list.
#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct ActionInfo {
    pub name: String,
    pub category: String,
    pub holdable: bool,
}

#[derive(Clone, Copy, Debug, Default, Serialize, PartialEq, Eq)]
pub struct Counters {
    /// Requests sent to the game or the simulator.
    pub sent: u32,
    /// Requests the game answered with `OK`.
    pub ok: u32,
    /// Requests with any other answer, or that failed.
    pub refused: u32,
    /// `TriggerGameAction` calls the simulator received. Stays 0 with the game.
    pub simulator: u32,
}

#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "camelCase")]
pub struct ResultView {
    pub action: String,
    /// The answer of the game, for example `OK` or `RATE_LIMITED`, or `FAILED TO SEND`.
    pub status: String,
    pub ok: bool,
    pub detail: String,
}

#[derive(Clone, Debug, Default, Serialize, PartialEq, Eq)]
#[serde(rename_all = "camelCase")]
pub struct CaptureView {
    pub recording: bool,
    pub frames: u64,
    pub bytes: u64,
    pub file: Option<String>,
}

#[derive(Clone, Debug, Serialize, PartialEq, Eq)]
pub struct LogEntry {
    pub time: String,
    pub text: String,
    /// `""`, `"ok"` or `"warn"`.
    pub kind: &'static str,
}

/// Everything the panel shows, built four times per second.
#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Snapshot {
    /// A connection task is running (also while it waits for the game).
    pub active: bool,
    /// `idle`, `connecting`, `connected`, `disconnected` or `unauthenticated`.
    pub status: &'static str,
    pub detail: String,
    pub frames: u64,
    /// Frames per second over the last two seconds.
    pub rate: Option<f64>,
    /// Frames that carried the same sequence number as the one before: the game sent its state
    /// again without having advanced (seen around the end of a quantum jump).
    pub repeats: u64,
    /// The longest time between two frames since the connection was made.
    pub longest_pause_ms: Option<u64>,
    /// The sequence number of the last frame counted. The game's numbers advance by about 3 to
    /// 4 per frame, so they order frames but do not count them.
    pub sequence: Option<u64>,
    pub connected_ms: Option<u64>,
    /// How often an established connection was lost.
    pub drops: u32,
    pub values: Vec<ValueView>,
    pub lamps: Vec<LampView>,
    pub action_count: Option<usize>,
    /// Changes whenever the action list changes; the panel then fetches the list again.
    pub actions_revision: u64,
    pub counters: Counters,
    pub last_result: Option<ResultView>,
    pub capture: CaptureView,
    /// Newest first.
    pub log: Vec<LogEntry>,
}

struct Session {
    task: stream::GameTask,
    pump: JoinHandle<()>,
    receivers: stream::Receivers,
    simulator: Option<MockServer>,
}

/// One sent action: the game's answer and what the data did afterwards.
struct ResultRecord {
    action: String,
    status: String,
    ok: bool,
    answer: String,
    reactions: Vec<String>,
}

impl ResultRecord {
    fn view(&self) -> ResultView {
        let detail = std::iter::once(&self.answer)
            .chain(&self.reactions)
            .filter(|part| !part.is_empty())
            .cloned()
            .collect::<Vec<_>>()
            .join(" · ");
        ResultView {
            action: self.action.clone(),
            status: self.status.clone(),
            ok: self.ok,
            detail,
        }
    }
}

struct Recording {
    out: BufWriter<File>,
    path: PathBuf,
}

/// Watches the data after an action for the change the action caused.
struct MirrorWatch {
    result_serial: u64,
    sent_at: Instant,
    before: Vec<(&'static FieldDef, String)>,
    changes: u32,
}

#[derive(Default)]
struct Shared {
    status: Option<ConnectionStatus>,
    label: String,
    last_logged_error: Option<String>,
    was_connected: bool,
    /// The game refused the last passphrase; the next attempt waits a second, as the SDK asks.
    rejected: bool,

    frames: u64,
    repeats: u64,
    last_sequence: Option<u64>,
    last_arrival: Option<Instant>,
    longest_pause: Option<Duration>,
    arrivals: VecDeque<Instant>,
    connected_since: Option<Instant>,
    drops: u32,

    actions: Vec<ActionInfo>,
    actions_known: bool,
    actions_revision: u64,
    /// The last list the game sent and the last frame, kept after a disconnect for the report.
    reported_actions: Vec<ActionInfo>,
    last_frame: Option<TelemetryStreamResponse>,

    counters: Counters,
    results: Vec<ResultRecord>,
    watch: Option<MirrorWatch>,

    recording: Option<Recording>,
    capture: CaptureView,

    log: Vec<LogEntry>,
}

/// The connection to the game or the simulator, with its counters and log.
pub struct TelemetryLink {
    shared: Arc<Mutex<Shared>>,
    session: Mutex<Option<Session>>,
}

impl Default for TelemetryLink {
    fn default() -> Self {
        Self::new()
    }
}

fn lock<T>(mutex: &Mutex<T>) -> MutexGuard<'_, T> {
    // A panic while the lock was held must not take the whole tool down with it.
    mutex.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
}

impl TelemetryLink {
    pub fn new() -> Self {
        Self {
            shared: Arc::new(Mutex::new(Shared::default())),
            session: Mutex::new(None),
        }
    }

    /// Adds a line to the log, for the window around this crate.
    pub fn note(&self, text: impl Into<String>, warn: bool) {
        lock(&self.shared).log(text, if warn { "warn" } else { "" });
    }

    /// Starts connecting. Returns at once; the SDK task connects in the background and tries
    /// again by itself until [`disconnect`](Self::disconnect) stops it.
    ///
    /// Must be called on a tokio runtime.
    pub async fn connect(&self, source: Source) -> Result<(), String> {
        if lock(&self.session).is_some() {
            return Err("already connected".to_owned());
        }

        let (simulator, port, pasted) = match source {
            Source::Simulator => {
                let mock = simulator::start().await;
                let port = mock.addr().port();
                (Some(mock), port, simulator::PASSPHRASE.to_owned())
            }
            Source::Game { port, passphrase } => (None, port, passphrase),
        };
        let label = if simulator.is_some() {
            format!("simulator (127.0.0.1:{port})")
        } else {
            format!("127.0.0.1:{port}")
        };

        let passphrase = match Passphrase::parse(&pasted) {
            Ok(Some(passphrase)) => passphrase,
            Ok(None) => {
                let message = "The passphrase is empty. Copy it from the game options.";
                lock(&self.shared).log(message, "warn");
                return Err(message.to_owned());
            }
            Err(error) => {
                let message = format!("The passphrase cannot be used: {error}.");
                lock(&self.shared).log(message.clone(), "warn");
                return Err(message);
            }
        };

        let after_rejection = {
            let mut shared = lock(&self.shared);
            shared.reset_for_connect(&label);
            shared.log(format!("connecting to {label}"), "");
            std::mem::take(&mut shared.rejected)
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

        *lock(&self.session) = Some(Session { task, pump, receivers, simulator });
        Ok(())
    }

    /// Stops the connection task, a running recording and the simulator.
    pub async fn disconnect(&self) {
        let Some(session) = lock(&self.session).take() else {
            return;
        };
        session.task.abort();
        session.pump.abort();
        // The pump may be in the middle of a frame; wait until it is gone before the summary.
        let _ = session.pump.await;
        if let Some(simulator) = session.simulator {
            simulator.shutdown().await;
        }

        let mut shared = lock(&self.shared);
        shared.stop_recording("recording stopped");
        shared.watch = None;
        shared.status = None;
        shared.connected_since = None;
        shared.arrivals.clear();
        shared.set_actions(None);
        let frames = shared.frames;
        shared.log(format!("disconnected ({frames} frames received)"), "");
    }

    /// The actions the game offers right now. Empty while there is no connection.
    pub fn actions(&self) -> Vec<ActionInfo> {
        lock(&self.shared).actions.clone()
    }

    /// Sends one action to the game because the player asked for it.
    ///
    /// One call sends exactly one `TriggerGameAction` request. A refused or failed request is
    /// reported and not repeated. `note` is added to the log line, for example the window that
    /// was active when the key was pressed.
    pub async fn send_action(
        &self,
        name: &str,
        input: PlayerInput,
        note: Option<&str>,
    ) -> Result<ResultView, String> {
        let how = match input {
            PlayerInput::Button => "button",
            PlayerInput::Key => "key",
        };

        // Take what is needed and let go of the lock before waiting for the game.
        let (link, frame, is_simulator) = {
            let session = lock(&self.session);
            match session.as_ref() {
                Some(session) => (
                    session.receivers.channel.borrow().clone(),
                    session.receivers.frames.borrow().clone(),
                    session.simulator.is_some(),
                ),
                None => (None, None, false),
            }
        };
        let Some(link) = link else {
            let message = format!("not connected, {name} was not sent");
            lock(&self.shared).log(message.clone(), "warn");
            return Err(message);
        };

        let serial = {
            let mut shared = lock(&self.shared);
            let known = shared.actions.iter().any(|action| action.name == name);
            if !known {
                let message = format!("{name} is not in the game's action list, not sent");
                shared.log(message.clone(), "warn");
                return Err(message);
            }
            let origin = note.map_or_else(|| how.to_owned(), |note| format!("{how}, {note}"));
            shared.log(format!("send {name} ({origin})"), "");
            shared.counters.sent += 1;
            let serial = shared.results.len() as u64;
            shared.results.push(ResultRecord {
                action: name.to_owned(),
                status: "SENT".to_owned(),
                ok: true,
                answer: "waiting for the answer".to_owned(),
                reactions: Vec::new(),
            });
            // The watch starts before the request leaves, so a fast reaction is not missed.
            shared.watch = match (&frame, is_simulator) {
                (Some(frame), false) => Some(MirrorWatch {
                    result_serial: serial,
                    sent_at: Instant::now(),
                    before: view::discrete_texts(frame),
                    changes: 0,
                }),
                _ => None,
            };
            serial
        };

        let started = Instant::now();
        let outcome = trigger_game_action(&link, name, None).await;
        let answer_ms = started.elapsed().as_millis();

        let simulator_calls = lock(&self.session)
            .as_ref()
            .and_then(|session| session.simulator.as_ref())
            .map(|mock| mock.counters().trigger_calls.len() as u32);

        let mut shared = lock(&self.shared);
        if let Some(calls) = simulator_calls {
            shared.counters.simulator = calls;
        }
        let (status, ok) = match &outcome {
            Ok(status) => (status_name(*status), *status == TriggerGameActionStatus::Ok),
            Err(_) => ("FAILED TO SEND".to_owned(), false),
        };
        let mut detail = format!("answer after {answer_ms} ms · sent by {how}");
        match &outcome {
            Ok(_) if ok => {
                shared.counters.ok += 1;
                shared.log(format!("answer {status} after {answer_ms} ms"), "ok");
            }
            Ok(_) => {
                shared.counters.refused += 1;
                shared.log(
                    format!("answer {status} after {answer_ms} ms: {}", status_hint(&status)),
                    "warn",
                );
                detail = format!("{} · {detail}", status_hint(&status));
            }
            Err(error) => {
                shared.counters.refused += 1;
                shared.log(format!("request failed after {answer_ms} ms: {error}"), "warn");
                detail = error.to_string();
            }
        }
        if let Some(calls) = simulator_calls {
            detail = format!("{detail} · simulator received {calls} in total, its data does not react");
        }
        if !ok {
            // Nothing to wait for: the game did not run the action.
            if shared.watch.as_ref().is_some_and(|watch| watch.result_serial == serial) {
                shared.watch = None;
            }
        }

        // A reaction seen while the answer was on its way stays in `reactions`.
        let result = &mut shared.results[serial as usize];
        result.status = status;
        result.ok = ok;
        result.answer = detail;
        Ok(result.view())
    }

    /// Starts recording the data stream to a new file in `dir`. Returns the file path.
    pub fn start_recording(&self, dir: &Path) -> Result<PathBuf, String> {
        let mut shared = lock(&self.shared);
        if shared.recording.is_some() {
            return Err("already recording".to_owned());
        }
        let name = format!(
            "glassorb-capture-{}.sctcap",
            chrono::Local::now().format("%Y%m%d-%H%M%S")
        );
        let path = dir.join(name);
        let file = File::create(&path).map_err(|error| {
            let message = format!("recording not started, {} cannot be written: {error}", path.display());
            shared.log(message.clone(), "warn");
            message
        })?;
        shared.recording = Some(Recording { out: BufWriter::new(file), path: path.clone() });
        shared.capture = CaptureView {
            recording: true,
            frames: 0,
            bytes: 0,
            file: Some(path.display().to_string()),
        };
        shared.log(format!("recording started: {}", path.display()), "");
        Ok(path)
    }

    /// Stops the recording and closes the file.
    pub fn stop_recording(&self) {
        lock(&self.shared).stop_recording("recording stopped");
    }

    pub fn is_recording(&self) -> bool {
        lock(&self.shared).recording.is_some()
    }

    /// The state for the panel.
    pub fn snapshot(&self) -> Snapshot {
        let (active, frame, simulator_calls) = {
            let session = lock(&self.session);
            match session.as_ref() {
                Some(session) => (
                    true,
                    session.receivers.frames.borrow().clone(),
                    session
                        .simulator
                        .as_ref()
                        .map(|mock| mock.counters().trigger_calls.len() as u32),
                ),
                None => (false, None, None),
            }
        };

        let mut shared = lock(&self.shared);
        let now = Instant::now();
        shared.expire_watch(now);
        if let Some(calls) = simulator_calls {
            shared.counters.simulator = calls;
        }
        let (status, detail) = shared.status_view(active);
        Snapshot {
            active,
            status,
            detail,
            frames: shared.frames,
            rate: shared.rate(now),
            repeats: shared.repeats,
            longest_pause_ms: shared.longest_pause.map(|pause| pause.as_millis() as u64),
            sequence: shared.last_sequence,
            connected_ms: shared
                .connected_since
                .map(|since| now.duration_since(since).as_millis() as u64),
            drops: shared.drops,
            values: view::values(frame.as_ref()),
            lamps: view::lamps(frame.as_ref()),
            action_count: shared.actions_known.then_some(shared.actions.len()),
            actions_revision: shared.actions_revision,
            counters: shared.counters,
            last_result: shared.results.last().map(ResultRecord::view),
            capture: shared.capture.clone(),
            log: shared.log.iter().rev().take(LOG_SHOWN).cloned().collect(),
        }
    }

    /// A plain-text report of the test: numbers, every action result, the game's action list and
    /// the whole log. It never contains the passphrase or the player's name.
    pub fn report(&self, build: &str) -> String {
        let snapshot = self.snapshot();
        let shared = lock(&self.shared);
        let mut out = String::new();
        let mut line = |text: String| {
            out.push_str(&text);
            out.push_str("\r\n");
        };
        line("GlassOrb Telemetry Test - report (technical test 2)".to_owned());
        line(format!("Build: {build}"));
        line(format!("Written: {}", chrono::Local::now().format("%Y-%m-%d %H:%M:%S")));
        line(String::new());
        line("CONNECTION".to_owned());
        line(format!("  Target: {}", if shared.label.is_empty() { "-" } else { &shared.label }));
        line(format!("  Status: {} {}", snapshot.status, snapshot.detail));
        line(format!("  Frames received: {}", snapshot.frames));
        line(format!(
            "  Rate: {}",
            snapshot.rate.map_or_else(|| "-".to_owned(), |rate| format!("{rate:.1} Hz"))
        ));
        line(format!(
            "  Longest pause between two frames: {}",
            snapshot.longest_pause_ms.map_or_else(|| "-".to_owned(), |ms| format!("{ms} ms"))
        ));
        line(format!("  Repeated frames (same frame number again): {}", snapshot.repeats));
        line(format!(
            "  Last frame number: {}",
            snapshot.sequence.map_or_else(|| "-".to_owned(), |sequence| sequence.to_string())
        ));
        line(format!("  Connection lost: {}", snapshot.drops));
        line(String::new());
        line("LIVE DATA (LAST FRAME RECEIVED)".to_owned());
        for value in view::values(shared.last_frame.as_ref()) {
            line(format!("  {:<14} {}", value.label, value.text));
        }
        line(format!(
            "  Lamps          {}",
            view::lamps(shared.last_frame.as_ref())
                .iter()
                .map(|lamp| format!("{}={}", lamp.label, if lamp.state.is_empty() { "-" } else { lamp.state }))
                .collect::<Vec<_>>()
                .join(" ")
        ));
        line(String::new());
        line("ACTIONS SENT".to_owned());
        line(format!(
            "  Sent {} · OK {} · not OK {} · simulator received {}",
            shared.counters.sent, shared.counters.ok, shared.counters.refused, shared.counters.simulator
        ));
        for (index, result) in shared.results.iter().map(ResultRecord::view).enumerate() {
            line(format!("  {:>3}. {} -> {} ({})", index + 1, result.action, result.status, result.detail));
        }
        line(String::new());
        line(format!("ACTIONS OFFERED BY THE GAME ({})", shared.reported_actions.len()));
        for action in &shared.reported_actions {
            line(format!(
                "  {:<44} {}{}",
                action.name,
                action.category,
                if action.holdable { " · holdable" } else { "" }
            ));
        }
        line(String::new());
        line("RECORDING".to_owned());
        line(format!(
            "  {} · {} frames · {}",
            if shared.capture.recording { "running" } else { "not running" },
            shared.capture.frames,
            shared.capture.file.as_deref().unwrap_or("no file")
        ));
        line(String::new());
        line("LOG".to_owned());
        for entry in &shared.log {
            line(format!("  {} {}{}", entry.time, if entry.kind == "warn" { "! " } else { "" }, entry.text));
        }
        out
    }
}

/// Follows the SDK's channels and keeps the counters. It only reads; it has no way to send.
async fn pump(mut receivers: stream::Receivers, shared: Arc<Mutex<Shared>>) {
    loop {
        tokio::select! {
            changed = receivers.frames.changed() => {
                if changed.is_err() { break; }
                let frame = receivers.frames.borrow_and_update().clone();
                let mut shared = lock(&shared);
                match frame {
                    Some(frame) => shared.on_frame(&frame, Instant::now()),
                    // The session ended: the time until the next one is not a pause in the stream.
                    None => {
                        shared.last_sequence = None;
                        shared.last_arrival = None;
                    }
                }
            }
            changed = receivers.status.changed() => {
                if changed.is_err() { break; }
                let status = receivers.status.borrow_and_update().clone();
                lock(&shared).on_status(status);
            }
            changed = receivers.actions.changed() => {
                if changed.is_err() { break; }
                let actions = receivers.actions.borrow_and_update().clone();
                lock(&shared).set_actions(actions.as_deref());
            }
        }
    }
}

impl Shared {
    fn log(&mut self, text: impl Into<String>, kind: &'static str) {
        self.log.push(LogEntry {
            time: chrono::Local::now().format("%H:%M:%S%.3f").to_string(),
            text: text.into(),
            kind,
        });
    }

    fn reset_for_connect(&mut self, label: &str) {
        self.label = label.to_owned();
        self.last_frame = None;
        self.reported_actions.clear();
        self.status = Some(ConnectionStatus::Connecting);
        self.last_logged_error = None;
        self.was_connected = false;
        self.frames = 0;
        self.repeats = 0;
        self.last_sequence = None;
        self.last_arrival = None;
        self.longest_pause = None;
        self.arrivals.clear();
        self.connected_since = None;
        self.drops = 0;
    }

    fn status_view(&self, active: bool) -> (&'static str, String) {
        if !active {
            return ("idle", String::new());
        }
        match &self.status {
            None => ("idle", String::new()),
            Some(ConnectionStatus::Connecting) => ("connecting", self.label.clone()),
            Some(ConnectionStatus::Connected | ConnectionStatus::Stale) => ("connected", self.label.clone()),
            Some(ConnectionStatus::Unauthenticated) => (
                "unauthenticated",
                "Disconnect, copy the passphrase from the game options again, connect.".to_owned(),
            ),
            Some(ConnectionStatus::Disconnected { last_error }) => (
                "disconnected",
                match last_error {
                    Some(error) => format!("{} · trying again", plain_error(error)),
                    None => "the stream ended · trying again".to_owned(),
                },
            ),
        }
    }

    fn on_status(&mut self, status: ConnectionStatus) {
        match &status {
            ConnectionStatus::Connecting | ConnectionStatus::Stale => {}
            ConnectionStatus::Connected => {
                self.was_connected = true;
                self.connected_since = Some(Instant::now());
                self.last_logged_error = None;
                let label = self.label.clone();
                self.log(format!("connected to {label}"), "ok");
            }
            ConnectionStatus::Unauthenticated => {
                self.rejected = true;
                self.connected_since = None;
                self.log("the game refused the passphrase", "warn");
            }
            ConnectionStatus::Disconnected { last_error } => {
                let reason = last_error
                    .as_deref()
                    .map_or_else(|| "the stream ended".to_owned(), plain_error);
                if self.was_connected {
                    self.was_connected = false;
                    self.drops += 1;
                    self.connected_since = None;
                    self.arrivals.clear();
                    self.watch = None;
                    self.last_logged_error = Some(reason.clone());
                    self.log(format!("connection lost: {reason}; trying again"), "warn");
                } else if self.last_logged_error.as_deref() != Some(reason.as_str()) {
                    // The task retries for as long as it runs; say the same thing only once.
                    self.last_logged_error = Some(reason.clone());
                    self.log(format!("no connection: {reason}; trying again"), "warn");
                }
            }
        }
        self.status = Some(status);
    }

    fn set_actions(&mut self, actions: Option<&[TriggerableAction]>) {
        let known = actions.is_some();
        let list: Vec<ActionInfo> = actions
            .unwrap_or_default()
            .iter()
            .map(|action| ActionInfo {
                name: action.action_name.clone(),
                category: action.category.clone(),
                holdable: action.holdable,
            })
            .collect();
        if known == self.actions_known && list == self.actions {
            return;
        }
        if known {
            let text = match list.len() {
                0 => "the game offers no actions. Is \"Game Telemetry Actions\" switched on in the game options?".to_owned(),
                count => format!("the game offers {count} actions"),
            };
            self.log(text, if list.is_empty() { "warn" } else { "" });
        }
        if known {
            self.reported_actions.clone_from(&list);
        }
        self.actions = list;
        self.actions_known = known;
        self.actions_revision += 1;
    }

    fn on_frame(&mut self, frame: &TelemetryStreamResponse, now: Instant) {
        self.frames += 1;

        // The game's sequence number is not a frame count: against the live game it advances by
        // about 3 to 4 per frame and stands still while the game hangs. So it cannot tell
        // whether a frame is missing; it only shows when the same state was sent again.
        if let Some(header) = frame.header.as_ref() {
            if self.last_sequence == Some(header.sequence) {
                self.repeats += 1;
            }
            self.last_sequence = Some(header.sequence);
        }

        if let Some(previous) = self.last_arrival {
            let pause = now.saturating_duration_since(previous);
            if self.longest_pause.is_none_or(|longest| pause > longest) {
                self.longest_pause = Some(pause);
            }
        }
        self.last_arrival = Some(now);

        self.arrivals.push_back(now);
        while self
            .arrivals
            .front()
            .is_some_and(|first| now.duration_since(*first) > RATE_WINDOW)
        {
            self.arrivals.pop_front();
        }

        self.record(frame);
        self.check_watch(frame, now);
        self.last_frame = Some(frame.clone());
    }

    fn rate(&self, now: Instant) -> Option<f64> {
        let first = *self.arrivals.front()?;
        let last = *self.arrivals.back()?;
        // No frame for a while means the stream stands still, whatever the old frames say.
        if self.arrivals.len() < 2 || now.duration_since(last) > RATE_WINDOW {
            return None;
        }
        let span = last.duration_since(first).as_secs_f64();
        (span > 0.0).then(|| (self.arrivals.len() - 1) as f64 / span)
    }

    fn record(&mut self, frame: &TelemetryStreamResponse) {
        let Some(recording) = self.recording.as_mut() else {
            return;
        };
        let frame = without_player_data(frame);
        let before = self.capture.bytes;
        let mut counted = CountingWriter { inner: &mut recording.out, written: 0 };
        let outcome = capture::write_frame(&mut counted, &frame);
        self.capture.bytes = before + counted.written;
        match outcome {
            Ok(()) => {
                self.capture.frames += 1;
                if self.capture.frames >= CAPTURE_MAX_FRAMES {
                    self.stop_recording("recording stopped by itself after 30 minutes");
                }
            }
            Err(error) => {
                self.log(format!("recording stopped, the file cannot be written: {error}"), "warn");
                self.recording = None;
                self.capture.recording = false;
            }
        }
    }

    fn stop_recording(&mut self, why: &str) {
        let Some(mut recording) = self.recording.take() else {
            return;
        };
        self.capture.recording = false;
        let frames = self.capture.frames;
        match recording.out.flush() {
            Ok(()) => self.log(format!("{why}: {frames} frames in {}", recording.path.display()), ""),
            Err(error) => self.log(format!("{why}, but the end of the file was not written: {error}"), "warn"),
        }
    }

    fn check_watch(&mut self, frame: &TelemetryStreamResponse, now: Instant) {
        let Some(watch) = self.watch.as_mut() else {
            return;
        };
        if now.duration_since(watch.sent_at) > MIRROR_WINDOW {
            return; // `expire_watch` writes the summary.
        }
        let after = view::discrete_texts(frame);
        let elapsed = now.duration_since(watch.sent_at).as_millis();
        let mut seen = Vec::new();
        for ((def, old), (_, new)) in watch.before.iter().zip(&after) {
            if old != new {
                seen.push(format!("{} {old} → {new} after {elapsed} ms", view::long_label(def)));
            }
        }
        if seen.is_empty() {
            return;
        }
        watch.changes += seen.len() as u32;
        watch.before = after;
        let serial = watch.result_serial as usize;
        for text in seen {
            if let Some(result) = self.results.get_mut(serial) {
                result.reactions.push(text.clone());
            }
            self.log(format!("data changed: {text}"), "ok");
        }
    }

    fn expire_watch(&mut self, now: Instant) {
        let expired = self
            .watch
            .as_ref()
            .is_some_and(|watch| now.duration_since(watch.sent_at) > MIRROR_WINDOW);
        if !expired {
            return;
        }
        let Some(watch) = self.watch.take() else {
            return;
        };
        if watch.changes == 0 {
            let seconds = MIRROR_WINDOW.as_secs();
            let text = format!("no on/off or state value changed within {seconds} s");
            if let Some(result) = self.results.get_mut(watch.result_serial as usize) {
                result.reactions.push(text.clone());
            }
            self.log(text, "");
        }
    }
}

/// Counts the bytes of one frame on their way into the file.
struct CountingWriter<'a, W: Write> {
    inner: &'a mut W,
    written: u64,
}

impl<W: Write> Write for CountingWriter<'_, W> {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        let written = self.inner.write(buf)?;
        self.written += written as u64;
        Ok(written)
    }

    fn flush(&mut self) -> std::io::Result<()> {
        self.inner.flush()
    }
}

/// A copy of the frame without the player's name and aUEC balance, for the recording.
pub fn without_player_data(frame: &TelemetryStreamResponse) -> TelemetryStreamResponse {
    let mut frame = frame.clone();
    if let Some(state) = frame.actor.as_mut().and_then(|actor| actor.state.as_mut()) {
        state.player_name.clear();
        state.uec_balance = 0;
    }
    frame
}

/// `TRIGGER_GAME_ACTION_STATUS_RATE_LIMITED` → `RATE_LIMITED`.
fn status_name(status: TriggerGameActionStatus) -> String {
    status
        .as_str_name()
        .trim_start_matches("TRIGGER_GAME_ACTION_STATUS_")
        .to_owned()
}

/// What an answer other than `OK` means, in the words of the game's interface description.
fn status_hint(status: &str) -> &'static str {
    match status {
        "UNKNOWN_ACTION" => "the game does not know this action",
        "MAP_INACTIVE" => "the action does not apply in the current situation",
        "RATE_LIMITED" => "sent again too quickly (the game allows one per 200 ms)",
        "FAILED" => "the game could not run the action",
        "HOLD_NOT_ALLOWED" => "this action cannot be held",
        "FILTERED" => "the game blocks the action right now (menu, cutscene or pilot incapacitated)",
        _ => "unexpected answer",
    }
}

/// Shortens the SDK's connection errors to what helps at the panel.
fn plain_error(error: &str) -> String {
    if error.starts_with("could not reach the game") {
        "nothing answers at this port. Is the game running and \"Game Telemetry\" switched on?".to_owned()
    } else {
        error.to_owned()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn frame_with_lights(on: bool) -> TelemetryStreamResponse {
        let mut frame = simulator::flight().remove(0);
        frame
            .vehicle
            .as_mut()
            .and_then(|vehicle| vehicle.state.as_mut())
            .expect("the invented flight has a ship")
            .lights_enabled = on;
        frame
    }

    fn shared_with_watch(before: &TelemetryStreamResponse, sent_at: Instant) -> Shared {
        let mut shared = Shared::default();
        shared.results.push(ResultRecord {
            action: "v_lights".to_owned(),
            status: "OK".to_owned(),
            ok: true,
            answer: "answer after 10 ms".to_owned(),
            reactions: Vec::new(),
        });
        shared.watch = Some(MirrorWatch {
            result_serial: 0,
            sent_at,
            before: view::discrete_texts(before),
            changes: 0,
        });
        shared
    }

    #[test]
    fn a_change_in_the_data_after_an_action_is_noted_with_its_delay() {
        let sent_at = Instant::now();
        let mut shared = shared_with_watch(&frame_with_lights(false), sent_at);

        shared.on_frame(&frame_with_lights(false), sent_at + Duration::from_millis(50));
        assert!(shared.results[0].reactions.is_empty(), "nothing changed yet");

        shared.on_frame(&frame_with_lights(true), sent_at + Duration::from_millis(100));
        let detail = shared.results[0].view().detail;
        assert!(detail.contains("OFF → ON after 100 ms"), "{detail}");

        // The same state again is not a second change.
        shared.on_frame(&frame_with_lights(true), sent_at + Duration::from_millis(150));
        assert_eq!(shared.results[0].reactions.len(), 1);
    }

    #[test]
    fn no_change_within_the_window_is_said_once() {
        let sent_at = Instant::now();
        let mut shared = shared_with_watch(&frame_with_lights(false), sent_at);
        shared.on_frame(&frame_with_lights(false), sent_at + Duration::from_millis(50));

        shared.expire_watch(sent_at + Duration::from_secs(1));
        assert!(shared.watch.is_some(), "still inside the window");

        shared.expire_watch(sent_at + MIRROR_WINDOW + Duration::from_millis(1));
        assert!(shared.watch.is_none());
        assert!(shared.results[0].view().detail.contains("no on/off or state value changed"));
    }

    #[test]
    fn repeated_frames_and_the_longest_pause_are_noted() {
        let mut shared = Shared::default();
        let frames = simulator::flight();
        let start = Instant::now();
        shared.on_frame(&frames[0], start);
        shared.on_frame(&frames[1], start + Duration::from_millis(50));
        // The live game's numbers jump by 3 or 4 per frame: that is not a missing frame.
        shared.on_frame(&frames[5], start + Duration::from_millis(100));
        // The same frame again after a long pause, as the game does after a quantum jump.
        shared.on_frame(&frames[5], start + Duration::from_millis(2100));
        assert_eq!(shared.frames, 4);
        assert_eq!(shared.repeats, 1);
        assert_eq!(shared.longest_pause, Some(Duration::from_millis(2000)));
    }
}
