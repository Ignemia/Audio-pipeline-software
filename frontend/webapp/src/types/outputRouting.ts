// Server-side output routing (Task 21-002A): master destination, server monitor, virtual inputs.
/** Who said that a device is a virtual input: the app's detection or the user. */
export type VirtualSource = 'auto' | 'user';
/** Where the monitor plays: in this page, or on a device of the app. */
export type MonitorTarget = 'browser' | 'hardware';
/** Where the monitor plays; an empty device is the default output of that side. */
export interface MonitorChoice {
  target: MonitorTarget;
  device: string;
}

/** State of a stream into a device. */
export type SinkState = 'none' | 'streaming' | 'missing' | 'error';

/** An audio device of the computer the app runs on. */
export interface ServerAudioDevice {
  index: number;
  name: string;
  is_virtual?: boolean;
  virtual_source?: VirtualSource | null;
}

/** What the app reports about one of its output streams. */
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
  device_holes?: number;
  dropped_blocks?: number;
  failed_blocks?: number;
  failed_callbacks?: number;
  /** True when reopening can help (failed open, stopped stream). */
  retryable: boolean;
}

/** The parts of the output routing that a change can send. */
export interface OutputRoutingPayload {
  master_output_device?: string;
  monitor_output_target?: MonitorTarget;
  monitor_device_name?: string;
  user_virtual_outputs?: string[];
}
