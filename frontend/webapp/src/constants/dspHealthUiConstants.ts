// Keys of dsp_health and dsp_errors in GET /api/state (ApiResponseKeys). They mirror
// src/audio/audio_engine_service (AudioEngineService.m_get_dsp_health, AudioEngineConstants KEY_*)
// and src/dsp_core/node_fault_state (NodeFaultState.m_to_dict, NodeFaultConstants KEY_*).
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
  /** PipelineFaultSummary.AUDITION_ID_SUFFIX: the copy of a filter that only the monitor hears. */
  static readonly MONITOR_COPY_MARK = ' (audition)';

  static LABEL_HEALTHY = 'All OK';
  static LABEL_DEGRADED = 'Filter problem';
  static LABEL_FAULTS = 'Errors';
  static readonly LABEL_WARNING = 'Notice'; // short, so that what is monitored stays readable beside it
  static readonly LABEL_NO_SOUND = 'No Sound';
  static BADGE_AUTO_BYPASS = 'SWITCHED OFF';
  static BADGE_FAULT = 'PROBLEM';
  static BADGE_RECOVERED = 'RECOVERED';
  static readonly MONITOR_COPY_WORDS = ' (monitor)';
  static readonly DIALOG_TITLE = 'What the app reports';
  static TOOLTIP_HEALTHY = 'All filters work.';
  static readonly TOOLTIP_WARNINGS = 'What the app warns about:';
  static readonly TOOLTIP_NO_SOUND = 'The sound could not start, so nobody hears you. Connect your microphone, or choose another one in Settings.';
  static TOOLTIP_UNKNOWN = 'The app did not report how the filters work.';
}
