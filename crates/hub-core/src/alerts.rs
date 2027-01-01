//! Alerts and feedback: what the data says that the player should know now (ideas I-001 and I-019
//! to I-022, `docs/concept/alerts.md`).
//!
//! This file only judges and describes. It shows a strip and names the sound to play; it has no
//! way to send a game action, and must never get one (Star Citizen Developer Terms, section 4: an
//! update of a display "must never trigger a gameplay action"). An alert can carry the name of a
//! control as a suggestion. Only the player's tap sends it, through [`crate::actions`].
//!
//! The rules, their words and their limits stand in `ui/src/lib/alertRules.json`, which the SETUP
//! page reads too. The player's own rules are judged in [`crate::own_rules`].

use std::collections::HashMap;
use std::sync::LazyLock;
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};

use crate::actions::ControlId;
use crate::own_rules::{self, OwnRule};
use crate::panel::PanelState;
use crate::settings::Settings;

/// `critical`: act now. `caution`: look at it. `feedback`: something worked, only heard.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Level {
    Critical,
    Caution,
    Feedback,
}

/// How a rule makes itself known.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Output {
    /// Strip, tone and speech.
    Voice,
    /// Strip and tone.
    Tone,
    /// The strip only.
    Show,
    Off,
}

impl Output {
    fn from_name(name: &str) -> Option<Self> {
        Some(match name {
            "voice" => Output::Voice,
            "tone" => Output::Tone,
            "show" => Output::Show,
            "off" => Output::Off,
            _ => return None,
        })
    }
}

/// An open alert, as the strip shows it.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Alert {
    /// One per rule and case, so the same alert keeps its place.
    pub id: String,
    pub level: Level,
    pub title: String,
    /// The values behind it, one short line.
    pub detail: String,
    /// The suggested action. It is sent only when the player taps it.
    pub action: Option<ControlId>,
    /// An alert about hits has the colour of the hits.
    pub hit: Option<HitKind>,
}

/// What a hit reached. The panel shows each in its own colour and in no other (Martin, 2026-12-28).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum HitKind {
    /// The shields took it: blue.
    Shield,
    /// The shields are down: yellow.
    Down,
    /// The hull lost health: red.
    Hull,
}

/// One hit, for a short flash on the panel.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Hit {
    /// Counts up, so every window and tablet flashes once.
    pub seq: u64,
    pub kind: HitKind,
    /// The shield face that lost charge, in the game's order; `None` when it is not known.
    pub face: Option<usize>,
}

/// Something to hear: a tone, then the clips one after the other.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Sound {
    /// Counts up, so every window and tablet plays a sound once.
    pub seq: u64,
    pub tone: String,
    pub clips: Vec<String>,
    /// Sets how it is spoken: calm feedback, a firm caution, an urgent critical alert. A critical one
    /// interrupts any other sound.
    pub level: Level,
}

/// The shortest time between two flashes: fewer than three a second.
const HIT_PAUSE: Duration = Duration::from_millis(400);
/// After a hit on the hull, a lesser one does not take the flash away.
const HULL_FIRST: Duration = Duration::from_millis(1000);
/// Less than this share of the shields is none.
const SHIELDS_DOWN: f32 = 0.005;
/// A sound or a hit stays in the state this long, for the windows to pick it up.
const SOUND_SHOWN: Duration = Duration::from_millis(1500);
/// A caution folds away after this time: it was seen or it is no news any more.
const CAUTION_SHOWN: Duration = Duration::from_secs(30);
/// How long the strip of an interdiction stays.
const JUMP_SHOWN: Duration = Duration::from_secs(20);
/// Sounds that had to wait and are older than this are dropped.
const CAUTION_WAITS: Duration = Duration::from_secs(4);
const FEEDBACK_WAITS: Duration = Duration::from_millis(1500);

const fn ms(millis: u64) -> Duration {
    Duration::from_millis(millis)
}

// ---------------------------------------------------------------- the rule file

#[derive(Debug, Deserialize)]
struct Limit {
    id: String,
    min: f64,
    max: f64,
    start: f64,
}

#[derive(Debug, Deserialize)]
struct RuleInfo {
    id: String,
    level: Level,
    output: Output,
    /// One entry per case, in the order the rule below names them.
    says: Vec<Vec<String>>,
    #[serde(default)]
    limits: Vec<Limit>,
}

static RULES: LazyLock<Vec<RuleInfo>> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../../../ui/src/lib/alertRules.json")).expect("the rule file is valid")
});

/// The player's choices for the alerts, taken from the settings.
#[derive(Clone, Debug, Default)]
pub struct AlertConfig {
    outputs: HashMap<String, Output>,
    limits: HashMap<String, f64>,
    own: Vec<OwnRule>,
}

impl AlertConfig {
    /// Unknown rules, outputs and limits (a settings file of a newer version) are passed over.
    #[must_use]
    pub fn new(settings: &Settings) -> Self {
        Self {
            outputs: settings
                .alert_outputs
                .iter()
                .filter_map(|(id, name)| Some((id.clone(), Output::from_name(name)?)))
                .collect(),
            limits: settings.alert_limits.iter().map(|(id, value)| (id.clone(), *value)).collect(),
            own: settings.own_alerts.iter().filter_map(OwnRule::read).collect(),
        }
    }

    fn output(&self, rule: &RuleInfo) -> Output {
        self.outputs.get(&rule.id).copied().unwrap_or(rule.output)
    }

    fn limit(&self, id: &str) -> f32 {
        let limit = RULES.iter().flat_map(|rule| &rule.limits).find(|limit| limit.id == id);
        let limit = limit.expect("the rule file has every limit the rules use");
        let value = self.limits.get(id).copied().filter(|v| v.is_finite()).unwrap_or(limit.start);
        #[allow(clippy::cast_possible_truncation)]
        {
            value.clamp(limit.min, limit.max) as f32
        }
    }
}

// ---------------------------------------------------------------- one frame

/// When a critical alert is heard again while it lasts.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Repeat {
    Never,
    /// Seconds count here: at the same pace.
    Every(Duration),
    /// The pause doubles each time. The danger may last for minutes.
    Slower(Duration),
}

/// One alert that is due in this frame, or the reason why it is not.
#[derive(Clone, Debug)]
pub(crate) struct Case {
    pub id: String,
    pub level: Level,
    pub output: Output,
    pub now: bool,
    /// The cause must hold this long.
    pub hold: Duration,
    /// The cause must be gone this long before the strip closes.
    pub release: Duration,
    /// The cause must be gone this long before the rule may speak up again.
    pub quiet: Duration,
    /// The shortest time from one start to the next.
    pub again: Duration,
    pub repeat: Repeat,
    pub tone: String,
    pub clips: Vec<String>,
    pub title: String,
    pub detail: String,
    pub action: Option<ControlId>,
    pub hit: Option<HitKind>,
}

/// What the rules need to know from the frames before.
#[derive(Clone, Debug, Default)]
struct Memory {
    /// There was a frame before: only then is a state news.
    seen: bool,
    ship: bool,
    gear: Option<&'static str>,
    traveling: bool,
    /// The time and the distance left when the game last named them during the jump.
    jump_left: Option<(f32, f64)>,
    /// When the ship was pulled out of a jump, and the time left then.
    pulled_out: Option<(Instant, f32)>,
    ready: bool,
    armistice: Option<bool>,
    crime: Option<u32>,
    last_fight: Option<Instant>,
    /// The shields were full since they were switched on; below half, their return is worth a word.
    shields_full: bool,
    shields_gone: bool,
    shields_were_low: bool,
    hull: Vec<(Instant, f32)>,
    prox: bool,
    /// When the PROX lamp turned red, while it is and the radar works.
    prox_red: Option<Instant>,
}

/// The state of one alert over time.
#[derive(Clone, Copy, Debug, Default)]
struct Track {
    since: Option<Instant>,
    gone: Option<Instant>,
    /// When it started, while its cause lasts.
    on: Option<Instant>,
    /// Closed by the player, or folded away.
    closed: bool,
    last_start: Option<Instant>,
    said: Option<Instant>,
    times: u32,
}

/// A sound that waits for its turn.
#[derive(Clone, Debug)]
struct Waiting {
    /// The smaller, the more important.
    rank: usize,
    /// `None` for feedback, which has no alert.
    alert: Option<String>,
    until: Instant,
    tone: String,
    clips: Vec<String>,
    level: Level,
}

/// Follows the panel state frame by frame and says which alerts are open and what is to be heard.
#[derive(Debug, Default)]
pub struct AlertWatch {
    config: AlertConfig,
    memory: Memory,
    tracks: HashMap<String, Track>,
    open: Vec<Alert>,
    waiting: Vec<Waiting>,
    /// The rank of the sound that plays now, and when it is over.
    playing: Option<(usize, Instant)>,
    sound: Option<(Sound, Instant)>,
    hit: Option<(Hit, Instant)>,
    /// The state of the frame before, for the hits: lamp, shield faces, hull.
    struck: Option<(bool, Vec<f32>, f32)>,
    seq: u64,
}

impl AlertWatch {
    /// New settings apply from the next frame on.
    pub fn configure(&mut self, config: AlertConfig) {
        self.config = config;
    }

    /// Forgets everything seen: the connection was lost, or another source starts.
    pub fn reset(&mut self) {
        let config = std::mem::take(&mut self.config);
        *self = Self { config, seq: self.seq, ..Self::default() };
    }

    /// The open alerts, the most important first.
    #[must_use]
    pub fn open(&self) -> &[Alert] {
        &self.open
    }

    /// The sound to play, for a short while after it is due.
    #[must_use]
    pub fn sound(&self, now: Instant) -> Option<&Sound> {
        self.sound.as_ref().filter(|(_, at)| now.saturating_duration_since(*at) < SOUND_SHOWN).map(|(sound, _)| sound)
    }

    /// The last hit, for a short while.
    #[must_use]
    pub fn hit(&self, now: Instant) -> Option<Hit> {
        self.hit.filter(|(_, at)| now.saturating_duration_since(*at) < SOUND_SHOWN).map(|(hit, _)| hit)
    }

    /// DISMISS: closes the alert until its cause is gone once.
    pub fn dismiss(&mut self, id: &str) {
        if let Some(track) = self.tracks.get_mut(id) {
            track.closed = track.on.is_some();
        }
        self.open.retain(|alert| alert.id != id);
        self.waiting.retain(|waiting| waiting.alert.as_deref() != Some(id));
    }

    /// Takes in the state of the next frame, which arrived at `now`. `flies` is false in a vehicle
    /// that stays on the ground or the water.
    pub fn observe(&mut self, panel: &PanelState, flies: bool, now: Instant) {
        let (mut cases, events) = self.judge(panel, flies, now);
        cases.extend(own_rules::cases(&self.config.own, panel));

        self.open.clear();
        for (rank, case) in cases.iter().enumerate() {
            if case.output == Output::Off {
                self.tracks.remove(&case.id);
                continue;
            }
            self.follow(case, rank, now);
        }
        // Rules that no longer exist, for example a deleted one of the player.
        self.tracks.retain(|id, _| cases.iter().any(|case| case.id == *id));
        self.open.sort_by_key(|alert| alert.level);

        for (rule, clips) in events {
            let output = self.config.output(rule);
            if matches!(output, Output::Voice | Output::Tone) {
                self.waiting.push(Waiting {
                    rank: usize::MAX,
                    alert: None,
                    until: now + FEEDBACK_WAITS,
                    tone: "feedback".to_owned(),
                    clips: if output == Output::Voice { clips.clone() } else { Vec::new() },
                    level: Level::Feedback,
                });
            }
        }
        self.speak(now);
        self.strike(panel, now);
    }

    /// Finds the hits. The HIT lamp flashes for one to three seconds after a hit, longer under fire;
    /// each further loss of a shield face while it does is another hit. A shield that empties without
    /// the lamp was switched off (NAV mode). The hull loses health with or without the lamp.
    fn strike(&mut self, panel: &PanelState, now: Instant) {
        let Some(hull) = panel.hull.filter(|_| panel.ship.is_some()) else {
            self.struck = None;
            return;
        };
        let lamp = panel.lamps.iter().any(|lamp| lamp.code == "HIT" && lamp.level == "major");
        let faces = &panel.shields.faces;
        let Some((lamp_before, faces_before, hull_before)) = self.struck.replace((lamp, faces.clone(), hull)) else {
            return;
        };
        let up = panel.shields.powered && panel.shields.level.is_some_and(|level| level >= SHIELDS_DOWN);
        let face = (0..faces.len().min(faces_before.len()))
            .filter(|_| up && faces.len() == faces_before.len())
            .map(|index| (index, faces_before[index] - faces[index]))
            .filter(|(_, lost)| *lost > 0.004)
            .max_by(|a, b| a.1.total_cmp(&b.1))
            .map(|(index, _)| index);
        let kind = match () {
            () if hull < hull_before - 0.0005 => HitKind::Hull,
            () if lamp && (!lamp_before || face.is_some()) => if up { HitKind::Shield } else { HitKind::Down },
            () => return,
        };
        if self.config.output(info("fire")) == Output::Off {
            return;
        }
        if let Some((last, at)) = &self.hit {
            let time = now.saturating_duration_since(*at);
            let worse = kind == HitKind::Hull && last.kind != HitKind::Hull;
            if (time < HIT_PAUSE && !worse) || (time < HULL_FIRST && last.kind == HitKind::Hull && kind != HitKind::Hull) {
                return;
            }
        }
        self.seq += 1;
        self.hit = Some((Hit { seq: self.seq, kind, face: if kind == HitKind::Shield { face } else { None } }, now));
    }

    fn follow(&mut self, case: &Case, rank: usize, now: Instant) {
        let track = self.tracks.entry(case.id.clone()).or_default();
        let past = |at: Option<Instant>| at.map(|at| now.saturating_duration_since(at));
        if case.now {
            track.gone = None;
            let since = *track.since.get_or_insert(now);
            let rested = past(track.last_start).is_none_or(|time| time >= case.again);
            if track.on.is_none() && now.saturating_duration_since(since) >= case.hold && rested {
                *track = Track { since: track.since, on: Some(now), last_start: Some(now), ..Track::default() };
            }
        } else {
            track.since = None;
            if track.on.is_some() {
                let gone = now.saturating_duration_since(*track.gone.get_or_insert(now));
                if gone >= case.release {
                    // The strip closes, the rule stays quiet for a while longer.
                    track.closed = true;
                }
                if gone >= case.release.max(case.quiet) {
                    track.on = None;
                }
            }
        }

        let Some(start) = track.on else { return };
        if case.level == Level::Caution && now.saturating_duration_since(start) >= CAUTION_SHOWN {
            track.closed = true;
        }
        if track.closed {
            return;
        }
        if case.level != Level::Feedback {
            self.open.push(Alert {
                id: case.id.clone(),
                level: case.level,
                title: case.title.clone(),
                detail: case.detail.clone(),
                action: case.action,
                hit: case.hit,
            });
        }

        let due = match (past(track.said), case.repeat) {
            (None, _) => true,
            // Only while the danger is there, not while the strip lingers.
            (Some(_), _) if !case.now => false,
            (Some(_), Repeat::Never) => false,
            (Some(time), Repeat::Every(pause)) => time >= pause,
            (Some(time), Repeat::Slower(pause)) => time >= pause * 2u32.saturating_pow(track.times.saturating_sub(1).min(8)),
        };
        if !due || !matches!(case.output, Output::Voice | Output::Tone) {
            return;
        }
        track.said = Some(now);
        track.times += 1;
        self.waiting.retain(|waiting| waiting.alert.as_deref() != Some(&case.id));
        self.waiting.push(Waiting {
            // Critical, caution and feedback of the player's rules rank behind the built-in ones.
            rank: rank + 1000 * case.level as usize,
            alert: Some(case.id.clone()),
            until: now + if case.level == Level::Caution { CAUTION_WAITS } else { CAUTION_SHOWN },
            tone: case.tone.clone(),
            clips: if case.output == Output::Voice { case.clips.clone() } else { Vec::new() },
            level: case.level,
        });
    }

    /// One sound at a time: the most important first; an urgent one interrupts a lesser one.
    fn speak(&mut self, now: Instant) {
        let (open, tracks) = (&self.open, &self.tracks);
        self.waiting.retain(|waiting| {
            now <= waiting.until
                && waiting.alert.as_ref().is_none_or(|id| {
                    open.iter().any(|alert| alert.id == *id) || tracks.get(id).is_some_and(|t| t.on.is_some() && !t.closed)
                })
        });
        let Some(next) = (0..self.waiting.len()).min_by_key(|index| self.waiting[*index].rank) else {
            return;
        };
        if let Some((rank, over)) = self.playing {
            let interrupts = self.waiting[next].level == Level::Critical && self.waiting[next].rank < rank;
            if now < over && !interrupts {
                return;
            }
        }
        let next = self.waiting.swap_remove(next);
        self.playing = Some((next.rank, now + length(&next)));
        self.seq += 1;
        self.sound = Some((Sound { seq: self.seq, tone: next.tone, clips: next.clips, level: next.level }, now));
    }

    /// The built-in rules: the alerts, each true or not, and the feedback that is due now.
    #[allow(clippy::too_many_lines)]
    fn judge(&mut self, panel: &PanelState, flies: bool, now: Instant) -> (Vec<Case>, Vec<(&'static RuleInfo, &'static Vec<String>)>) {
        let mut events = Vec::new();
        let mut cases = Cases { config: &self.config, list: Vec::new() };
        let m = &mut self.memory;
        let limit = |id| cases.config.limit(id);
        let share = |id| limit(id) / 100.0;
        let within = |at: Option<Instant>, secs: f32| at.is_some_and(|at| now.saturating_duration_since(at).as_secs_f32() < secs);

        let flight = &panel.flight;
        let ship = panel.ship.is_some();
        if !ship || !m.ship {
            // Another ship, or none: nothing of the old one counts.
            *m = Memory { ship, armistice: m.armistice, crime: m.crime, ..Memory::default() };
        }
        let speed = flight.speed.unwrap_or(0.0);
        let quantum = panel.quantum.state;
        let traveling = quantum == Some("TRAVELING");
        let lamp = |code: &str| panel.lamps.iter().any(|lamp| lamp.code == code && lamp.level == "major");
        let gear = panel.controls.gear.as_ref().map(|gear| gear.text);
        let on = |control: &Option<crate::panel::Control>| control.as_ref().is_some_and(|control| control.on);

        // ---- the ship is about to be lost: before everything else, so that EJECT is always in
        // reach (Martin, 2027-01-01)
        let hull = panel.hull.unwrap_or(1.0);
        cases.add("hull", "", 0, ship && hull > 0.0 && hull < share("hull"), [ms(1000), ms(3000), ms(0), ms(0)], Repeat::Slower(ms(8000)), "HULL CRITICAL", format!("Ship health {}", percent(hull)), Some(ControlId::Eject));

        // ---- towards the ground
        let sink = -flight.vertical_speed.unwrap_or(0.0);
        let ground = flight.radar_altitude.filter(|_| flies && !traveling && flight.landed != Some(true));
        // The braking that stops the ship right above the ground, and the time until it is there.
        let braking = ground.filter(|_| sink > 0.0).map_or(0.0, |height| sink * sink / (2.0 * height.max(1.0)));
        let left = ground.filter(|_| sink > 1.0).map_or(f32::MAX, |height| height / sink);
        let (last, early) = (limit("collision"), limit("collisionWarning"));
        // The braking limits belong to the times the rules start with and move with them.
        let fast = speed > limit("collisionGroundSpeed");
        // Slower than that is hovering down to a pad (recorded in a hangar: up to 20 m/s, set down
        // unharmed). Gear down means landing: then only braking counts that a ship hardly manages.
        let falling = fast && if gear == Some("DOWN") { braking > 16.0 * 2.5 / last } else { braking > 8.0 * 2.5 / last || (left < last && sink > 10.0) };
        let sinking = fast && !falling && gear != Some("DOWN") && (braking > 4.0 * 6.0 / early || (left < early && sink > 15.0));
        let to_ground = format!("{left:.1} s to the ground · {:.0} m", ground.unwrap_or(0.0));
        cases.add("collision", "ground", 0, falling, [ms(300), ms(2000), ms(0), ms(0)], Repeat::Every(ms(3500)), "COLLISION ALERT", to_ground.clone(), None);

        // In space nothing tells the distance to an object: only the PROX lamp turning red. Red for
        // longer it says nothing (6 minutes in the recorded fight, from the moment the radar failed).
        let prox = lamp("PROX");
        if !prox || lamp("RADR") {
            m.prox_red = None;
        } else if !m.prox {
            m.prox_red = Some(now);
        }
        m.prox = prox;
        let in_space = flies && flight.altitude.is_none() && ground.is_none() && !traveling;
        let ahead = in_space && within(m.prox_red, PROX_NEWS_SECS) && speed > limit("collisionSpeed") && gear != Some("DOWN");
        // No suggested action: there is no time for a tap, only turning away helps (Martin, 2026-12-29).
        cases.add("collision", "space", 0, ahead, [ms(200), ms(2000), ms(0), ms(10_000)], Repeat::Every(ms(3500)), "COLLISION ALERT", format!("Something is close · {speed:.0} m/s"), None);
        // The lamp turns yellow about two seconds before it turns red (recorded passes, 100 m/s).
        let nears = panel.lamps.iter().any(|lamp| lamp.code == "PROX" && lamp.level == "minor");
        let nears = nears && in_space && speed > limit("collisionWarningSpeed") && gear != Some("DOWN") && !lamp("RADR");

        // ---- the fight
        let hit = lamp("HIT");
        let missile = lamp("MISL");
        let fight_over = limit("fire");
        let in_fight = within(m.last_fight, fight_over);
        if hit || missile {
            m.last_fight = Some(now);
        }
        let left_over = [(panel.defence.decoy, "decoy"), (panel.defence.noise, "noise")]
            .into_iter()
            .filter_map(|(count, name)| Some(format!(" · {} {name}", count?)))
            .collect::<String>();
        cases.add("missile", "", 0, missile, [ms(100), ms(1500), ms(0), ms(0)], Repeat::Every(ms(5000)), "MISSILE", format!("Launch countermeasures{left_over}"), None);

        let powered = panel.shields.powered;
        let level = panel.shields.level.unwrap_or(0.0);
        let nav = flight.master_mode == Some("NAV");
        let down = level < SHIELDS_DOWN;
        m.shields_full = powered && (m.shields_full || level > 0.95);
        // Shields that load again after they were down are low, but that is good news.
        m.shields_gone = m.shields_full && level < 0.95 && (m.shields_gone || down);
        let falling_shields = m.shields_full && flight.master_mode == Some("SCM");
        cases.add(
            "shields", "off", 1, hit && !powered && panel.controls.shields.is_some(), [ms(200), ms(6000), ms(0), ms(0)], Repeat::Slower(ms(8000)), "SHIELDS OFFLINE",
            if nav { "You take hits in NAV mode" } else { "You take hits, the shields have no power" }.to_owned(),
            Some(if nav { ControlId::ScmMode } else { ControlId::ShieldsOn }),
        );
        cases.add("shields", "down", 1, falling_shields && down, [ms(200), ms(3000), ms(0), ms(0)], Repeat::Slower(ms(8000)), "SHIELDS DOWN", "The next hit reaches the hull".to_owned(), None);
        cases.add("shields", "low", 0, falling_shields && !m.shields_gone && level < share("shields"), [ms(300), ms(1500), ms(0), ms(0)], Repeat::Slower(ms(8000)), "SHIELDS LOW", format!("Shields {}", percent(level)), None);

        // ---- pulled out of a jump
        if traveling {
            m.pulled_out = None;
            if let (Some(time), Some(way)) = (panel.quantum.eta_seconds, panel.quantum.distance_m) {
                m.jump_left = Some((time, way));
            }
        } else if m.traveling {
            let early = m.jump_left.take().filter(|(time, way)| *time > JUMP_CUT_SECS && *way > JUMP_CUT_METRES);
            if early.is_none() {
                events.push(event("arrival", 0));
            }
            // Ending a jump on purpose is switching to SCM: the mode changes 0.04 to 0.2 s before the
            // jump ends (recorded twice, 2026-12-28). A jump that ends in NAV mode was not the player.
            m.pulled_out = early.filter(|_| nav).map(|(time, _)| (now, time));
        }
        m.traveling = traveling;
        let cut = m.pulled_out.filter(|(at, _)| now.saturating_duration_since(*at) < JUMP_SHOWN);
        cases.add("jump", "", 0, cut.is_some(), [ms(0), ms(0), ms(0), ms(0)], Repeat::Never, "INTERDICTION", format!("{:.0} s before the arrival", cut.map_or(0.0, |(_, time)| time)), nav.then_some(ControlId::ScmMode));

        // ---- the body
        let vitals = panel.player.vitals.as_ref();
        for (case, index, value, title, name) in [
            ("health", 0, vitals.and_then(|v| v.health), "HEALTH CRITICAL", "Health"),
            ("oxygen", 1, vitals.and_then(|v| v.oxygen), "OXYGEN LOW", "Blood oxygen"),
        ] {
            let low = value.is_some_and(|value| value > 0.0 && value < share("vitals"));
            cases.add("vitals", case, index, low, [ms(1000), ms(3000), ms(0), ms(0)], Repeat::Slower(ms(8000)), title, format!("{name} {}", percent(value.unwrap_or(0.0))), None);
        }

        // ---- cautions
        cases.add("collisionWarning", "ground", 0, sinking, [ms(300), ms(2000), ms(0), ms(10_000)], Repeat::Never, "COLLISION WARNING", to_ground, None);
        let close = prox && !in_space && speed > limit("proximity") && gear != Some("DOWN") && !falling && !in_fight && !hit && !traveling;
        let nears = nears && !in_fight && !hit;
        cases.add("collisionWarning", "space", 0, nears, [ms(200), ms(500), ms(0), ms(10_000)], Repeat::Never, "COLLISION WARNING", format!("Something is ahead · {speed:.0} m/s"), None);
        let prox_on = panel.controls.prox_assist.is_some().then_some(ControlId::ProxOn);
        cases.add("proximity", "", 0, close, [ms(500), ms(2000), ms(0), ms(30_000)], Repeat::Never, "PROXIMITY", format!("Something is close · {speed:.0} m/s"), prox_on);

        let quiet = Duration::from_secs_f32(fight_over);
        cases.add("fire", "hit", 0, hit && powered, [ms(200), ms(5000), quiet, ms(0)], Repeat::Never, "UNDER FIRE", format!("Shields {}", percent(level)), None);
        // The hull lost more than a scratch within five seconds.
        m.hull.retain(|(at, _)| now.saturating_duration_since(*at) < Duration::from_secs(5));
        let before = m.hull.iter().map(|(_, hull)| *hull).fold(hull, f32::max);
        m.hull.push((now, hull));
        cases.add("fire", "hull", 1, ship && before - hull > 0.008, [ms(0), ms(6000), ms(20_000), ms(0)], Repeat::Never, "HULL DAMAGE", format!("Ship health {}", percent(hull)), None);

        for (code, title) in [("PWR", "POWER FAULT"), ("THR", "THRUSTER FAULT"), ("COOL", "COOLER FAULT"), ("WPN", "WEAPON FAULT")] {
            cases.add("system", code, 0, lamp(code) && on(&panel.controls.power) && !traveling, [ms(2000), ms(2000), ms(0), ms(0)], Repeat::Never, title, format!("The {code} lamp is red"), None);
        }
        let engines = on(&panel.controls.engines);
        for (case, index, value, title, name) in [("hydrogen", 0, flight.hydrogen, "HYDROGEN LOW", "Hydrogen fuel"), ("quantum", 1, flight.quantum_fuel, "QUANTUM FUEL LOW", "Quantum fuel")] {
            cases.add("fuel", case, index, engines && value.is_some_and(|value| value < share("fuel")), [ms(2000), ms(5000), ms(0), ms(0)], Repeat::Never, title, format!("{name} {}", percent(value.unwrap_or(0.0))), None);
        }

        // ---- feedback
        if let (Some(before), Some(gear)) = (m.gear, gear) {
            match (before, gear) {
                ("DEPLOYING", "DOWN") => events.push(event("gearDone", 0)),
                ("RETRACTING", "UP") => events.push(event("gearDone", 1)),
                _ => {}
            }
        }
        m.gear = gear;
        let full = |value: Option<f32>| value.is_some_and(|value| value >= 1.0);
        let ready = quantum == Some("IDLE") && nav && full(panel.quantum.spool) && full(panel.quantum.calibration);
        if ready && !m.ready && m.seen {
            events.push(event("jumpReady", 0));
        }
        // Ready until the drive is used or loses its target: the last step before the jump is ALIGNING.
        m.ready = ready || (m.ready && panel.quantum.calibration.is_some_and(|value| value > 0.5));
        if powered && flight.master_mode == Some("SCM") {
            m.shields_were_low |= m.shields_full && level < 0.5;
            if m.shields_were_low && level > 0.99 {
                m.shields_were_low = false;
                events.push(event("shieldsUp", 0));
            }
        }
        if let Some(zone) = panel.place.armistice {
            if m.armistice.is_some_and(|before| before != zone) {
                events.push(event("zone", usize::from(!zone)));
            }
            m.armistice = Some(zone);
        }
        if let Some(crime) = panel.player.crime_stat {
            if m.crime.is_some_and(|before| before != crime) {
                events.push(event("crime", 0));
            }
            m.crime = Some(crime);
        }
        m.seen = true;
        (cases.list, events)
    }
}

/// A jump that ends with more than this left did not arrive.
const JUMP_CUT_SECS: f32 = 4.0;
const JUMP_CUT_METRES: f64 = 1.0e6;
/// How long a red PROX lamp is news.
const PROX_NEWS_SECS: f32 = 8.0;

struct Cases<'a> {
    config: &'a AlertConfig,
    list: Vec<Case>,
}

impl Cases<'_> {
    /// `times`: hold, release, quiet and again, see [`Case`]. `says`: which of the rule's phrases.
    #[allow(clippy::too_many_arguments)]
    fn add(&mut self, rule: &str, case: &str, says: usize, now: bool, times: [Duration; 4], repeat: Repeat, title: &str, detail: String, action: Option<ControlId>) {
        let rule = info(rule);
        let [hold, release, quiet, again] = times;
        self.list.push(Case {
            id: if case.is_empty() { rule.id.clone() } else { format!("{}.{case}", rule.id) },
            level: rule.level,
            output: self.config.output(rule),
            now,
            hold,
            release,
            quiet,
            again,
            repeat,
            // Every critical rule has a tone of its own, the cautions share one.
            tone: if rule.level == Level::Critical { rule.id.clone() } else { "caution".to_owned() },
            clips: rule.says[says].clone(),
            title: title.to_owned(),
            detail,
            action,
            hit: match (rule.id.as_str(), case) {
                ("fire", "hit") => Some(HitKind::Shield),
                ("shields", _) => Some(HitKind::Down),
                ("fire", "hull") => Some(HitKind::Hull),
                _ => None,
            },
        });
    }
}

fn info(id: &str) -> &'static RuleInfo {
    RULES.iter().find(|rule| rule.id == id).expect("the rule file has every rule")
}

fn event(id: &str, case: usize) -> (&'static RuleInfo, &'static Vec<String>) {
    let rule = info(id);
    (rule, &rule.says[case])
}

fn percent(value: f32) -> String {
    format!("{:.0} %", value * 100.0)
}

/// About how long a sound takes: the next one waits for it. A critical sound cuts off what the panel
/// still plays, so for that level it is rather too long than too short, also for the slowest voice.
fn length(sound: &Waiting) -> Duration {
    #[allow(clippy::cast_possible_truncation)]
    let clips = sound.clips.len() as u32;
    if sound.level == Level::Critical { ms(900) + ms(1350) * clips } else { ms(500) + ms(1100) * clips }
}
