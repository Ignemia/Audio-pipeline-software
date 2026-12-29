/** `engine_status` of GET /api/state; mirrors AudioEngineStatus in src/audio/enums.py. */
export type EngineStatus =
  | 'NOT_INITIATED'
  | 'STARTING'
  | 'RUNNING'
  | 'RECONFIGURING'
  | 'STOPPING'
  | 'STOPPED'
  | 'ERROR'
  | 'INPUT_LOST';

/** The status while the app waits for a lost microphone to come back. */
export const ENGINE_INPUT_LOST: EngineStatus = 'INPUT_LOST';
