// The sliders the input and the output dialog share.
import type { SliderSpec } from './sliderSpec';

/** The gain card of the input and of the output differ only in the name. */
export function gainSlider(label: string, gainDb: number): SliderSpec {
  return { id: 'val-io-gain', label, help: 'io_gain', value: gainDb, min: -24, max: 24, step: 0.5, text: `${gainDb} dB` };
}

/** How fast a changed gain is reached. */
export function smoothingSlider(smoothMs: number): SliderSpec {
  return {
    id: 'val-io-smooth',
    label: 'Gain Smoothing Time (Zipper Guard)',
    help: 'io_smooth',
    value: smoothMs,
    min: 0,
    max: 30,
    step: 0.5,
    text: `${smoothMs.toFixed(1)} ms`,
  };
}
