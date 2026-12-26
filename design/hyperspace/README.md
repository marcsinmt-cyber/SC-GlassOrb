# Hyperspace effect, draft (idea I-043)

A preview of the quantum jump effect: stars that stretch into streaks and a tunnel of light. It is **not part of the
app**. The preview shows the real panel from `ui/src` with the effect on top and a made-up jump as its data.

- `src/tunnel.ts` – the effect itself (one WebGL2 canvas, no packages). Input: phase, speed, progress, strength, colours.
- `src/jump.ts` – the made-up jump, 27 s, shaped like the recording of 2026-12-20.
- `src/main.ts`, `src/preview.css`, `index.html` – the preview page, its two layouts and its buttons.
- `src/backend.ts` – stands in for `ui/src/lib/backend.ts`; nothing is sent.

Build it as one HTML file (`dist/index.html`), with the packages of `ui/` installed:

```
cd ui
npx vite build --config ../design/hyperspace/vite.config.mjs
```

`dist/index.html?film` stops the clock; `film(dt)` in the console moves it on (used for the videos).

Own artwork: everything is computed, no game artwork is used.
