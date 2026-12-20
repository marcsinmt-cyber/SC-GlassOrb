// Own drawings on a 24 px grid with a 2 px stroke (UI concept section 6). No game artwork.
const SHIELD = 'M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z';

export const ICONS = {
  gear: '<path d="M6 3h12M12 3v10M12 9l5-6"/><circle cx="12" cy="17" r="4"/>',
  vtol: '<path d="M3 7h18M7 7v5M17 7v5M4.5 16l2.5 3 2.5-3M14.5 16l2.5 3 2.5-3"/>',
  lights: '<path d="M10 6a6 6 0 0 0 0 12zM14 8h6M14 12h7M14 16h6"/>',
  coupled: '<circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/>',
  gSafe: `<path d="${SHIELD}"/><text x="12" y="15.5" text-anchor="middle" font-size="9" font-weight="700" fill="currentColor" stroke="none">G</text>`,
  esp: '<path d="M5 20h14M12 20V9"/><circle cx="12" cy="6" r="3"/>',
  speedLimiter: '<path d="M4 17a8 8 0 1 1 16 0M12 17l4-6M3 21h18"/>',
  gravityComp: '<path d="M3 21c5-4 13-4 18 0M12 3v10M8 9l4 4 4-4"/>',
  proxAssist: '<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><rect x="9" y="9" width="6" height="6"/>',
  power: '<path d="M12 3v8M7.5 6.5a7.5 7.5 0 1 0 9 0"/>',
  engines: '<path d="M8 3h8l2 8H6zM9 15v3M12 15v6M15 15v3"/>',
  shields: `<path d="${SHIELD}"/>`,
  weapons: '<circle cx="12" cy="12" r="6"/><path d="M12 2v7M12 15v7M2 12h7M15 12h7"/>',
  quantum: '<circle cx="12" cy="12" r="2.5"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>',
  gimbals: '<circle cx="12" cy="9" r="4"/><path d="M12 2v3M12 13v4M8 21l4-4 4 4M5 21h14"/>',
  pip: '<circle cx="9" cy="15" r="5"/><circle cx="18" cy="6" r="1.6" fill="currentColor" stroke="none"/><path d="M13 11l3-3"/>',
  stagger: '<path d="M3 7h9M12 12h9M3 17h9"/>',
} as const;

export type IconName = keyof typeof ICONS;
