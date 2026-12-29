import type { HelpKey } from '../../constants/clarifications';

/** What a RaParamSlider shows. */
export interface SliderSpec {
  /** Element id of the value readout. */
  id?: string;
  /** Element id of the slider. */
  inputId?: string;
  label: string;
  /** Key of the help text; none means no help button. */
  help?: HelpKey;
  value: number;
  min: number;
  max: number;
  step: number;
  /** The value is held at these when they are narrower than the ends of the slider. */
  lowest?: number;
  highest?: number;
  /** The value in words. */
  text: string;
  /** What a screen reader says instead of the label or of the value in words. */
  spokenLabel?: string;
  spokenText?: string;
  /** A long value stands below the name. */
  isTextBelow?: boolean;
}

/** A slider that writes one value of a node. */
export type NodeSliderSpec = SliderSpec & { key: string };

/** The names of the settings that are numbers. */
type NumberKey<S> = { [K in keyof S]: S[K] extends number ? K : never }[keyof S] & string;

/** The slider of a node's value: `key` names the value it writes, `formatValue` how the value reads. */
export function nodeSlider<S>(
  settings: S,
  spec: Omit<SliderSpec, 'value' | 'text'> & { key: NumberKey<S> },
  formatValue: (value: number) => string,
): NodeSliderSpec {
  const value = settings[spec.key] as number;
  return { ...spec, value, text: formatValue(value) };
}
