// The two remembered choices of the live spectrum behind the equalizer (M-15). Both start on.
import { reactive } from 'vue';

export const SHOW_KEY = 'ra.eqSpectrum.show';
export const VIEW_AB_KEY = 'ra.eqSpectrum.viewAb';
const OFF = 'off';
const ON = 'on';

/** Where a choice is kept; the browser's storage or a test's. */
export type ChoiceStorage = Pick<Storage, 'getItem' | 'setItem'>;

/** The storage of this browser; reading it may throw when it is blocked. */
const browserStorage = (): ChoiceStorage => window.localStorage;

/** A stored choice; on unless it was switched off, also when storage is missing or blocked. */
export function readChoice(key: string, storage: () => ChoiceStorage = browserStorage): boolean {
  try {
    return storage().getItem(key) !== OFF;
  } catch {
    return true;
  }
}

/** Remember a choice; false when storage is missing or blocked, and the choice then lasts for this page. */
export function writeChoice(key: string, on: boolean, storage: () => ChoiceStorage = browserStorage): boolean {
  try {
    storage().setItem(key, on ? ON : OFF);
    return true;
  } catch {
    return false;
  }
}

export const spectrumPrefs = reactive({
  showSpectrum: readChoice(SHOW_KEY),
  viewAb: readChoice(VIEW_AB_KEY),
});

/** Show or hide the spectrum; true when the choice was remembered. */
export function toggleShowSpectrum(): boolean {
  spectrumPrefs.showSpectrum = !spectrumPrefs.showSpectrum;
  return writeChoice(SHOW_KEY, spectrumPrefs.showSpectrum);
}

/** Show or hide the level before the equalizer; true when the choice was remembered. */
export function toggleViewAb(): boolean {
  spectrumPrefs.viewAb = !spectrumPrefs.viewAb;
  return writeChoice(VIEW_AB_KEY, spectrumPrefs.viewAb);
}
