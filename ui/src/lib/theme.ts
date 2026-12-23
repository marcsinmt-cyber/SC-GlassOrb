// Which theme the panel shows. The RSI theme is the default; the Anvil theme (theme-anvil.css)
// is switched on by data-theme="anvil" on the root element.
import type { ThemeChoice } from './types';

export type ThemeName = 'rsi' | 'anvil';

type ShipInfo = { manufacturer: string; className: string };

/** Anvil ships: the manufacturer text names Anvil, or the class name has Anvil's prefix. */
export function isAnvil(ship: ShipInfo): boolean {
  return /anvil/i.test(ship.manufacturer) || /^ANVL_/i.test(ship.className);
}

/**
 * The theme to show. A fixed choice wins. On auto it follows the manufacturer of the ship the
 * player is in; without a ship (on foot) the last theme stays, so the panel does not change its
 * look each time the player leaves the seat.
 */
export function themeFor(choice: ThemeChoice, ship: ShipInfo | null, last: ThemeName): ThemeName {
  if (choice !== 'auto') return choice;
  if (ship === null) return last;
  return isAnvil(ship) ? 'anvil' : 'rsi';
}

export function applyTheme(theme: ThemeName) {
  document.documentElement.dataset.theme = theme;
}
