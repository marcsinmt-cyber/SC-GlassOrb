// The tablet connection on the PC's screen, for the SETUP page and the settings window.
import {
  closeTabletOffer, getTablets, nextTabletAddress, offerTablet, removeTablet, setTabletControls, setTabletsOn,
} from './backend';
import type { Tablets } from './types';

const REFRESH_MS = 1000;

export class TabletsModel {
  view = $state<Tablets | null>(null);
  /** What went wrong with the last button, or why tablets cannot connect. */
  problem = $state('');
  online = $derived(this.view?.devices.filter(({ connected }) => connected).length ?? 0);

  refresh = async () => {
    this.view = await getTablets();
  };

  async #run(action: () => Promise<void>) {
    this.problem = '';
    try {
      await action();
    } catch (error) {
      this.problem = String(error);
    }
    await this.refresh();
  }

  setOn = (on: boolean) =>
    this.#run(async () => {
      await setTabletsOn(on);
      if (on) await offerTablet();
    });
  newCode = () => this.#run(offerTablet);
  endCode = () => this.#run(closeTabletOffer);
  nextAddress = () => this.#run(nextTabletAddress);
  setControls = (id: string, controls: boolean) => this.#run(() => setTabletControls(id, controls));
  remove = (id: string) => this.#run(() => removeTablet(id));

  /** Keeps the view up to date (time left, who is connected). Returns the stop function. */
  watch = () => {
    void this.refresh();
    const timer = setInterval(() => void this.refresh(), REFRESH_MS);
    return () => clearInterval(timer);
  };
}

/** "482 913": easier to type from the screen. */
export const spaced = (code: string) => `${code.slice(0, 3)} ${code.slice(3)}`;
/** "1:44" */
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
