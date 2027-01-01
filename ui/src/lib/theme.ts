// Which theme the panel shows. The RSI theme is the default; every other theme is a style sheet
// (theme-<id>.css) that data-theme="<id>" on the root element switches on.
//
// THEMES is the one list of themes: the automatic choice, the theme picker on the SETUP page and
// the settings window all read it. A new manufacturer needs an entry here, its style sheet, its
// id in ThemeName and in the enum Theme of the hub core.
import type { ThemeChoice, ThemeName } from './types';

type ShipInfo = { manufacturer: string; className: string };

export interface ThemeInfo {
  id: ThemeName;
  /** Short name on the buttons. */
  label: string;
  /** The ship's manufacturer text or class name of the ships that get this theme on auto. */
  manufacturer: RegExp;
  className: RegExp;
  /** Surface, accent and warning colour, shown in the picker. */
  colors: [string, string, string];
  /** The hyperspace effect of a quantum jump: space, tunnel, light, brightest light. */
  jump: [string, string, string, string];
  /** A theme that is another one with something added: that theme's style sheet carries it. */
  base?: ThemeName;
}

/** In alphabetical order, as the picker shows them. */
export const THEMES: ThemeInfo[] = [
  { id: 'anvil', label: 'ANVIL', manufacturer: /anvil|aegis/i, className: /^(ANVL|AEGS)_/i, colors: ['#0a4436', '#a6f7c6', '#e8cd62'], jump: ['#011110', '#05504a', '#25c79a', '#d8ffec'] },
  { id: 'drake', label: 'DRAKE', manufacturer: /drake/i, className: /^DRAK_/i, colors: ['#44453d', '#ffd0a0', '#ff9d69'], jump: ['#1a1106', '#43210a', '#a2561c', '#f7cd98'] },
  { id: 'greys', label: "GREY'S", manufacturer: /grey.?s market/i, className: /^(GLSN|GREY)_/i, colors: ['#44453d', '#ffd0a0', '#c04a36'], jump: ['#1a1106', '#43210a', '#a2561c', '#f7cd98'], base: 'drake' },
  { id: 'origin', label: 'ORIGIN', manufacturer: /origin/i, className: /^ORIG_/i, colors: ['#a32338', '#8fcbff', '#f6ec72'], jump: ['#08040c', '#5a0f22', '#d8475a', '#ffe9e2'] },
  { id: 'rsi', label: 'RSI', manufacturer: /roberts space/i, className: /^RSI_/i, colors: ['#47455f', '#d2ccf7', '#f5a033'], jump: ['#05050d', '#1a2478', '#6b7cff', '#e9e6ff'] },
];

/** The theme for ships of a manufacturer that has none yet, and before the first ship. */
export const DEFAULT_THEME: ThemeName = 'rsi';

export function themeLabel(id: ThemeName): string {
  return THEMES.find((theme) => theme.id === id)?.label ?? '';
}

export function jumpColors(id: ThemeName): readonly string[] {
  return (THEMES.find((theme) => theme.id === id) ?? THEMES[THEMES.length - 1]).jump;
}

/** The theme of the ship's manufacturer. */
export function shipTheme(ship: ShipInfo): ThemeName {
  const match = THEMES.find((theme) => theme.manufacturer.test(ship.manufacturer) || theme.className.test(ship.className));
  return match?.id ?? DEFAULT_THEME;
}

/**
 * The theme to show. A fixed choice wins. On auto it follows the manufacturer of the ship the
 * player is in; without a ship (on foot) the last theme stays, so the panel does not change its
 * look each time the player leaves the seat.
 */
export function themeFor(choice: ThemeChoice, ship: ShipInfo | null, last: ThemeName): ThemeName {
  if (choice !== 'auto') return choice;
  return ship === null ? last : shipTheme(ship);
}

/** The theme whose style sheet the root element carries: Grey's Market is the Drake theme with cables. */
export function baseTheme(id: ThemeName): ThemeName {
  return THEMES.find((theme) => theme.id === id)?.base ?? id;
}

export function applyTheme(theme: ThemeName) {
  const { dataset } = document.documentElement;
  dataset.theme = baseTheme(theme);
  dataset.variant = theme;
}
