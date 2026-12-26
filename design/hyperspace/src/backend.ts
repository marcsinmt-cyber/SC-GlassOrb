// Stands in for ui/src/lib/backend.ts in the preview: the panel is the real one, its data come from
// the made-up jump. Nothing is sent anywhere.
import type { LinkState, Settings, TapResult, ControlId } from '../../../ui/src/lib/types';
import * as real from '../../../ui/src/lib/backend';

export * from '../../../ui/src/lib/backend';

let onState: (state: LinkState) => void = () => {};
export const show = (state: LinkState) => onState(state);
export async function watchState(listener: (state: LinkState) => void) {
  onState = listener;
  return () => {};
}
export async function watchSettings(listener: (settings: Settings) => void) {
  listener({ ...real.DEFAULT_SETTINGS });
  return () => {};
}
export async function tapControl(control: ControlId): Promise<TapResult> {
  return { control, outcome: 'sent', requested: false, message: 'preview, nothing sent' };
}
