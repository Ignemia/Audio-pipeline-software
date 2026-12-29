// The sliders the input and the output dialog share.
import { IoUiConstants } from '../../constants/ioUiConstants';
import type { HelpKey } from '../../constants/clarifications';
import type { SliderSpec } from './sliderSpec';

/** The gain card of the input and of the output differ in the name and the help. */
export function gainSlider(label: string, help: HelpKey, gainDb: number): SliderSpec {
  return { id: 'ra-val-io-gain', label, help, value: gainDb, ...IoUiConstants.GAIN_SLIDER, text: `${gainDb} dB` };
}

/** How fast a changed gain is reached. */
export function smoothingSlider(smoothMs: number): SliderSpec {
  return {
    id: 'ra-val-io-smooth',
    label: 'Gain Smoothing Time (Zipper Guard)',
    help: 'io_smooth',
    value: smoothMs,
    ...IoUiConstants.SMOOTH_SLIDER,
    text: `${smoothMs.toFixed(1)} ms`,
  };
}
