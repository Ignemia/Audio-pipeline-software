/** What a ParamSlider shows. */
export interface SliderSpec {
  /** Element id of the value readout. */
  id: string;
  label: string;
  /** Key of the help text; none means no help button. */
  help?: string;
  value: number;
  min: number;
  max: number;
  step: number;
  /** The value in words. */
  text: string;
}
