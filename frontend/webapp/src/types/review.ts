// GET /api/recordings take payload, as shown on the Compare page.
/** One node as a take saved it. */
export interface SnapshotNodeInfo {
  enabled?: boolean;
  params?: Record<string, unknown>;
}

/** One of the two recorded tracks: the raw microphone or what came out of the filters. */
export type ReviewTrack = 'raw' | 'proc';

/** One recorded take. */
export interface RecordingTake {
  recording_id: string;
  created_iso?: string;
  duration_sec?: number;
  sample_rate?: number;
  frame_count?: number;
  /** Why the take is not complete or ended without the user. */
  notice?: string;
  input_device_name?: string;
  audition_mode?: string;
  audition_label?: string;
  selected_node_ids?: string[];
  environment_mode?: string;
  raw_peak_dbfs?: number;
  raw_rms_dbfs?: number;
  proc_peak_dbfs?: number;
  proc_rms_dbfs?: number;
  peak_delta_db?: number;
  rms_delta_db?: number;
  raw_audio_url?: string;
  processed_audio_url?: string;
  node_params_snapshot?: Record<string, SnapshotNodeInfo>;
}
