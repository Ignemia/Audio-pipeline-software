// Server-side output routing (Task 21-002A): master destination, server monitor, virtual inputs.
export type VirtualSource = 'auto' | 'user';
export type MonitorTarget = 'browser' | 'hardware';
export type SinkState = 'none' | 'streaming' | 'missing' | 'error';

export interface ServerAudioDevice {
  index: number;
  name: string;
  is_virtual?: boolean;
  virtual_source?: VirtualSource | null;
}

export interface SinkStatus {
  device: string;
  device_index: number;
  state: SinkState;
  message: string;
  drift_ppm: number;
  fill_ms: number;
  underruns: number;
  overruns: number;
  hard_skips?: number;
  /** True when reopening can help (failed open, stopped stream). Absent on servers before the 21-002A fixes. */
  retryable?: boolean;
}

export interface OutputRoutingPayload {
  master_output_device?: string;
  monitor_output_target?: MonitorTarget;
  monitor_device_name?: string;
  user_virtual_outputs?: string[];
}
