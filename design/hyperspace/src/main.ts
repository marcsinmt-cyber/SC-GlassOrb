import { mount, flushSync } from 'svelte';
import '../../../ui/src/lib/theme.css';
import '../../../ui/src/lib/theme-anvil.css';
import '../../../ui/src/lib/theme-drake.css';
import './preview.css';
import App from '../../../ui/src/panel/App.svelte';
import { show } from './backend';
import { LENGTH, moment, type ShipId } from './jump';
import { Tunnel, type Colors } from './tunnel';

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number];
const palette = (space: string, deep: string, mid: string, hot: string): Colors => ({ space: rgb(space), deep: rgb(deep), mid: rgb(mid), hot: rgb(hot) });
const COLORS: Record<ShipId, Colors> = {
  rsi: palette('#05050d', '#1a2478', '#6b7cff', '#e9e6ff'),
  anvil: palette('#011110', '#05504a', '#25c79a', '#d8ffec'),
  drake: palette('#1a1106', '#43210a', '#b9611f', '#ffd8a6'),
};

type Variant = 'centre' | 'whole' | 'none';
const view = { variant: 'whole' as Variant, ship: 'rsi' as ShipId, strength: 0.7, time: 0, running: true };

mount(App, { target: document.getElementById('app')! });
(document.querySelector('nav .tab:nth-child(2)') as HTMLElement).click();

const canvas = document.createElement('canvas');
canvas.className = 'fx';
canvas.setAttribute('aria-hidden', 'true');
let tunnel: Tunnel | null = null;
try {
  tunnel = new Tunnel(canvas, COLORS.rsi);
} catch {
  document.getElementById('nogl')!.hidden = false;
}

/** Puts the canvas where the variant wants it. The pages come and go with the tabs. */
function place() {
  const root = document.querySelector<HTMLElement>('.root')!;
  const quantumPage = !!document.querySelector('.zone-centre .travel');
  // Drake's panel is metal: it does not turn into glass, there the picture tube shows the jump.
  const tube = view.variant === 'whole' && view.ship === 'drake';
  const variant = tube ? 'centre' : view.variant;
  document.documentElement.dataset.fx = variant;
  const host =
    variant === 'whole' ? root
    : variant === 'none' ? null
    : quantumPage || tube ? document.querySelector<HTMLElement>('.zone-centre > section')
    : document.querySelector<HTMLElement>('.zone-third > section:has(.qrow)');
  if (!host) return canvas.remove();
  if (canvas.parentElement !== host) host.prepend(canvas);
  if (!tunnel) return;
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  const scale = Math.min(1.5, (root.getBoundingClientRect().width / 1920) * devicePixelRatio);
  const [cw, ch] = [Math.round(w * scale), Math.round(h * scale)];
  if (canvas.width !== cw || canvas.height !== ch) Object.assign(canvas, { width: cw, height: ch });
  if (variant === 'whole') {
    tunnel.centre = [974 / 1920, 0.5];
    tunnel.unit = 430;
  } else {
    tunnel.centre = quantumPage || tube ? [0.5, 0.515] : [0.5, 0.5];
    tunnel.unit = quantumPage || tube ? 330 : 120;
  }
}

function frame(dt: number, draw = true) {
  view.time = (view.time + dt) % LENGTH;
  const now = moment(view.time, view.ship);
  show(now.state);
  flushSync();
  place();
  if (!tunnel) return;
  tunnel.colors = COLORS[view.ship];
  tunnel.step(dt, { ...now, strength: view.strength });
  document.documentElement.style.setProperty('--fx', view.variant === 'none' ? '0' : tunnel.amount.toFixed(3));
  if (draw && view.variant !== 'none') tunnel.draw();
}

for (const group of document.querySelectorAll<HTMLElement>('#bar [data-set]')) {
  group.addEventListener('click', (event) => {
    const button = (event.target as HTMLElement).closest('button');
    if (!button) return;
    const key = group.dataset.set!;
    if (key === 'strength') view.strength = Number(button.value);
    if (key === 'ship') view.ship = button.value as ShipId;
    if (key === 'variant') view.variant = button.value as Variant;
    for (const other of group.querySelectorAll('button')) other.setAttribute('aria-pressed', String(other === button));
  });
}
document.getElementById('again')!.onclick = () => (view.time = 1.5);
document.getElementById('hide')!.onclick = () => document.body.classList.toggle('bare');

let last = 0;
function loop(now: number) {
  if (!view.running) return;
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  frame(dt);
  requestAnimationFrame(loop);
}

// For filming: `?film` stops the clock, `film(dt)` moves it on.
if (location.search.includes('film')) {
  view.running = false;
  Object.assign(window, { film: frame, view });
} else {
  requestAnimationFrame((now) => ((last = now), loop(now)));
}
