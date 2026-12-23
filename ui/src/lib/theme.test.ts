import { describe, expect, it } from 'vitest';
import { isAnvil, themeFor } from './theme';

const hornet = { manufacturer: 'Anvil Aerospace', className: 'ANVL_Hornet_F7C_Mk2' };
const centaurus = { manufacturer: 'Roberts Space Industries', className: 'RSI_Constellation_Mk5_Centaurus' };

describe('theme', () => {
  it('knows Anvil ships by the manufacturer text or the class prefix', () => {
    expect(isAnvil(hornet)).toBe(true);
    expect(isAnvil({ manufacturer: '', className: 'ANVL_Liberator' })).toBe(true);
    expect(isAnvil(centaurus)).toBe(false);
    expect(isAnvil({ manufacturer: 'Simulator', className: 'SIM_DemoShip' })).toBe(false);
  });

  it('follows the ship on auto and keeps the last theme without a ship', () => {
    expect(themeFor('auto', hornet, 'rsi')).toBe('anvil');
    expect(themeFor('auto', centaurus, 'anvil')).toBe('rsi');
    expect(themeFor('auto', null, 'anvil')).toBe('anvil');
    expect(themeFor('auto', null, 'rsi')).toBe('rsi');
  });

  it('a fixed choice wins over the ship', () => {
    expect(themeFor('rsi', hornet, 'anvil')).toBe('rsi');
    expect(themeFor('anvil', centaurus, 'rsi')).toBe('anvil');
    expect(themeFor('anvil', null, 'rsi')).toBe('anvil');
  });
});
