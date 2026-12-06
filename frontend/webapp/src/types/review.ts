export type TrackSide = 'A' | 'B';

export interface RecordingTake {
  recording_id: string;
  created_at?: string;
  duration_sec?: number;
  sample_rate?: number;
  frame_count?: number;
  input_device_name?: string;
  audition_label?: string;
  audition_mode?: string;
  selected_node_ids?: string[];
  environment_mode?: string;
  raw_peak_db?: number;
  raw_rms_db?: number;
  proc_peak_db?: number;
  proc_rms_db?: number;
  raw_url?: string;
  processed_url?: string;
  snapshot?: Record<string, unknown>;
}
