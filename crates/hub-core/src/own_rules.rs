//! The rules the player makes on the SETUP page: one to three conditions on values of the panel
//! state, and what happens when they are true. Like every alert they show and sound, nothing more
//! (see [`crate::alerts`]).
//!
//! The values stand in `ui/src/lib/ruleFields.json`, which the editor reads too (`ownRules.ts`
//! has the same logic for its preview; the tests of both use the same examples).

use std::collections::BTreeMap;
use std::sync::LazyLock;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use serde::Deserialize;
use serde_json::Value;

use crate::actions::ControlId;
use crate::alerts::{Case, Level, Output, Repeat};
use crate::panel::PanelState;

const MAX_CONDITIONS: usize = 3;
/// Letters of a name, as in the editor.
const MAX_NAME: usize = 22;

/// A value a rule can watch.
#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
struct Field {
    id: String,
    name: String,
    /// Where it stands in the panel state as the UI gets it.
    path: String,
    #[serde(default)]
    unit: String,
    #[serde(default = "one")]
    scale: f64,
    #[serde(default)]
    step: f64,
    /// A point in time; the rule compares the minutes until then.
    #[serde(default)]
    until: bool,
    #[serde(default)]
    low: String,
    #[serde(default)]
    high: String,
    /// A value with fixed states: what is said for each.
    values: Option<BTreeMap<String, String>>,
}

const fn one() -> f64 {
    1.0
}

static FIELDS: LazyLock<Vec<Field>> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../../../ui/src/lib/ruleFields.json")).expect("the list of values is valid")
});

fn field(id: &str) -> Option<&'static Field> {
    FIELDS.iter().find(|field| field.id == id)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "camelCase")]
enum Op {
    Below,
    Above,
    Is,
    IsNot,
}

#[derive(Clone, Debug, PartialEq, Deserialize)]
#[serde(untagged)]
enum Reading {
    Number(f64),
    State(String),
}

#[derive(Clone, Debug, Deserialize)]
struct Condition {
    field: String,
    op: Op,
    value: Reading,
}

/// A rule of the player, as the settings hold it.
#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct OwnRule {
    id: String,
    name: String,
    level: Level,
    output: Output,
    tone: String,
    when: Vec<Condition>,
    hold_secs: f32,
    again_secs: f32,
    #[serde(default)]
    action: Option<Value>,
}

impl OwnRule {
    /// Reads one rule. `None` for one this version does not understand; the others still work.
    #[must_use]
    pub fn read(value: &Value) -> Option<Self> {
        let rule = Self::deserialize(value).ok()?;
        let complete = (1..=MAX_CONDITIONS).contains(&rule.when.len()) && rule.when.iter().all(|c| field(&c.field).is_some());
        let sound = |secs: f32| secs.is_finite() && (0.0..=86_400.0).contains(&secs);
        (complete && sound(rule.hold_secs) && sound(rule.again_secs)).then_some(rule)
    }

    /// The sound clip for its first condition, and the words.
    fn phrase(&self) -> (String, String) {
        let first = &self.when[0];
        let field = field(&first.field).expect("checked when the rule was read");
        let Some(states) = &field.values else {
            return if first.op == Op::Below {
                (format!("{}-low", field.id), field.low.clone())
            } else {
                (format!("{}-high", field.id), field.high.clone())
            };
        };
        let wanted = match &first.value {
            Reading::State(state) if first.op == Op::Is => Some(state),
            // "IS NOT" with two states means the other one.
            Reading::State(state) if states.len() == 2 => states.keys().find(|other| *other != state),
            _ => None,
        };
        match wanted.and_then(|state| states.get_key_value(state)) {
            Some((state, words)) => (format!("{}-{}", field.id, state.replacen(' ', "", 1)), words.clone()),
            None => {
                let mut name = field.name.to_lowercase();
                name[..1].make_ascii_uppercase();
                (format!("{}-changed", field.id), format!("{name} changed."))
            }
        }
    }

    /// The player's name for it, else what is said.
    fn title(&self) -> String {
        if !self.name.is_empty() {
            return self.name.clone();
        }
        self.phrase().1.trim_end_matches('.').to_uppercase().chars().take(MAX_NAME).collect()
    }
}

/// The value in the unit the rule names it in; `None` while the game does not send it.
fn value_of(field: &Field, state: &Value) -> Option<Reading> {
    let mut at = state.clone();
    for key in field.path.split('.') {
        at = match at {
            Value::Array(items) if key == "min" => {
                let lowest = items.iter().filter_map(Value::as_f64).min_by(f64::total_cmp)?;
                Value::from(lowest)
            }
            Value::Array(items) => items.into_iter().find(|item| item["code"] == key)?,
            Value::Object(mut fields) => fields.remove(key)?,
            _ => return None,
        };
    }
    if let Some(states) = &field.values {
        let word = match at {
            Value::Bool(yes) => if yes { "YES" } else { "NO" }.to_owned(),
            Value::String(word) => word.to_uppercase(),
            Value::Number(number) => number.to_string(),
            _ => return None,
        };
        return states.contains_key(&word).then_some(Reading::State(word));
    }
    let number = at.as_f64()?;
    if field.until {
        #[allow(clippy::cast_precision_loss)]
        let now = SystemTime::now().duration_since(UNIX_EPOCH).ok()?.as_millis() as f64;
        return Some(Reading::Number((number - now) / 60_000.0));
    }
    Some(Reading::Number(number * field.scale))
}

impl Condition {
    fn holds(&self, state: &Value) -> bool {
        let Some(now) = field(&self.field).and_then(|field| value_of(field, state)) else {
            return false;
        };
        match (self.op, &now, &self.value) {
            (Op::Below, Reading::Number(now), Reading::Number(limit)) => now < limit,
            (Op::Above, Reading::Number(now), Reading::Number(limit)) => now > limit,
            (Op::Is, ..) => now == self.value,
            (Op::IsNot, ..) => now != self.value,
            _ => false,
        }
    }
}

/// `1,240 m/s`
fn shown(field: &Field, value: &Reading) -> String {
    let number = match value {
        Reading::State(word) => return word.clone(),
        Reading::Number(number) => *number,
    };
    let digits = usize::from(field.step < 1.0);
    let text = format!("{:.digits$}", number.abs());
    let whole = text.split('.').next().unwrap_or_default().len();
    let mut out = String::new();
    for (index, letter) in text.chars().enumerate() {
        if index > 0 && index < whole && (whole - index) % 3 == 0 {
            out.push(',');
        }
        out.push(letter);
    }
    if number < 0.0 && text.chars().any(|c| ('1'..='9').contains(&c)) {
        out.insert(0, '-');
    }
    if field.unit.is_empty() { out } else { format!("{out} {}", field.unit) }
}

/// The player's rules for one frame, judged.
pub(crate) fn cases(rules: &[OwnRule], panel: &PanelState) -> Vec<Case> {
    if rules.is_empty() {
        return Vec::new();
    }
    let Ok(state) = serde_json::to_value(panel) else {
        return Vec::new();
    };
    rules
        .iter()
        .map(|rule| {
            let (clip, _) = rule.phrase();
            let urgent = rule.level == Level::Critical;
            let field = field(&rule.when[0].field).expect("checked when the rule was read");
            let value = value_of(field, &state);
            Case {
                id: rule.id.clone(),
                level: rule.level,
                output: rule.output,
                now: rule.when.iter().all(|condition| condition.holds(&state)),
                hold: Duration::from_secs_f32(rule.hold_secs),
                release: Duration::from_secs(1),
                quiet: Duration::ZERO,
                again: Duration::from_secs_f32(rule.again_secs),
                repeat: if urgent { Repeat::Slower(Duration::from_secs(8)) } else { Repeat::Never },
                tone: rule.tone.clone(),
                // A critical call is given twice.
                clips: vec![clip; if urgent { 2 } else { 1 }],
                title: rule.title(),
                detail: format!("{} {}", field.name, value.map_or_else(|| "–".to_owned(), |value| shown(field, &value))),
                action: rule.action.as_ref().and_then(|action| ControlId::deserialize(action).ok()),
                hit: None,
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rule(json: Value) -> OwnRule {
        let mut full = serde_json::json!({
            "id": "own1", "name": "", "level": "caution", "output": "voice", "tone": "caution",
            "when": [], "holdSecs": 1, "againSecs": 30, "action": null,
        });
        full.as_object_mut().unwrap().extend(json.as_object().unwrap().clone());
        OwnRule::read(&full).expect("a valid rule")
    }

    fn panel() -> PanelState {
        let mut panel = PanelState::empty();
        panel.flight.speed = Some(1240.4);
        panel.flight.vertical_speed = Some(-3.0);
        panel.flight.master_mode = Some("SCM");
        panel.flight.hydrogen = Some(0.18);
        panel.shields.faces = vec![1.0, 0.25, 0.8, 0.9];
        panel.place.armistice = Some(false);
        panel.lamps[8].level = "major";
        panel
    }

    fn judged(json: Value) -> Case {
        cases(&[rule(json)], &panel()).remove(0)
    }

    #[test]
    fn every_value_of_the_editor_exists_in_the_panel_state() {
        // The full state: optional parts must be there to be found.
        let state = serde_json::to_value(PanelState::empty()).unwrap();
        for field in FIELDS.iter() {
            let top = field.path.split('.').next().unwrap();
            assert!(state.get(top).is_some(), "{}: {} is not in the panel state", field.id, field.path);
        }
    }

    #[test]
    fn numbers_and_states_are_compared_in_the_unit_of_the_editor() {
        for (field, op, value, now) in [
            ("speed", "above", serde_json::json!(1240), true),
            ("speed", "below", serde_json::json!(1240), false),
            ("hydrogen", "below", serde_json::json!(20), true),
            ("weakestShield", "below", serde_json::json!(30), true),
            ("masterMode", "is", serde_json::json!("SCM"), true),
            ("masterMode", "isNot", serde_json::json!("SCM"), false),
            ("armistice", "is", serde_json::json!("NO"), true),
            ("lampHit", "is", serde_json::json!("MAJOR"), true),
            // Not sent by the game: never true, whatever the comparison.
            ("altitude", "below", serde_json::json!(100), false),
            ("role", "isNot", serde_json::json!("PILOT"), false),
        ] {
            let case = judged(serde_json::json!({ "when": [{ "field": field, "op": op, "value": value }] }));
            assert_eq!(case.now, now, "{field} {op} {value}");
        }
    }

    #[test]
    fn all_conditions_must_be_true() {
        let fast = serde_json::json!({ "field": "speed", "op": "above", "value": 1000 });
        let nav = serde_json::json!({ "field": "masterMode", "op": "is", "value": "NAV" });
        assert!(judged(serde_json::json!({ "when": [fast] })).now);
        assert!(!judged(serde_json::json!({ "when": [fast, nav] })).now);
    }

    #[test]
    fn title_words_and_value_are_those_of_the_editor() {
        let fast = serde_json::json!([{ "field": "speed", "op": "above", "value": 1000 }]);
        let case = judged(serde_json::json!({ "when": fast }));
        assert_eq!((case.title.as_str(), case.detail.as_str()), ("SPEED HIGH", "SPEED 1,240 m/s"));
        assert_eq!(case.clips, ["speed-high"]);
        let case = judged(serde_json::json!({ "when": fast, "level": "critical", "name": "TOO FAST", "action": "gearUp" }));
        assert_eq!((case.title.as_str(), case.clips.len(), case.action), ("TOO FAST", 2, Some(ControlId::GearUp)));
        let mode = |op, value| judged(serde_json::json!({ "when": [{ "field": "masterMode", "op": op, "value": value }] })).clips.remove(0);
        assert_eq!(mode("is", "NAV"), "masterMode-NAV");
        assert_eq!(mode("isNot", "NAV"), "masterMode-changed");
        let zone = judged(serde_json::json!({ "when": [{ "field": "armistice", "op": "isNot", "value": "YES" }] }));
        assert_eq!(zone.clips, ["armistice-NO"]);
    }

    #[test]
    fn numbers_are_written_as_in_the_editor() {
        let height = field("verticalSpeed").unwrap();
        assert_eq!(shown(height, &Reading::Number(-1234.4)), "-1,234 m/s");
        assert_eq!(shown(height, &Reading::Number(-0.2)), "0 m/s");
        let g = field("gForce").unwrap();
        assert_eq!(shown(g, &Reading::Number(4.25)).split(' ').next(), Some("4.2"));
    }

    #[test]
    fn a_rule_of_a_newer_version_is_passed_over() {
        let read = |field: &str, level: &str| {
            OwnRule::read(&serde_json::json!({
                "id": "own1", "name": "", "level": level, "output": "voice", "tone": "caution",
                "when": [{ "field": field, "op": "below", "value": 1 }], "holdSecs": 1, "againSecs": 30,
            }))
        };
        assert!(read("speed", "caution").is_some());
        assert!(read("somethingNew", "caution").is_none());
        assert!(read("speed", "somethingNew").is_none());
        assert!(OwnRule::read(&serde_json::json!("nonsense")).is_none());
    }
}
