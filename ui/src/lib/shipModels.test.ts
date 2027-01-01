import { describe, expect, it } from 'vitest';
import { matchModel, MODELS, modelFor } from './shipModels';

const IDS = ['RSI_Constellation_Mk5_Centaurus', 'RSI_Constellation_Andromeda', 'RSI_Aurora_CL', 'RSI_Zeus_CL', 'RSI_Polaris'];

describe('ship models', () => {
  it('has the ships of all manufacturers, each with three masks', () => {
    expect(Object.keys(MODELS).filter((id) => id.startsWith('RSI_'))).toHaveLength(16);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('ANVL_'))).toHaveLength(17);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('DRAK_'))).toHaveLength(15);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('ORIG_'))).toHaveLength(10);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('AEGS_'))).toHaveLength(11);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('ARGO_'))).toHaveLength(6);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('CRUS_'))).toHaveLength(7);
    expect(Object.keys(MODELS).filter((id) => id.startsWith('MISC_'))).toHaveLength(13);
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

  it('tells the two Auroras apart', () => {
    expect(modelFor('RSI_Aurora_Mk2')?.id).toBe('RSI_Aurora_Mk2');
    expect(modelFor('RSI_Aurora_Mk1_CL')?.id).toBe('RSI_Aurora_CL');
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

  it('gives the variants of the Aegis and ARGO ships their common hull', () => {
    for (const name of ['AEGS_Avenger_Titan', 'AEGS_Avenger_Stalker']) expect(modelFor(name)?.id).toBe('AEGS_Avenger');
    expect(modelFor('AEGS_Vanguard_Warden')?.id).toBe('AEGS_Vanguard');
    expect(modelFor('AEGS_Idris_P')?.id).toBe('AEGS_Idris');
    expect(modelFor('AEGS_Hammerhead')?.id).toBe('AEGS_Hammerhead');
    expect(modelFor('ARGO_MPUV_Transport')?.id).toBe('ARGO_MPUV');
    expect(modelFor('ARGO_MOLE')?.id).toBe('ARGO_MOLE');
  });

  it('knows the Crusader ships by the class names of the game', () => {
    for (const name of ['CRUS_Starlifter_C2', 'CRUS_Starlifter_M2', 'CRUS_Starlifter_A2']) expect(modelFor(name)?.id).toBe('CRUS_Starlifter');
    expect(modelFor('CRUS_Spirit_C1')?.id).toBe('CRUS_Spirit');
    expect(modelFor('CRUS_Spirit_A1')?.id).toBe('CRUS_Spirit_A1');
    expect(modelFor('CRUS_Starfighter_Ion')?.id).toBe('CRUS_Starfighter_Ion');
    expect(modelFor('CRUS_Starfighter_Inferno')?.id).toBe('CRUS_Starfighter_Inferno');
    expect(modelFor('CRUS_Star_Runner')?.id).toBe('CRUS_Star_Runner');
  });

  it('tells the MISC ships apart', () => {
    expect(modelFor('MISC_Raptor')?.id).toBe('MISC_Raptor');
    expect(modelFor('MISC_Raptor_Cargo')?.id).toBe('MISC_Raptor_Cargo');
    for (const hull of ['MISC_Hull_A', 'MISC_Hull_B', 'MISC_Hull_C']) expect(modelFor(hull)?.id).toBe(hull);
    expect(modelFor('MISC_Hull_D')).toBeNull();
    expect(modelFor('MISC_Starfarer_Gemini')?.id).toBe('MISC_Starfarer');
    expect(modelFor('MISC_Freelancer_MIS')?.id).toBe('MISC_Freelancer');
    expect(modelFor('MISC_Reliant_Kore')?.id).toBe('MISC_Reliant');
    expect(modelFor('MISC_Starlancer_TAC')?.id).toBe('MISC_Starlancer_TAC');
  });

  it('takes the model with the most matching words', () => {
    expect(matchModel('RSI_Constellation_Mk5_Centaurus_PU', IDS)).toBe('RSI_Constellation_Mk5_Centaurus');
  });
});
