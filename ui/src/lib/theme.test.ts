import { describe, expect, it } from 'vitest';
import { baseTheme, shipTheme, themeFor, THEMES } from './theme';

const hornet = { manufacturer: 'Anvil Aerospace', className: 'ANVL_Hornet_F7C_Mk2' };
const cutlass = { manufacturer: 'Drake Interplanetary', className: 'DRAK_Cutlass_Black' };
const shiv = { manufacturer: "Grey's Market", className: 'GLSN_Shiv' };
const m80 = { manufacturer: 'Origin Jumpworks', className: 'ORIG_m80' };
const centaurus = { manufacturer: 'Roberts Space Industries', className: 'RSI_Constellation_Mk5_Centaurus' };

describe('theme', () => {
  it('finds the theme by the manufacturer text or the class prefix', () => {
    expect(shipTheme(hornet)).toBe('anvil');
    expect(shipTheme({ manufacturer: '', className: 'ANVL_Liberator' })).toBe('anvil');
    // Until Aegis has a theme of its own (I-052).
    expect(shipTheme({ manufacturer: 'Aegis Dynamics', className: 'AEGS_Gladius' })).toBe('anvil');
    expect(shipTheme(cutlass)).toBe('drake');
    expect(shipTheme({ manufacturer: '', className: 'DRAK_Corsair' })).toBe('drake');
    expect(shipTheme(shiv)).toBe('greys');
    expect(shipTheme({ manufacturer: 'Grey’s Market', className: '' })).toBe('greys');
    expect(shipTheme({ manufacturer: '', className: 'GLSN_Basher' })).toBe('greys');
    expect(shipTheme(m80)).toBe('origin');
    expect(shipTheme({ manufacturer: '', className: 'ORIG_300i' })).toBe('origin');
    expect(shipTheme(centaurus)).toBe('rsi');
  });

  it('shows the default theme for a manufacturer without a theme', () => {
    expect(shipTheme({ manufacturer: 'Simulator', className: 'SIM_DemoShip' })).toBe('rsi');
    expect(shipTheme({ manufacturer: 'Greycat Industrial', className: 'GRIN_ROC' })).toBe('rsi');
  });

  it("lets the Drake style sheet carry the Grey's Market theme, every other theme its own", () => {
    expect(THEMES.filter((theme) => baseTheme(theme.id) !== theme.id).map((theme) => theme.id)).toEqual(['greys']);
    expect(baseTheme('greys')).toBe('drake');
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
