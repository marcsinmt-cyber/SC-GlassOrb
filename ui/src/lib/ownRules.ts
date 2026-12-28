// The player's own alert rules (docs/concept/alerts.md, section 9): what they can look at, how a
// condition reads, and whether it is true now. The core decides when a rule speaks up
// (crates/hub-core: rules.rs) and reads the same catalogue; here it is evaluated only to show the
// player the present values while editing.
import type { Alert, AlertLevel, AlertOutput } from './alerts';
import catalogue from './ruleFields.json';
import { suggestion } from './suggestions';
import type { ControlId, PanelState } from './types';

export type FieldGroup = 'flight' | 'ship' | 'defence' | 'quantum' | 'lamps' | 'body' | 'game';

export const GROUPS: { id: FieldGroup; name: string }[] = [
  { id: 'flight', name: 'FLIGHT' },
  { id: 'ship', name: 'SHIP' },
  { id: 'defence', name: 'DEFENCE' },
  { id: 'quantum', name: 'QUANTUM' },
  { id: 'lamps', name: 'LAMPS' },
  { id: 'body', name: 'BODY' },
  { id: 'game', name: 'PLACE, GAME' },
];

interface FieldBase {
  id: string;
  group: FieldGroup;
  name: string;
  /** Where the value stands in the panel state. `lamps.PWR` finds the lamp, `min` the smallest. */
  path: string;
}
export interface NumberField extends FieldBase {
  unit: string;
  /** Factor from the panel state to what is shown (100 for a share of 1). */
  scale?: number;
  /** The value is a moment (UTC ms); the rule looks at the minutes until then. */
  until?: boolean;
  step: number;
  min: number;
  max: number;
  /** The value and comparison a new condition starts with. */
  start: number;
  op: 'below' | 'above';
  /** What is said when the value is below, or above. */
  low: string;
  high: string;
}
export interface StateField extends FieldBase {
  /** Each state and what is said for it. */
  values: Record<string, string>;
  start: string;
}
export type Field = NumberField | StateField;

export const FIELDS = catalogue as unknown as Field[];
const byId = new Map(FIELDS.map((field) => [field.id, field]));
export const fieldOf = (id: string): Field | undefined => byId.get(id);
export const isState = (field: Field): field is StateField => 'values' in field;

export type Op = 'below' | 'above' | 'is' | 'isNot';
export const OP_WORD: Record<Op, string> = { below: 'BELOW', above: 'ABOVE', is: 'IS', isNot: 'IS NOT' };

export interface Condition {
  field: string;
  op: Op;
  value: number | string;
}

/** The sounds a rule of the player can start with. The tones of the built-in warnings stay theirs. */
export type OwnTone = 'caution' | 'feedback' | 'own1' | 'own2' | 'own3' | 'own4';
export const TONES: { id: OwnTone; name: string; what: string }[] = [
  { id: 'caution', name: 'CHIME', what: 'the tone of all cautions' },
  { id: 'feedback', name: 'SOFT', what: 'the tone of all feedback' },
  { id: 'own1', name: 'SIREN', what: 'slow, up and down' },
  { id: 'own2', name: 'TRIPLE', what: 'three short beeps' },
  { id: 'own3', name: 'BUZZER', what: 'low and rough' },
  { id: 'own4', name: 'GONG', what: 'one deep bell' },
];

export interface OwnRule {
  id: string;
  /** Shown on the alert. Empty: named after its first condition. */
  name: string;
  level: AlertLevel;
  output: AlertOutput;
  tone: OwnTone;
  /** One to three, all must be true. */
  when: Condition[];
  /** They must hold this long, seconds. */
  holdSecs: number;
  /** Pause before the rule may speak up again, seconds. */
  againSecs: number;
  action: ControlId | null;
}

export const MAX_CONDITIONS = 3;
export const MAX_RULES = 24;
/** Fits the alert strip beside a suggested action. */
export const MAX_NAME = 22;

export function newCondition(field: Field): Condition {
  return isState(field)
    ? { field: field.id, op: 'is', value: field.start }
    : { field: field.id, op: field.op, value: field.start };
}

export function newRule(when: Condition[], rules: OwnRule[], part: Partial<OwnRule> = {}): OwnRule {
  const used = new Set(rules.map(({ id }) => id));
  let n = 1;
  while (used.has(`own${n}`)) n += 1;
  return { id: `own${n}`, name: '', level: 'caution', output: 'voice', tone: 'caution', when, holdSecs: 1, againSecs: 30, action: null, ...part };
}

/** The value a rule compares, in the unit it is shown in; null while the game does not send it. */
export function valueOf(field: Field, panel: PanelState, nowMs = Date.now()): number | string | null {
  let at: unknown = panel;
  for (const key of field.path.split('.')) {
    if (at === null || at === undefined) return null;
    if (Array.isArray(at)) at = key === 'min' ? (at.length ? Math.min(...at) : null) : at.find((item) => item.code === key);
    else at = (at as Record<string, unknown>)[key];
  }
  if (at === null || at === undefined) return null;
  if (isState(field)) {
    const word = typeof at === 'boolean' ? (at ? 'YES' : 'NO') : String(at).toUpperCase();
    return word in field.values ? word : null;
  }
  if (typeof at !== 'number' || !Number.isFinite(at)) return null;
  return field.until ? (at - nowMs) / 60000 : at * (field.scale ?? 1);
}

/** Whether a condition is true now; null while the game does not send its value. */
export function holds({ field: id, op, value }: Condition, panel: PanelState, nowMs?: number): boolean | null {
  const field = fieldOf(id);
  const now = field ? valueOf(field, panel, nowMs) : null;
  if (now === null) return null;
  switch (op) {
    case 'below':
      return now < value;
    case 'above':
      return now > value;
    case 'is':
      return now === value;
    case 'isNot':
      return now !== value;
  }
}

/** A value with its unit, as short as its steps allow. */
export function shownValue(field: Field, value: number | string | null): string {
  if (value === null) return '–';
  if (isState(field) || typeof value === 'string') return String(value);
  const digits = field.step < 1 ? 1 : 0;
  const text = value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return field.unit ? `${text} ${field.unit}` : text;
}

export function conditionText({ field: id, op, value }: Condition): string {
  const field = fieldOf(id);
  return field ? `${field.name} ${OP_WORD[op]} ${shownValue(field, value)}` : 'NOT KNOWN IN THIS VERSION';
}

/** What is said for a rule, the phrase of its first condition, and its clip. A critical one is called twice. */
export function speech(rule: OwnRule): { clip: string; text: string } | null {
  const said = phrase(rule);
  if (said === null || rule.level !== 'critical') return said;
  const call = said.text.replace(/\.$/, '!');
  return { ...said, text: `${call} ${call}` };
}

function phrase(rule: OwnRule): { clip: string; text: string } | null {
  const [first] = rule.when;
  const field = first && fieldOf(first.field);
  if (!field) return null;
  if (!isState(field)) {
    return first.op === 'below' ? { clip: `${field.id}-low`, text: field.low } : { clip: `${field.id}-high`, text: field.high };
  }
  // "IS NOT" with two states means the other one.
  const states = Object.keys(field.values);
  const state = first.op === 'is' ? String(first.value) : states.length === 2 ? states.find((s) => s !== first.value) : undefined;
  if (state !== undefined && state in field.values) return { clip: `${field.id}-${state.replace(' ', '')}`, text: field.values[state] };
  return { clip: `${field.id}-changed`, text: changed(field) };
}
/** For a state that is not a certain one of several: "Master mode changed." */
export const changed = (field: StateField): string => `${field.name[0]}${field.name.slice(1).toLowerCase()} changed.`;

/** The title of the alert: the player's name for it, else what is said. */
export function ruleName(rule: OwnRule): string {
  return rule.name || (phrase(rule)?.text ?? '').replace(/\.$/, '').toUpperCase().slice(0, MAX_NAME) || 'NEW RULE';
}

/** The alert as it shows, with the present value of the first condition behind it. */
export function alertOf(rule: OwnRule, panel: PanelState): Alert | null {
  if (rule.level === 'feedback') return null;
  const field = fieldOf(rule.when[0]?.field);
  const action = suggestion(rule.action);
  return {
    id: rule.id,
    level: rule.level,
    title: ruleName(rule),
    detail: field ? `${field.name} ${shownValue(field, valueOf(field, panel))}` : '',
    action: action ? { control: action.control, label: action.label, icon: action.icon, hold: action.hold } : null,
  };
}

/** One step up or down, inside the limits of the field and without rounding errors. */
export function stepped(field: NumberField, value: number, steps: number): number {
  const next = Math.round(value / field.step + steps) * field.step;
  return Number(Math.max(field.min, Math.min(field.max, next)).toFixed(3));
}

/** Rules to start from: a tap opens one in the editor. */
export const TEMPLATES: { what: string; part: Partial<OwnRule>; when: Condition[] }[] = [
  { what: 'Boost reserves below 20 %', part: { name: 'BOOST LOW', holdSecs: 0.5 }, when: [{ field: 'boost', op: 'below', value: 20 }] },
  { what: 'One shield side below 30 % in SCM', part: { name: 'WEAK SHIELD SIDE', holdSecs: 0.5 }, when: [{ field: 'weakestShield', op: 'below', value: 30 }, { field: 'masterMode', op: 'is', value: 'SCM' }] },
  { what: 'Less than 5 decoys left', part: { name: 'DECOYS LOW' }, when: [{ field: 'decoys', op: 'below', value: 5 }] },
  { what: 'Radiation where you stand', part: { name: 'RADIATION', level: 'critical', tone: 'own2' }, when: [{ field: 'radiation', op: 'above', value: 0.7 }] },
  { what: 'Tracked contract ends in 10 minutes', part: { name: 'CONTRACT TIME', againSecs: 300 }, when: [{ field: 'contractTime', op: 'below', value: 10 }] },
];
