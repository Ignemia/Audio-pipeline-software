import { sharedHttpClient } from '@shared/api/HttpClient';
import type { ApiEnvelope } from '@shared/types/common';
import type { AudioDeviceItem, AuditionState, DspHealthState, GraphEdge } from '../types/pipeline';
import type { RecordingTake } from '../types/review';

export interface StateEnvelope extends ApiEnvelope {
  settings?: Record<string, unknown>;
  environment?: Record<string, unknown>;
  audition?: AuditionState;
  monitor_active?: boolean;
  recording_active?: boolean;
  recording_id?: string | null;
  dsp_health?: DspHealthState;
  dsp_errors?: Record<string, unknown>;
}

export interface DevicesEnvelope extends ApiEnvelope {
  inputs?: AudioDeviceItem[];
  outputs?: AudioDeviceItem[];
  loopback?: AudioDeviceItem[];
  playback?: AudioDeviceItem[];
}

export const workstationApi = {
  getHealth: (): Promise<ApiEnvelope> => sharedHttpClient.get('/api/health'),
  getDevices: (): Promise<DevicesEnvelope> => sharedHttpClient.get('/api/devices'),
  refreshDevices: (): Promise<DevicesEnvelope> => sharedHttpClient.post('/api/devices/refresh', {}),
  getState: (): Promise<StateEnvelope> => sharedHttpClient.get('/api/state'),
  getTelemetrySnapshot: (): Promise<ApiEnvelope> => sharedHttpClient.get('/api/telemetry/snapshot'),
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
  listRecordings: (): Promise<{ success: boolean; recordings?: RecordingTake[]; count?: number }> =>
    sharedHttpClient.get('/api/recordings'),
  startRecording: (nodeIds: string[] = []): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/recordings/start', { selected_node_ids: nodeIds }),
  stopRecording: (): Promise<ApiEnvelope> => sharedHttpClient.post('/api/recordings/stop', {}),
  getSettings: (): Promise<ApiEnvelope> => sharedHttpClient.get('/api/settings'),
  putSettings: (settings: Record<string, unknown>): Promise<ApiEnvelope> =>
    sharedHttpClient.put('/api/settings', { settings }),
  resetSettings: (): Promise<ApiEnvelope> => sharedHttpClient.post('/api/settings/reset', {}),
  exportSettings: (): Promise<ApiEnvelope> => sharedHttpClient.get('/api/settings/export'),
  importSettings: (rawJson: unknown): Promise<ApiEnvelope> =>
    sharedHttpClient.post('/api/settings/import', { settings: rawJson }),
  mapEdgesToPayload: (edges: GraphEdge[]): Array<{ source_id: string; target_id: string; target_port: string }> =>
    edges.map((e) => ({
      source_id: e.fromNode,
      target_id: e.toNode,
      target_port: e.toPin === 'pin-in-anc' ? 'anc' : 'main',
    })),
};
