import { reactive, ref } from 'vue';
import { cloneDeep, debounce } from 'lodash-es';
import { workstationApi } from '../api/workstationApi';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/MonitorRingWorklet';
import {
  ALL_CANVAS_NODES,
  CANONICAL_MAIN_CHAIN,
  SETTINGS_SCHEMA_FALLBACK_VERSION,
  createDefaultGlobalState,
  createDefaultGraphEdges,
  createDefaultNodePositions,
  createDefaultNodeStates,
} from '../constants/pipelineDefaults';
import { OVERARCHING_PRESETS } from '../constants/presets';
import type {
  AudioDeviceItem,
  AuditionState,
  DspHealthState,
  EnvironmentState,
  GraphEdge,
  HardwareTier,
  NodeBaseState,
  NodeId,
  SettingsImportReport,
} from '../types/pipeline';
import { kahnSortNodeIds } from './usePinWiring';

const nodeStates = reactive(createDefaultNodeStates());
const globalState = reactive(createDefaultGlobalState());
const nodePositions = reactive(createDefaultNodePositions());
const activeNodes = reactive<Set<NodeId>>(new Set(['input', 'aec', 'gate', 'denoise', 'hpf', 'comp', 'eq', 'limiter', 'output']));
const graphEdges = ref<GraphEdge[]>(createDefaultGraphEdges());

const online = ref(false);
const statusText = ref('Connecting...');
const monitorActive = ref(false);
const recordingActive = ref(false);
const recordingCount = ref(0);
const recordingElapsedSec = ref(0);
const latestRecordingId = ref<string | null>(null);
const keepAecOnMonitor = ref(true);
const echoBurstPlaying = ref(false);

const environment = reactive<EnvironmentState>({
  mode: 'full_workstation',
  label: 'Full Workstation',
  implemented_only: false,
  implemented_nodes: [],
  locked_nodes: [],
});

const audition = reactive<AuditionState>({
  mode: 'output',
  selected_node_ids: ['output'],
});

const dspHealth = ref<DspHealthState | null>(null);
const telemetry = ref<Record<string, Record<string, unknown>>>({});
const inputDevices = ref<AudioDeviceItem[]>([]);
const playbackOutputs = ref<AudioDeviceItem[]>([]);
const loopbackDevices = ref<AudioDeviceItem[]>([]);

const activeNodeModal = ref<NodeId | null>(null);
const tempNodeState = ref<NodeBaseState | null>(null);
const nodeModalSnapshot = ref<NodeBaseState | null>(null);
const globalModalOpen = ref(false);
const importReport = ref<SettingsImportReport | null>(null);
const settingsSchemaVersion = ref(SETTINGS_SCHEMA_FALLBACK_VERSION);

const toastState = reactive<{
  visible: boolean;
  message: string;
  variant: 'info' | 'success' | 'error';
  linkHref: string;
  linkLabel: string;
}>({ visible: false, message: '', variant: 'info', linkHref: '', linkLabel: '' });

const player = new BrowserAudioMonitorPlayer();
const burstPlayer = new AecEchoTestBurstPlayer((p) => {
  echoBurstPlaying.value = p;
});

let telemetryTimer: number | null = null;
let healthTimer: number | null = null;
let recTimer: number | null = null;
let toastTimer: number | null = null;

export function showToast(
  message: string,
  variant: 'info' | 'success' | 'error' = 'info',
  durationMs = 3400,
  linkHref = '',
  linkLabel = ''
): void {
  toastState.message = message;
  toastState.variant = variant;
  toastState.linkHref = linkHref;
  toastState.linkLabel = linkLabel;
  toastState.visible = true;
  if (toastTimer !== null) window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toastState.visible = false;
  }, durationMs);
}

export function isNodeLocked(id: NodeId): boolean {
  return Boolean(environment.implemented_only && environment.locked_nodes.includes(id));
}

function fromDomId(domId: string): NodeId {
  const s = domId.startsWith('node-') ? domId.slice(5) : domId;
  return s.replace(/-/g, '_') as NodeId;
}

export function computeMasterWiredNodes(): NodeId[] {
  const active = Array.from(activeNodes).filter((id) => !isNodeLocked(id));
  const sorted = kahnSortNodeIds(active, graphEdges.value);
  return sorted.length > 0 ? sorted : CANONICAL_MAIN_CHAIN.filter((id) => activeNodes.has(id) && !isNodeLocked(id));
}

export function getAppliedMonitorNodes(): NodeId[] {
  if (audition.selected_node_ids.length === 1 && audition.selected_node_ids[0] === 'output') {
    return computeMasterWiredNodes();
  }
  return audition.selected_node_ids.filter((id) => activeNodes.has(id as NodeId)) as NodeId[];
}

function applyHydratedSettings(settings: Record<string, unknown>): void {
  const sv = settings.schema_version;
  if (typeof sv === 'number' && sv > 0) settingsSchemaVersion.value = sv;
  const g = (settings.global as Record<string, unknown> | undefined) ?? {};
  if (g.app_mode === 'basic' || g.app_mode === 'adv') globalState.appMode = g.app_mode;
  if (typeof g.active_overarching === 'string' && g.active_overarching) globalState.activeOverarching = g.active_overarching;
  if (g.hardware_tier === 'budget' || g.hardware_tier === 'mid' || g.hardware_tier === 'high') {
    globalState.hardwareTier = g.hardware_tier;
  }
  if (typeof g.buffer_size === 'number' || typeof g.buffer_size === 'string') globalState.buffer = String(g.buffer_size);
  if (typeof g.input_device_name === 'string' && g.input_device_name) globalState.mic = g.input_device_name;
  if (typeof g.input_device_index === 'number') globalState.inputDeviceIndex = g.input_device_index;
  if (typeof g.monitor_device_name === 'string' && g.monitor_device_name) globalState.phones = g.monitor_device_name;

  const nodes = (settings.nodes as Record<string, Record<string, unknown>> | undefined) ?? {};
  for (const [nid, saved] of Object.entries(nodes)) {
    const key = nid as NodeId;
    if (!nodeStates[key] || !saved) continue;
    if (saved.params && typeof saved.params === 'object') Object.assign(nodeStates[key], cloneDeep(saved.params));
    nodeStates[key].mode = saved.mode === 'adv' ? 'adv' : 'basic';
    nodeStates[key].bypassed = Boolean(saved.bypassed);
    nodeStates[key]._activePreset = typeof saved.active_preset === 'string' ? saved.active_preset : null;
  }

  const graphSec = (settings.graph as Record<string, unknown> | undefined) ?? {};
  if (Array.isArray(graphSec.active_nodes) && graphSec.active_nodes.length > 0) {
    activeNodes.clear();
    for (const nid of graphSec.active_nodes) activeNodes.add(nid as NodeId);
  }
  if (Array.isArray(graphSec.edges)) {
    graphEdges.value = (graphSec.edges as Array<Record<string, string>>).map((edge, idx) => ({
      id: `hydrated_${idx + 1}`,
      fromNode: edge.source_id as NodeId,
      fromPin: 'pin-out',
      toNode: edge.target_id as NodeId,
      toPin: edge.target_port === 'anc' ? 'pin-in-anc' : 'pin-in',
      isAnc: edge.target_port === 'anc' || edge.source_id === 'anc_input',
    }));
  }
  const layoutSec = (settings.layout as Record<string, Record<string, { x: number; y: number }>> | undefined) ?? {};
  if (layoutSec.node_positions) {
    for (const [domId, pos] of Object.entries(layoutSec.node_positions)) {
      const nid = fromDomId(domId);
      if (nodePositions[nid] && typeof pos?.x === 'number' && typeof pos?.y === 'number') {
        nodePositions[nid] = { x: pos.x, y: pos.y };
      }
    }
  }
}

export function useWorkstationStore() {
  const scheduleNodePreview = debounce(async (nodeId: NodeId, st: NodeBaseState): Promise<void> => {
    if (!online.value) return;
    const cleanParams: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(st)) {
      if (k !== 'mode' && k !== 'bypassed' && k !== '_activePreset') cleanParams[k] = v;
    }
    try {
      await workstationApi.updateNodeParams(nodeId, {
        params: cleanParams,
        bypassed: Boolean(st.bypassed),
        mode: st.mode ?? globalState.appMode,
        active_preset: st._activePreset ?? null,
      });
    } catch { /* silent preview debounced */ }
  }, 50);

  async function initWorkstation(): Promise<void> {
    if (window.location.protocol === 'file:') {
      statusText.value = 'Offline Mockup';
      return;
    }
    try {
      const health = await workstationApi.getHealth();
      if (!health.success) throw new Error('unhealthy');
      online.value = true;
      statusText.value = 'Backend Connected';
      const [devRes, stateRes, recRes] = await Promise.all([
        workstationApi.getDevices(),
        workstationApi.getState(),
        workstationApi.listRecordings(),
      ]);
      const devData = devRes.data ?? {};
      inputDevices.value = devData.inputs ?? [];
      playbackOutputs.value = devData.playback_outputs ?? devData.outputs ?? [];
      loopbackDevices.value = devData.loopback ?? devData.playback_outputs ?? [];

      const stData = stateRes.data ?? {};
      if (stData.engine_config?.buffer_size) {
        globalState.buffer = String(stData.engine_config.buffer_size);
      }
      if (stData.environment) Object.assign(environment, stData.environment);
      if (stData.settings) applyHydratedSettings(stData.settings);
      if (stData.audition) Object.assign(audition, stData.audition);
      monitorActive.value = Boolean(stData.engine_config?.monitor_enabled);
      recordingActive.value = Boolean(stData.is_recording ?? stData.recording_active);
      if (stData.dsp_health) dspHealth.value = stData.dsp_health;
      const recData = recRes.data ?? {};
      recordingCount.value = recData.count ?? recData.recordings?.length ?? 0;

      telemetryTimer = window.setInterval(async () => {
        try {
          const snap = await workstationApi.getTelemetrySnapshot();
          const td = snap.data;
          if (td && typeof td === 'object') {
            if (td.nodes && typeof td.nodes === 'object') {
              telemetry.value = td.nodes;
            }
            const peakDb = typeof td.output_peak_dbfs === 'number' ? td.output_peak_dbfs.toFixed(1) : '-120.0';
            const dspUs = typeof td.total_dsp_us === 'number' ? td.total_dsp_us : 0;
            const dspText = dspUs >= 1000 ? `${(dspUs / 1000).toFixed(2)} ms` : `${dspUs.toFixed(0)} µs`;
            statusText.value = `${peakDb} dB · ${dspText}`;
          }
        } catch { /* ignore poll drop */ }
      }, 160);

      healthTimer = window.setInterval(async () => {
        try {
          const st = await workstationApi.getState();
          if (st.data?.dsp_health) dspHealth.value = st.data.dsp_health;
        } catch { /* ignore */ }
      }, 5000);
    } catch {
      online.value = false;
      statusText.value = 'Offline Mode';
    }
  }

  function disposeWorkstation(): void {
    if (telemetryTimer !== null) window.clearInterval(telemetryTimer);
    if (healthTimer !== null) window.clearInterval(healthTimer);
    if (recTimer !== null) window.clearInterval(recTimer);
    void player.stop();
    void burstPlayer.stop();
  }

  function openNodeModal(id: NodeId): void {
    if (isNodeLocked(id)) {
      showToast(`${id.toUpperCase()} is locked in active environment`, 'info');
      return;
    }
    activeNodeModal.value = id;
    nodeModalSnapshot.value = cloneDeep(nodeStates[id]);
    tempNodeState.value = cloneDeep(nodeStates[id]);
  }

  async function applyNodeModal(): Promise<void> {
    if (!activeNodeModal.value || !tempNodeState.value) return;
    const id = activeNodeModal.value;
    Object.assign(nodeStates[id], cloneDeep(tempNodeState.value));
    await scheduleNodePreview(id, nodeStates[id]);
    activeNodeModal.value = null;
    tempNodeState.value = null;
  }

  async function cancelNodeModal(): Promise<void> {
    if (activeNodeModal.value && nodeModalSnapshot.value) {
      await scheduleNodePreview(activeNodeModal.value, nodeModalSnapshot.value);
    }
    activeNodeModal.value = null;
    tempNodeState.value = null;
  }

  async function toggleMonitor(): Promise<void> {
    const next = !monitorActive.value;
    if (next) {
      await player.start(BrowserAudioMonitorPlayer.STREAM_URL, () => {
        monitorActive.value = false;
      });
    } else {
      await player.stop();
    }
    monitorActive.value = next;
    if (online.value) {
      await workstationApi.setMonitor(next);
    }
  }

  async function toggleRecord(): Promise<void> {
    if (!online.value) {
      showToast('Backend offline — recording requires Python engine', 'error');
      return;
    }
    if (!recordingActive.value) {
      const res = await workstationApi.startRecording(audition.selected_node_ids);
      if (res.success) {
        recordingActive.value = true;
        recordingElapsedSec.value = 0;
        recTimer = window.setInterval(() => {
          recordingElapsedSec.value += 1;
        }, 1000);
      }
    } else {
      if (recTimer !== null) window.clearInterval(recTimer);
      recTimer = null;
      const res = await workstationApi.stopRecording();
      recordingActive.value = false;
      const rec = await workstationApi.listRecordings();
      recordingCount.value = rec.data?.count ?? rec.data?.recordings?.length ?? 0;
      const takeId = res.data?.recording_id ?? '';
      latestRecordingId.value = takeId || null;
      showToast('Take saved — ready for A/B review', 'success', 4500, 'review.html', 'Open A/B Review');
    }
  }

  async function toggleNodeMonitor(nodeId: NodeId): Promise<void> {
    if (isNodeLocked(nodeId)) {
      showToast(`${nodeId.toUpperCase()} is locked in active environment`, 'info');
      return;
    }
    const cur = new Set(audition.selected_node_ids);
    if (cur.has('output') && cur.size === 1) cur.clear();
    if (cur.has(nodeId)) cur.delete(nodeId);
    else cur.add(nodeId);
    const next = cur.size === 0 ? ['output'] : Array.from(cur);
    if (keepAecOnMonitor.value && next[0] !== 'output' && activeNodes.has('aec') && !next.includes('aec')) {
      next.unshift('aec');
    }
    audition.selected_node_ids = next;
    audition.mode = next.length === 1 && next[0] === 'output' ? 'output' : 'multi_subchain';
    if (online.value) await workstationApi.setAudition(audition.selected_node_ids, audition.mode);
  }

  async function resetAuditionToMaster(): Promise<void> {
    audition.selected_node_ids = ['output'];
    audition.mode = 'output';
    if (online.value) await workstationApi.setAudition(['output'], 'output');
  }

  async function calibrateGateRoomFloor(): Promise<void> {
    if (!online.value) {
      showToast('Room floor calibration requires live backend', 'error');
      return;
    }
    showToast('Measuring room noise floor (1.5s)... Stay quiet!', 'info', 2200);
    const res = await workstationApi.calibrateGateRoomFloor(1500);
    if (!res.success) {
      showToast(res.message ?? 'Gate calibration failed', 'error');
      return;
    }
    await new Promise((resolve) => window.setTimeout(resolve, 1650));
    const nodeRes = await workstationApi.getNode('gate');
    const params = nodeRes.data?.params;
    if (params && typeof params.thresh === 'number') {
      nodeStates.gate.thresh = params.thresh;
      if (typeof params.closeThresh === 'number') nodeStates.gate.closeThresh = params.closeThresh;
      if (tempNodeState.value && activeNodeModal.value === 'gate') {
        tempNodeState.value.thresh = params.thresh;
        if (typeof params.closeThresh === 'number') tempNodeState.value.closeThresh = params.closeThresh;
      }
      showToast(`Gate calibrated to ${params.thresh.toFixed(1)} dB`, 'success');
    }
  }

  async function toggleAecEchoTestBurst(): Promise<void> {
    if (burstPlayer.isPlaying()) await burstPlayer.stop();
    else await burstPlayer.playBurst();
  }

  async function syncLoopbackDevice(deviceId: string, enabled = true): Promise<void> {
    if (online.value) await workstationApi.setLoopback({ device_id: deviceId, enabled });
  }

  async function syncEdges(): Promise<void> {
    if (online.value) {
      await workstationApi.updateGraphEdges(workstationApi.mapEdgesToPayload(graphEdges.value));
    }
  }

  async function applyOverarchingPreset(presetKey: string): Promise<void> {
    const preset = OVERARCHING_PRESETS[presetKey];
    if (preset?.apply) preset.apply(nodeStates);
    globalState.activeOverarching = presetKey;
    if (online.value) await syncFullSettingsSnapshot();
  }

  async function syncFullSettingsSnapshot(): Promise<boolean> {
    if (!online.value) return false;
    const nodesPayload: Record<string, unknown> = {};
    for (const [nid, st] of Object.entries(nodeStates)) {
      const params: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(st)) {
        if (k !== 'mode' && k !== 'bypassed' && k !== '_activePreset') params[k] = v;
      }
      nodesPayload[nid] = { enabled: !st.bypassed, bypassed: Boolean(st.bypassed), mode: st.mode ?? globalState.appMode, active_preset: st._activePreset ?? null, params };
    }
    const doc = {
      schema_version: settingsSchemaVersion.value,
      global: {
        app_mode: globalState.appMode,
        active_overarching: globalState.activeOverarching,
        hardware_tier: globalState.hardwareTier,
        input_device_name: globalState.mic,
        input_device_index: globalState.inputDeviceIndex,
        monitor_device_name: globalState.phones,
        buffer_size: parseInt(globalState.buffer, 10),
      },
      nodes: nodesPayload,
      graph: { active_nodes: Array.from(activeNodes), edges: workstationApi.mapEdgesToPayload(graphEdges.value) },
      layout: { node_positions: Object.fromEntries(Object.entries(nodePositions).map(([k, v]) => [`node-${k.replace(/_/g, '-')}`, v])) },
    };
    const res = await workstationApi.putSettings(doc);
    if (res.success) showToast('Settings saved', 'success', 2200);
    return Boolean(res.success);
  }

  async function resetAllUserSettings(): Promise<void> {
    if (!online.value) return;
    const res = await workstationApi.resetSettings();
    const s = res.data?.settings;
    if (res.success && s) {
      applyHydratedSettings(s);
      showToast('Settings reset to defaults', 'success');
    }
  }

  async function exportUserSettings(): Promise<void> {
    const res = await workstationApi.exportSettings();
    const blob = new Blob([JSON.stringify(res.data?.settings ?? res.data ?? res, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'resonant_audio_settings.json';
    a.click();
    URL.revokeObjectURL(a.href);
  }

  async function importUserSettingsFile(file: File): Promise<void> {
    const parsed = JSON.parse(await file.text());
    const res = await workstationApi.importSettings(parsed.settings ?? parsed);
    const s = res.data?.settings;
    if (res.success && s) {
      applyHydratedSettings(s);
      importReport.value = { summary: res.message ?? 'Settings imported', notes: [], groups: [] };
    } else {
      showToast(res.message ?? 'Import rejected', 'error');
    }
  }

  function setHardwareTier(tier: HardwareTier): void {
    globalState.hardwareTier = tier;
    if (online.value) void workstationApi.updateGlobal({ hardware_tier: tier });
  }

  return {
    nodeStates, globalState, nodePositions, activeNodes, graphEdges, ALL_CANVAS_NODES,
    online, statusText, monitorActive, recordingActive, recordingCount, recordingElapsedSec, latestRecordingId,
    keepAecOnMonitor, echoBurstPlaying, environment, audition, dspHealth, telemetry, inputDevices, playbackOutputs, loopbackDevices,
    activeNodeModal, tempNodeState, globalModalOpen, importReport, toastState,
    initWorkstation, disposeWorkstation, openNodeModal, applyNodeModal, cancelNodeModal, scheduleNodePreview,
    toggleMonitor, toggleRecord, toggleNodeMonitor, resetAuditionToMaster, calibrateGateRoomFloor,
    toggleAecEchoTestBurst, syncLoopbackDevice, syncEdges, applyOverarchingPreset, syncFullSettingsSnapshot,
    resetAllUserSettings, exportUserSettings, importUserSettingsFile, setHardwareTier, isNodeLocked, getAppliedMonitorNodes,
  };
}
