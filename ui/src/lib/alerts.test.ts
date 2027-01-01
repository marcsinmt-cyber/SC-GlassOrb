import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { nextOutput, outputsOf, RULES, wordsOf } from './alerts';
import { holds, MAX_NAME, newRule, FIELDS, fieldOf, isState, ruleName, speech, stepped, TEMPLATES, TONES, valueOf, type NumberField, type OwnRule } from './ownRules';
import { filesOf, schedule } from './sounds';
import { SAMPLES, voiceOf, VOICES } from './voices';
import type { PanelState } from './types';

const PANEL = {
  flight: { speed: 212.4, boost: { reserves: 0.155 }, masterMode: 'SCM', landed: false },
  shields: { level: 0.8, faces: [0.9, 0.25, 0.8, 1] },
  lamps: [{ code: 'PWR', level: 'major', flashing: false }],
  controls: {},
} as unknown as PanelState;
const rule = (part: Partial<OwnRule>): OwnRule => ({ ...newRule([{ field: 'boost', op: 'below', value: 20 }], []), ...part });
const exists = (name: string) => existsSync(new URL(`../sounds/${name}.mp3`, import.meta.url));

describe('the built-in rules', () => {
  it('have an id each, words for everything they say, and limits inside their range', () => {
    expect(new Set(RULES.map(({ id }) => id)).size).toBe(RULES.length);
    for (const { id, level, says, limits } of RULES) {
      for (const clips of says) expect(wordsOf(level, clips), id).not.toContain('undefined');
      for (const { start, min, max } of limits ?? []) expect(start >= min && start <= max, id).toBe(true);
    }
  });

  it('step through what they can do; feedback is only heard', () => {
    expect(nextOutput('critical', 'off')).toBe('voice');
    expect(outputsOf('feedback')).not.toContain('show');
  });
});

describe('the sound files', () => {
  it('are there for every rule', () => {
    for (const voice of VOICES) {
      for (const { id, level, says } of RULES) {
        const tone = level === 'critical' ? id : level;
        for (const clips of says) for (const file of filesOf({ tone, clips, level }, voice.id)) expect(exists(file), file).toBe(true);
      }
    }
  });

  it('are there for every rule a player can make, in every voice and level', () => {
    for (const { id } of TONES) expect(exists(`tone-${id}`), id).toBe(true);
    for (const field of FIELDS) {
      const whens: OwnRule['when'][] = isState(field)
        ? Object.keys(field.values).flatMap((value) => [[{ field: field.id, op: 'is' as const, value }], [{ field: field.id, op: 'isNot' as const, value }]])
        : [[{ field: field.id, op: 'below', value: 1 }], [{ field: field.id, op: 'above', value: 1 }]];
      for (const when of whens) {
        const clip = speech(rule({ when }))?.clip;
        expect(clip, field.id).toBeDefined();
        for (const { id: voice } of VOICES) {
          for (const { level } of SAMPLES) for (const file of filesOf({ tone: 'caution', clips: [clip!], level }, voice)) expect(exists(file), file).toBe(true);
        }
      }
    }
  });

  it('are there for the keys that let a voice speak, and an unknown voice falls back to the first', () => {
    for (const { id } of VOICES) for (const sample of SAMPLES) for (const file of filesOf(sample, id)) expect(exists(file), file).toBe(true);
    expect(voiceOf('voiceOfANewerVersion').id).toBe('nova');
    expect(voiceOf(undefined).id).toBe('nova');
  });

  it('play one after the other', () => {
    const { starts, length } = schedule([0.5, 1, 1]);
    expect(starts[0]).toBe(0);
    expect(starts[1]).toBeCloseTo(0.54);
    expect(starts[2]).toBeCloseTo(1.68);
    expect(length).toBeCloseTo(2.68);
  });
});

describe("the player's own rules", () => {
  it('read their values from the panel, in the unit they are shown in', () => {
    expect(valueOf(fieldOf('boost')!, PANEL)).toBeCloseTo(15.5);
    expect(valueOf(fieldOf('weakestShield')!, PANEL)).toBeCloseTo(25);
    expect(holds({ field: 'boost', op: 'below', value: 20 }, PANEL)).toBe(true);
    expect(holds({ field: 'masterMode', op: 'isNot', value: 'SCM' }, PANEL)).toBe(false);
  });

  it('are never true for a value the game does not send, or this version does not know', () => {
    expect(holds({ field: 'decoys', op: 'below', value: 5 }, { ...PANEL, defence: { decoy: null } } as unknown as PanelState)).toBeNull();
    expect(holds({ field: 'tomorrow', op: 'is', value: 'X' }, PANEL)).toBeNull();
  });

  it('have a name that fits the strip', () => {
    for (const field of FIELDS) {
      const when: OwnRule['when'] = isState(field) ? [{ field: field.id, op: 'is', value: field.start }] : [{ field: field.id, op: field.op, value: field.start }];
      expect(ruleName(rule({ when })).length, field.id).toBeLessThanOrEqual(MAX_NAME);
    }
    expect(ruleName(rule({ name: 'MY RULE' }))).toBe('MY RULE');
  });

  it('call a critical one twice', () => {
    expect(speech(rule({ level: 'caution' }))!.text).toMatch(/\.$/);
    expect(speech(rule({ level: 'critical' }))!.text.match(/!/g)).toHaveLength(2);
  });

  it('step a value without leaving its range', () => {
    const field = fieldOf('boost') as NumberField;
    expect(stepped(field, field.max, 1)).toBe(field.max);
    expect(stepped(field, 20, -1)).toBe(20 - field.step);
  });

  it('start from templates this version knows', () => {
    for (const { when } of TEMPLATES) for (const { field } of when) expect(fieldOf(field), field).toBeDefined();
  });
});
