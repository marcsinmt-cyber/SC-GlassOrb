// A key that repeats while the finger stays on it, faster after a while: for values with a wide
// range. A short tap is one step.

const FIRST_MS = 400;
const NEXT_MS = 90;
/** From this repetition on, ten steps at a time. */
const FAST_AFTER = 15;

export function repeating(step: (times: number) => void) {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const stop = () => clearTimeout(timer);
  const start = (event: PointerEvent) => {
    (event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId);
    stop();
    step(1);
    let count = 0;
    const again = () => {
      count += 1;
      step(count > FAST_AFTER ? 10 : 1);
      timer = setTimeout(again, NEXT_MS);
    };
    timer = setTimeout(again, FIRST_MS);
  };
  return { start, stop };
}
