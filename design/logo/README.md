# App logo

An orb with a spaceship in orbit; the orbit is the engine trail of the ship. Idea by Martin, chosen from four drafts on 2026-12-24.
Own artwork: no game artwork, no CIG or manufacturer logo, no existing ship (Star Citizen Developer Terms).

## Files

| File | Use |
|---|---|
| `svg/icon-large.svg`, `icon-medium.svg`, `icon-small.svg` | App icon on a dark tile, readable on light and dark taskbars |
| `svg/mark-large.svg`, `mark-medium.svg`, `mark-small.svg` | The mark alone, in colour, for dark backgrounds |
| `svg/mark-glass.svg` | The mark with the shaded orb, for large sizes |
| `svg/mark-white.svg`, `mark-dark.svg` | One colour; use `mark-dark.svg` on light backgrounds |
| `../../apps/desktop/icons/icon.ico`, `icon.png` | App, installer and tray icon, 16 to 256 px |
| `../../ui/src/lib/Mark.svelte` | The mark in the panel and the settings window, in the colours of the theme |

## Rules

- Three drawings: large from 48 px, medium from 24 to 47 px, small up to 23 px. Smaller sizes have a thicker trail, a bigger and simpler ship and no shine.
- Colours: orb lavender `#d2ccf7`, trail and ship amber `#f5a033`, tile `#0c0c11`. In the panel the orb takes the accent colour and the ship the warning colour of the theme.
- Logo with name: typeface Oxanium, "SC GLASS" light and "ORB" bold, with "UNOFFICIAL FAN TOOL" below it.

## Changing it

`build_logo.py` holds the geometry and writes the SVG files and `Mark.svelte`; `render_icons.mjs` renders the icon files. Do not edit the output by hand.

```
pip install skia-pathops
python3 design/logo/build_logo.py out        # then copy out/*.svg to design/logo/svg/ and out/Mark.svelte to ui/src/lib/
node design/logo/render_icons.mjs design/logo/svg apps/desktop/icons   # needs Playwright with Chromium
```
