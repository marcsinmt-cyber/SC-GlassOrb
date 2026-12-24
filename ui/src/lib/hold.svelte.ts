// Hold to confirm: `onconfirm` runs once, after the finger stayed on the button for `ms`.
// Lifting or sliding off earlier cancels.

export class Hold {
  /** 0 to 1 while the finger is on the button. */
  progress = $state(0);
  #frame: number | null = null;
  #ms: number;
  #onconfirm: () => void;

  constructor(ms: number, onconfirm: () => void) {
    this.#ms = ms;
    this.#onconfirm = onconfirm;
  }

  start = (event: PointerEvent) => {
    if (this.#frame !== null) return;
    (event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId);
    const begin = performance.now();
    const step = (now: number) => {
      this.progress = Math.max(0, Math.min(1, (now - begin) / this.#ms));
      if (this.progress >= 1) {
        this.cancel();
        this.#onconfirm();
      } else {
        this.#frame = requestAnimationFrame(step);
      }
    };
    this.#frame = requestAnimationFrame(step);
  };

  cancel = () => {
    if (this.#frame !== null) cancelAnimationFrame(this.#frame);
    this.#frame = null;
    this.progress = 0;
  };
}
