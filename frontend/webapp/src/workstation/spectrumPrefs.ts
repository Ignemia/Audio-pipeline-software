// The two remembered choices of the live spectrum behind the equalizer (M-15). Both start on.
import { reactive } from 'vue';
import { localStore, readStored, writeStored, type TextStorage } from './safeStorage.ts';

export const SHOW_KEY = 'ra.eqSpectrum.show';
export const VIEW_AB_KEY = 'ra.eqSpectrum.viewAb';
const OFF = 'off';
const ON = 'on';

/** Where a choice is kept; the browser's storage or a test's. */
export type ChoiceStorage = Pick<TextStorage, 'getItem' | 'setItem'>;

/** A stored choice; on unless it was switched off, also when storage is missing or blocked. */
export function readChoice(key: string, storage: () => ChoiceStorage = localStore): boolean {
  return readStored(key, storage) !== OFF;
}

/** Remember a choice; false when storage is missing or blocked, and the choice then lasts for this page. */
export function writeChoice(key: string, on: boolean, storage: () => ChoiceStorage = localStore): boolean {
  return writeStored(key, on ? ON : OFF, storage);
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
