// The ranges, defaults and keys below mirror the Python source and are changed there first:
//   src/dsp_nodes/aec/aec_parameter_config (Basic macros)
/** Echo canceller, Basic view: what one strength (percent) stands for. */
export class AecMacroUiConstants {
  static DEFAULT_STRENGTH_PCT = 75;
  static STEP_SIZE_BASE = 0.1;
  static STEP_SIZE_SPAN = 0.45;
  static RES_DEPTH_SPAN_DB = 22.0;
  static DTD_BASE = 0.45;
  static DTD_SPAN = 0.3;
}
