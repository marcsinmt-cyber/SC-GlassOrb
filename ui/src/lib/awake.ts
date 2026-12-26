// Keeps the tablet's screen on. Browsers offer that only on encrypted pages. Over plain HTTP a small
// silent video that keeps playing does the same on iPads (the way of the NoSleep library); whether
// it holds on every iPad is not certain, so the start page also names the iPad's own setting.
import video from './assets/awake.mp4?inline';

let started = false;

/** Call this from a tap: browsers start nothing by themselves. */
export function keepAwake(): void {
  if (started) return;
  started = true;
  if ('wakeLock' in navigator) {
    // The browser ends the lock whenever the page is hidden.
    const lock = () => void navigator.wakeLock.request('screen').catch(() => {});
    document.addEventListener('visibilitychange', () => document.hidden || lock());
    lock();
    return;
  }
  const player = document.createElement('video');
  player.src = video;
  player.playsInline = true;
  player.setAttribute('aria-hidden', 'true');
  // Safari counts only a video that is on the page, and not one that repeats by itself (`loop`).
  player.style.cssText = 'position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0.01;pointer-events:none';
  player.addEventListener('timeupdate', () => {
    if (player.currentTime > 2) player.currentTime = Math.random();
  });
  document.body.append(player);
  const play = () => void player.play().catch(() => {});
  document.addEventListener('visibilitychange', () => document.hidden || play());
  // After a call or another app's sound it needs a new tap.
  document.addEventListener('pointerup', () => player.paused && play());
  play();
}

/** Opened from the home screen: the page fills the screen without the browser's bars. */
export const fromHomeScreen = () =>
  matchMedia('(display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true;

/** Full screen, on or off. Call this from a tap. */
export function setFullScreen(on: boolean): void {
  if (on) void document.documentElement.requestFullscreen?.().catch(() => {});
  else if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
}
