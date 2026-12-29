// The ranges, defaults and keys below mirror the Python source and are changed there first:
//   src/dsp_nodes/gate/gate_constants (GateConstants)
/** Mirrors GateDetectMode in src/dsp_nodes/gate/enums.py. */
export type GateDetectMode = 'RMS' | 'Peak';

/** Noise gate: detector modes, room calibration and the close level of the Basic view. */
export class GateUiConstants {
  // GateDetectMode members
  static DETECT_MODE_RMS: GateDetectMode = 'RMS';
  static DETECT_MODE_PEAK: GateDetectMode = 'Peak';
  /** Waited on top of the calibration before its result is read. */
  static CALIBRATION_MARGIN_MS = 150;
  static MIN_THRESH_DB = -80;
  /** Basic view: the gate closes this far below where it opens. */
  static BASIC_HYSTERESIS_DB = 6;
}
