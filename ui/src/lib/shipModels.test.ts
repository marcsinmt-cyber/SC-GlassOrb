import { describe, expect, it } from 'vitest';
import { matchModel, MODELS, modelFor } from './shipModels';

const IDS = ['RSI_Constellation_Mk5_Centaurus', 'RSI_Constellation_Andromeda', 'RSI_Aurora_CL', 'RSI_Zeus_CL', 'RSI_Polaris'];

describe('ship models', () => {
  it('has the RSI, Anvil, Drake and Origin ships, each with three masks', () => {
    expect(Object.keys(MODELS).filter((id) => id.startsWith('RSI_'))).toHaveLength(15);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('ANVL_'))).toHaveLength(17);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('DRAK_'))).toHaveLength(15);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('ORIG_'))).toHaveLength(10);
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

  it('tells the Anvil variants apart', () => {
    expect(modelFor('ANVL_Hornet_F7C_Mk2')?.id).toBe('ANVL_Hornet_F7C_Mk2');
    expect(modelFor('ANVL_Hornet_F7A_Mk2')?.id).toBe('ANVL_Hornet_F7A_Mk2');
    expect(modelFor('ANVL_Hornet_F7CM_Mk2')?.id).toBe('ANVL_Hornet_F7CM');
    expect(modelFor('ANVL_Lightning_F8C_Exec')?.id).toBe('ANVL_Lightning_F8C');
    expect(modelFor('ANVL_C8X_Pisces_Expedition')?.id).toBe('ANVL_Pisces');
    expect(modelFor('ANVL_Valkyrie_Liberator')?.id).toBe('ANVL_Valkyrie');
    expect(modelFor('ANVL_Liberator')?.id).toBe('ANVL_Liberator');
  });

  it('gives all variants of a Drake ship the same model', () => {
    expect(modelFor('DRAK_Marauder')?.id).toBe('DRAK_Marauder');
    expect(modelFor('DRAK_Cutlass_Black')?.id).toBe('DRAK_Cutlass');
    expect(modelFor('DRAK_Cutlass_Steel')?.id).toBe('DRAK_Cutlass');
    expect(modelFor('DRAK_Golem_OX')?.id).toBe('DRAK_Golem');
    expect(modelFor('DRAK_Cutter_Rambler')?.id).toBe('DRAK_Cutter');
    expect(modelFor('DRAK_Dragonfly_Yellowjacket')?.id).toBe('DRAK_Dragonfly');
    expect(modelFor('DRAK_Kraken_Privateer')?.id).toBe('DRAK_Kraken');
    expect(modelFor('DRAK_Mule')?.id).toBe('DRAK_Mule');
    expect(modelFor('DRAK_Unknown')).toBeNull();
  });

  it('finds an Origin ship in the way the game writes its class name', () => {
    expect(modelFor('ORIG_m80')?.id).toBe('ORIG_M80');
    expect(modelFor('ORIG_890Jump')?.id).toBe('ORIG_890Jump');
    expect(modelFor('ORIG_600i_Touring')?.id).toBe('ORIG_600i');
    expect(modelFor('ORIG_X1_Velocity')?.id).toBe('ORIG_X1');
    expect(modelFor('ORIG_M50')?.id).toBe('ORIG_M50');
  });

  it('gives the variants of the Origin 300 and 100 series their common hull', () => {
    for (const name of ['ORIG_300i', 'ORIG_315p', 'ORIG_325a', 'ORIG_350r']) expect(modelFor(name)?.id).toBe('ORIG_300i');
    for (const name of ['ORIG_100i', 'ORIG_125a', 'ORIG_135c']) expect(modelFor(name)?.id).toBe('ORIG_100i');
  });

  it("has both Grey's Market ships", () => {
    expect(modelFor('GLSN_Shiv')?.id).toBe('GLSN_Shiv');
    expect(modelFor('GLSN_Basher')?.id).toBe('GLSN_Basher');
  });

  it('takes the model with the most matching words', () => {
    expect(matchModel('RSI_Constellation_Mk5_Centaurus_PU', IDS)).toBe('RSI_Constellation_Mk5_Centaurus');
  });
});
