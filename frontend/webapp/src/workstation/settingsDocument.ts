// The saved settings of the app, read once at the border: a wrong or missing value counts as not saved.
import { isOverarchingPresetId, type OverarchingPresetId } from '../constants/overarchingPresets';
import type { MonitorTarget } from '../types/outputRouting';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { AuditionState, ConfigMode, HardwareTier, InputPortRole, NodePosition } from '../types/pipeline';
import { list, numOrNull, record, recordOrNull, text } from './apiValues';
import { readAudition } from './auditionAnswer';

/** The saved values that belong to no node; null for one that is not saved. */
export interface SavedGlobals {
  appMode: ConfigMode | null;
  activeOverarching: OverarchingPresetId | null;
  hardwareTier: HardwareTier | null;
  gameWarning: boolean | null;
  bufferSize: number | null;
  micName: string;
  micIndex: number | null;
  monitorName: string | null;
  isServerMonitor: boolean;
}

/** The saved values of one node. */
export interface SavedNode {
  params: Record<string, unknown>;
  mode: ConfigMode;
  isBypassed: boolean;
  activePreset: string | null;
}

/** One saved wire between two cards, named by the ids of the cards. */
export interface SavedEdge {
  sourceId: string;
  targetId: string;
  isIntoAncPin: boolean;
}

/** Everything the app has saved. */
export interface SettingsDocument {
  schemaVersion: number | null;
  globals: SavedGlobals;
  nodes: Record<string, SavedNode>;
  activeNodes: string[];
  edges: SavedEdge[] | null;
  /** What was heard; null when that is not saved. */
  audition: AuditionState | null;
  positions: Record<string, NodePosition>;
  windowSize: { width: number; height: number } | null;
}

/** Read the values that belong to no node. */
function readGlobals(raw: Record<string, unknown>): SavedGlobals {
  return {
    appMode: raw.app_mode === 'adv' || raw.app_mode === 'basic' ? raw.app_mode : null,
    activeOverarching: isOverarchingPresetId(raw.active_overarching) ? raw.active_overarching : null,
    hardwareTier: HARDWARE_TIERS.find((tier) => tier === raw.hardware_tier) ?? null,
    gameWarning: typeof raw.game_warning === 'boolean' ? raw.game_warning : null,
    bufferSize: numOrNull(raw.buffer_size) || null,
    micName: text(raw.input_device_name).trim(),
    micIndex: numOrNull(raw.input_device_index),
    monitorName: typeof raw.monitor_device_name === 'string' ? raw.monitor_device_name : null,
    isServerMonitor: raw.monitor_output_target === ('hardware' satisfies MonitorTarget),
  };
}

/** Read the nodes; an entry that is none is left out. */
function readNodes(raw: Record<string, unknown>): Record<string, SavedNode> {
  const nodes: Record<string, SavedNode> = {};
  for (const [nodeId, value] of Object.entries(raw)) {
    const saved = recordOrNull(value);
    if (!saved) continue;
    nodes[nodeId] = {
      params: record(saved.params),
      mode: saved.mode === 'adv' ? 'adv' : 'basic',
      isBypassed: Boolean(saved.bypassed),
      activePreset: saved.active_preset ? String(saved.active_preset) : null,
    };
  }
  return nodes;
}

/** Read the wires; null when none are saved. */
function readEdges(raw: unknown): SavedEdge[] | null {
  if (!Array.isArray(raw)) return null;
  return list(raw).map((edge) => ({
    sourceId: text(edge.source_id),
    targetId: text(edge.target_id),
    isIntoAncPin: edge.target_port === ('anc' satisfies InputPortRole),
  }));
}

/** Read the places of the cards; one without both numbers is left out. */
function readPositions(raw: Record<string, unknown>): Record<string, NodePosition> {
  const positions: Record<string, NodePosition> = {};
  for (const [cardId, value] of Object.entries(raw)) {
    const x = numOrNull(record(value).x);
    const y = numOrNull(record(value).y);
    if (x !== null && y !== null) positions[cardId] = { x, y };
  }
  return positions;
}

/** Read the saved settings of an answer; null when it carries none. */
export function readSettingsDocument(raw: unknown): SettingsDocument | null {
  const saved = recordOrNull(raw);
  if (!saved) return null;
  const graph = record(saved.graph);
  const version = numOrNull(saved.schema_version);
  const { window_width: windowWidth, window_height: windowHeight } = record(saved.ui);
  const width = numOrNull(windowWidth);
  const height = numOrNull(windowHeight);
  return {
    schemaVersion: version !== null && Number.isInteger(version) && version > 0 ? version : null,
    globals: readGlobals(record(saved.global)),
    nodes: readNodes(record(saved.nodes)),
    activeNodes: Array.isArray(graph.active_nodes) ? graph.active_nodes.map(String) : [],
    edges: readEdges(graph.edges),
    audition: readAudition(graph.audition),
    positions: readPositions(record(record(saved.layout).node_positions)),
    windowSize: width !== null && height !== null ? { width, height } : null,
  };
}
