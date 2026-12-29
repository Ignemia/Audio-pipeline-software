// Also mirrors src/audio/audio_engine_service (AudioEngineService.m_get_dsp_health) and
// src/dsp_core/node_fault_state (NodeFaultState.m_to_dict).
// GET /api/state dsp_health + dsp_errors payload keys (AudioEngineService.get_dsp_health,
// AudioEngineConstants KEY_*, ApiResponseKeys, NodeFaultConstants KEY_*).
export class DspHealthUiConstants {
  static HEALTH_KEY = 'dsp_health';
  static ERRORS_KEY = 'dsp_errors';
  static KEY_DEGRADED = 'degraded';
  static KEY_CONSECUTIVE = 'consecutive_errors';
  static KEY_BYPASSED_NODES = 'bypassed_nodes';
  static KEY_FAILING_NODES = 'failing_nodes';
  static KEY_FAULTED_NODES = 'faulted_nodes';
  static KEY_ERROR_COUNT = 'count';
  static readonly KEY_LAST_ERROR = 'last_error';
  static readonly KEY_NODE_ID = 'node_id';
  static readonly KEY_TOTAL_FAILURES = 'total_failures';
  static readonly KEY_ACTIVE = 'active';

  static LABEL_HEALTHY = 'DSP Healthy';
  static LABEL_DEGRADED = 'DSP Degraded';
  static LABEL_FAULTS = 'DSP Faults';
  static readonly LABEL_NO_SOUND = 'No Sound';
  static BADGE_AUTO_BYPASS = 'AUTO-BYPASS';
  static BADGE_FAULT = 'FAULT';
  static BADGE_RECOVERED = 'RECOVERED';
  static TOOLTIP_HEALTHY = 'All nodes work.';
  static readonly TOOLTIP_NO_SOUND = 'The sound could not start, so nobody hears you. Connect your microphone, or choose another one in Settings.';
  static TOOLTIP_UNKNOWN = 'The app did not report how the nodes work.';
}
