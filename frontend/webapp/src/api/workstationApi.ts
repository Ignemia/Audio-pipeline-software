import { sharedHttpClient } from '@shared/api/HttpClient';
import type { ApiEnvelope } from '@shared/types/common';
import type { AudioDeviceItem, AuditionState, DspHealthState, EnvironmentState, GraphEdge } from '../types/pipeline';
import type { RecordingTake } from '../types/review';

export interface StateData {
  settings?: Record<string, unknown>;
  settings_status?: Record<string, unknown>;
  environment?: EnvironmentState;
  audition?: AuditionState;
  engine_config?: { buffer_size?: number; monitor_enabled?: boolean };
  is_recording?: boolean;
  recording_active?: boolean;
  recording_id?: string | null;
  dsp_health?: DspHealthState;
  dsp_errors?: Record<string, unknown>;
}

export interface DevicesData {
  inputs?: AudioDeviceItem[];
  outputs?: AudioDeviceItem[];
  playback_outputs?: AudioDeviceItem[];
  loopback?: AudioDeviceItem[];
}

export interface TelemetryData {
  output_peak_dbfs?: number;
  total_dsp_us?: number;
  nodes?: Record<string, Record<string, unknown>>;
}

export interface RecordingsListData {
  recordings?: RecordingTake[];
  count?: number;
}

export const workstationApi = {
  getHealth: (): Promise<ApiEnvelope> => sharedHttpClient.get('/api/health'),
  getDevices: (): Promise<ApiEnvelope<DevicesData>> => sharedHttpClient.get('/api/devices'),
  refreshDevices: (): Promise<ApiEnvelope<DevicesData>> => sharedHttpClient.post('/api/devices/refresh', {}),
  getState: (): Promise<ApiEnvelope<StateData>> => sharedHttpClient.get('/api/state'),
  getTelemetrySnapshot: (): Promise<ApiEnvelope<TelemetryData>> => sharedHttpClient.get('/api/telemetry/snapshot'),
  updateGlobal: (payload: Record<string, unknown>): Promise<ApiEnvelope> =>
    sharedHttpClient.put('/api/global', payload),
  updateLayout: (payload: Record<string, unknown>): Promise<ApiEnvelope> =>
    sharedHttpClient.put('/api/layout', payload),
  setMonitor: (enabled: boolean): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/monitor', { enabled }),
  setLoopback: (payload: { device_id?: string | number; enabled: boolean }): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/audio/loopback', payload),
  updateGraphEdges: (
    edges: Array<{ source_id: string; target_id: string; target_port: string }>
  ): Promise<ApiEnvelope> => sharedHttpClient.post('/api/graph/edges', { edges }),
  setAudition: (
    selected_node_ids: string[],
    mode: string | null = null
  ): Promise<ApiEnvelope> =>
    sharedHttpClient.post(
      '/api/audition',
      mode ? { selected_node_ids, mode } : { selected_node_ids }
    ),
  getNode: (nodeId: string): Promise<ApiEnvelope<{ params?: Record<string, unknown> }>> =>
    sharedHttpClient.get(`/api/nodes/${encodeURIComponent(nodeId)}`),
  updateNodeParams: (
    nodeId: string,
    payload: {
      params?: Record<string, unknown>;
      bypassed?: boolean;
      mode?: string;
      active_preset?: string | null;
    }
  ): Promise<ApiEnvelope> =>
    sharedHttpClient.put(`/api/nodes/${encodeURIComponent(nodeId)}`, payload),
  calibrateGateRoomFloor: (durationMs = 1500): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/nodes/gate/calibrate', { duration_ms: durationMs }),
  listRecordings: (): Promise<ApiEnvelope<RecordingsListData>> =>
    sharedHttpClient.get('/api/recordings'),
  startRecording: (nodeIds: string[] = []): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/recordings/start', { selected_node_ids: nodeIds }),
  stopRecording: (): Promise<ApiEnvelope<{ recording_id?: string }>> =>
    sharedHttpClient.post('/api/recordings/stop', {}),
  getSettings: (): Promise<ApiEnvelope<{ settings?: Record<string, unknown> }>> =>
    sharedHttpClient.get('/api/settings'),
  putSettings: (settings: Record<string, unknown>): Promise<ApiEnvelope> =>
    sharedHttpClient.put('/api/settings', { settings }),
  resetSettings: (): Promise<ApiEnvelope<{ settings?: Record<string, unknown> }>> =>
    sharedHttpClient.post('/api/settings/reset', {}),
  exportSettings: (): Promise<ApiEnvelope<{ settings?: Record<string, unknown> }>> =>
    sharedHttpClient.get('/api/settings/export'),
  importSettings: (rawJson: unknown): Promise<ApiEnvelope<{ settings?: Record<string, unknown> }>> =>
    sharedHttpClient.post('/api/settings/import', { settings: rawJson }),
  mapEdgesToPayload: (edges: GraphEdge[]): Array<{ source_id: string; target_id: string; target_port: string }> =>
    edges.map((e) => ({
      source_id: e.fromNode,
      target_id: e.toNode,
      target_port: e.toPin === 'pin-in-anc' ? 'anc' : 'main',
    })),
};
