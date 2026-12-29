// The names of the values the gates and the pipeline ends report, spelled as the *_telemetry_keys
// of src/dsp_nodes have them. Those of the other nodes are the TELEM_ constants of their UiConstants files.

export const GATE_TELEMETRY = {
  state: 'gate_state',
  inputEnvDbfs: 'input_env_dbfs',
  gainReductionDb: 'gain_reduction_db',
  ambientFloorDbfs: 'ambient_floor_dbfs',
  effectiveOpenThreshDb: 'effective_open_thresh_db',
  effectiveCloseThreshDb: 'effective_close_thresh_db',
  isCalibrating: 'is_calibrating',
  calibrationResult: 'calibration_result',
} as const;

export const SPEECH_GATE_TELEMETRY = {
  probability: 'speech_probability',
  isActive: 'speech_active',
  state: 'vad_state',
  backend: 'vad_backend',
  decisionLatencyMs: 'vad_decision_latency_ms',
  inferenceUs: 'vad_inference_us',
  hasFault: 'vad_fault',
  isModelLoaded: 'model_loaded',
  warmupRemaining: 'warmup_remaining',
  isOnsetAtRisk: 'onset_clip_risk',
  inputLevelDbfs: 'input_level_dbfs',
  isLevelGateOpen: 'level_gate_open',
} as const;

/** Input and output. */
export const IO_TELEMETRY = {
  dcOffset: 'dc_offset_est',
  clippedSamples: 'clipped_samples',
  isClipping: 'is_clipping',
  isCapEngaged: 'cap_engaged',
  headroomDb: 'headroom_db',
} as const;
