import type { HelpKey } from '../../constants/clarifications';
import type { NodeBaseState } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';

/** What a ParamSlider shows. */
export interface SliderSpec {
  /** Element id of the value readout. */
  id: string;
  label: string;
  /** Key of the help text; none means no help button. */
  help?: HelpKey;
  value: number;
  min: number;
  max: number;
  step: number;
  /** The value in words. */
  text: string;
}

/** A slider that writes one value of a node. */
export type NodeSliderSpec = SliderSpec & { key: string };

/** The slider of a node's value: `key` names the value it writes, `formatValue` how the value reads. */
export function nodeSlider(
  state: NodeBaseState,
  spec: Omit<NodeSliderSpec, 'value' | 'text'>,
  fallback: number,
  formatValue: (value: number) => string,
): NodeSliderSpec {
  const value = num(state[spec.key], fallback);
  return { ...spec, value, text: formatValue(value) };
}
