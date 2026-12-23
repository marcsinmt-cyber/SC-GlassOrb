import { describe, expect, it } from 'vitest';
import { matchModel, MODELS, modelFor } from './shipModels';

const IDS = ['RSI_Constellation_Mk5_Centaurus', 'RSI_Constellation_Andromeda', 'RSI_Aurora_CL', 'RSI_Zeus_CL', 'RSI_Polaris'];

describe('ship models', () => {
  it('has the 15 RSI ships and the Anvil ships, each with three masks', () => {
    expect(Object.keys(MODELS).filter((id) => id.startsWith('RSI_'))).toHaveLength(15);
    expect(Object.keys(MODELS)).toContain('ANVL_Hornet_F7C_Mk2');
    for (const model of Object.values(MODELS)) {
      expect(model.fill).not.toBe('');
      expect(model.lines).not.toBe('');
      expect(model.outline).not.toBe('');
    }
  });

  it('finds the ship of the recording by its exact class name', () => {
    expect(matchModel('RSI_Constellation_Mk5_Centaurus', IDS)).toBe('RSI_Constellation_Mk5_Centaurus');
    expect(modelFor('RSI_Constellation_Mk5_Centaurus')?.id).toBe('RSI_Constellation_Mk5_Centaurus');
  });

  it('covers variants whose class name has more words', () => {
    expect(matchModel('RSI_Aurora_Mk1_CL', IDS)).toBe('RSI_Aurora_CL');
    expect(matchModel('rsi_zeus_mk2_cl', IDS)).toBe('RSI_Zeus_CL');
  });

  it('keeps the generic shape for other ships and for no ship', () => {
    expect(matchModel('RSI_Constellation_Aquila', IDS)).toBeNull();
    expect(matchModel('ANVL_Carrack', IDS)).toBeNull();
    expect(matchModel('SIM_DemoShip', IDS)).toBeNull();
    expect(matchModel('', IDS)).toBeNull();
    expect(matchModel(null, IDS)).toBeNull();
    expect(modelFor(undefined)).toBeNull();
  });

  it('takes the model with the most matching words', () => {
    expect(matchModel('RSI_Constellation_Mk5_Centaurus_PU', IDS)).toBe('RSI_Constellation_Mk5_Centaurus');
  });
});
