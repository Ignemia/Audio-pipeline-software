// Summarises GET /api/state dsp_health + dsp_errors into the status bar pill view model and
// per-node fault badge states. Fail-safe on bad payloads.
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants.ts';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults.ts';
import type { FaultedNode, NodeId } from '../types/pipeline';

/** How a filter is doing. */
export type NodeFaultState = 'ok' | 'recovered' | 'failing' | 'bypassed';

/** The health report of the app, checked and in one shape. */
export interface DspHealthSummary {
  degraded: boolean;
  consecutive: number;
  bypassed: string[];
  failing: string[];
  faulted: FaultedNode[];
  errorCount: number;
  lastError: string;
}

/** What the health mark of the status bar shows. */
export interface HealthPillView {
  visible: boolean;
  stateClass: string;
  label: string;
  /** The label without a count, for what is spoken: it changes only with the kind of the state. */
  word: string;
  title: string;
}

/** The non-empty texts of a list in the report. */
function stringList(health: Record<string, unknown>, key: string): string[] {
  const raw = health[key];
  if (!Array.isArray(raw)) return [];
  return raw.filter((entry): entry is string => typeof entry === 'string' && entry.length > 0);
}

/** Read the report; null when there is none. */
export function summarizeDspHealth(
  health: Record<string, unknown> | null,
  errors: Record<string, unknown> | null
): DspHealthSummary | null {
  if (!health || typeof health !== 'object') return null;
  const faultedRaw = Array.isArray(health[DspHealthUiConstants.KEY_FAULTED_NODES]) ? (health[DspHealthUiConstants.KEY_FAULTED_NODES] as unknown[]) : [];
  const faulted = faultedRaw.filter((entry): entry is FaultedNode => Boolean(entry) && typeof entry === 'object');
  const errorCount = errors && Number.isFinite(Number(errors[DspHealthUiConstants.KEY_ERROR_COUNT])) ? Number(errors[DspHealthUiConstants.KEY_ERROR_COUNT]) : 0;
  const lastError = errors && typeof errors[DspHealthUiConstants.KEY_LAST_ERROR] === 'string' ? (errors[DspHealthUiConstants.KEY_LAST_ERROR] as string) : '';
  return {
    degraded: Boolean(health[DspHealthUiConstants.KEY_DEGRADED]),
    consecutive: Number(health[DspHealthUiConstants.KEY_CONSECUTIVE]) || 0,
    bypassed: stringList(health, DspHealthUiConstants.KEY_BYPASSED_NODES),
    failing: stringList(health, DspHealthUiConstants.KEY_FAILING_NODES),
    faulted,
    errorCount,
    lastError,
  };
}

/** The faulted filters by node. */
function faultMap(summary: DspHealthSummary | null): Map<string, FaultedNode> {
  const map = new Map<string, FaultedNode>();
  if (!summary) return map;
  for (const entry of summary.faulted) {
    const id = entry[DspHealthUiConstants.KEY_NODE_ID];
    if (typeof id === 'string' && id) map.set(id, entry);
  }
  for (const id of summary.bypassed) if (!map.has(id)) map.set(id, {});
  for (const id of summary.failing) if (!map.has(id)) map.set(id, {});
  return map;
}

/** How the filter of this node is doing. */
export function nodeFaultState(summary: DspHealthSummary | null, nodeId: string): NodeFaultState {
  if (!summary) return 'ok';
  if (summary.bypassed.includes(nodeId)) return 'bypassed';
  if (summary.failing.includes(nodeId)) return 'failing';
  const entry = faultMap(summary).get(nodeId);
  // Disabled or unchained nodes keep their fault history but are not "recovered".
  if (entry) return entry[DspHealthUiConstants.KEY_ACTIVE] === false ? 'ok' : 'recovered';
  return 'ok';
}

/** The last error of this node, else the newest one of the engine. */
function lastErrorOf(summary: DspHealthSummary | null, entry: FaultedNode | undefined): string {
  const own = entry?.[DspHealthUiConstants.KEY_LAST_ERROR];
  if (typeof own === 'string') return own;
  return summary ? summary.lastError : '';
}

/** Nodes of the report by the names on their cards; the copy that only the monitor hears is marked. */
function nodeNames(ids: string[]): string {
  return ids.map((entry) => {
    const isMonitorCopy = entry.endsWith(DspHealthUiConstants.MONITOR_COPY_MARK);
    const id = isMonitorCopy ? entry.slice(0, -DspHealthUiConstants.MONITOR_COPY_MARK.length) : entry;
    return `${NODE_CATALOG_META[id as NodeId]?.title ?? id}${isMonitorCopy ? DspHealthUiConstants.MONITOR_COPY_WORDS : ''}`;
  }).join(', ');
}

/** The explanation shown on a faulted card. */
export function nodeFaultTooltip(summary: DspHealthSummary | null, nodeId: string): string {
  const entry = faultMap(summary).get(nodeId);
  const total = Number(entry ? entry[DspHealthUiConstants.KEY_TOTAL_FAILURES] : 0) || 0;
  const lastError = lastErrorOf(summary, entry);
  const state = nodeFaultState(summary, nodeId);
  const headline = {
    ok: 'No errors reported for this filter.',
    recovered: `Works again. Errors since the start: ${total}.`,
    failing: `This filter has errors now. Errors since the start: ${total}.`,
    bypassed: `Switched off after repeated errors (${total} since the start). It is tried again when you change one of its settings.`,
  }[state];
  return lastError ? `${headline}\nLast error: ${lastError}` : headline;
}

/** The text of the mark on a faulted card. */
export function nodeFaultBadgeText(state: NodeFaultState): string {
  if (state === 'recovered') return DspHealthUiConstants.BADGE_RECOVERED;
  if (state === 'failing') return DspHealthUiConstants.BADGE_FAULT;
  if (state === 'bypassed') return DspHealthUiConstants.BADGE_AUTO_BYPASS;
  return '';
}

/** The health mark for the filters alone. */
function filterPillView(summary: DspHealthSummary | null, hasEngineFailed: boolean): HealthPillView {
  if (hasEngineFailed) {
    return { visible: true, stateClass: 'is-degraded', label: DspHealthUiConstants.LABEL_NO_SOUND, word: DspHealthUiConstants.LABEL_NO_SOUND, title: DspHealthUiConstants.TOOLTIP_NO_SOUND };
  }
  if (!summary) {
    return { visible: false, stateClass: '', label: DspHealthUiConstants.LABEL_HEALTHY, word: DspHealthUiConstants.LABEL_HEALTHY, title: DspHealthUiConstants.TOOLTIP_UNKNOWN };
  }
  const affected = new Set([...summary.bypassed, ...summary.failing]);
  if (summary.degraded) {
    const lines = [
      'The sound keeps running, but not every filter works.',
      summary.bypassed.length > 0 ? `Switched off after repeated errors: ${nodeNames(summary.bypassed)}. Tried again when you change a setting of it.` : '',
      summary.failing.length > 0 ? `Errors now: ${nodeNames(summary.failing)}` : '',
      `Errors in a row: ${summary.consecutive}`,
      `Errors since the start: ${summary.errorCount}`,
      summary.lastError ? `Last error: ${summary.lastError}` : '',
    ];
    return {
      visible: true,
      stateClass: 'is-degraded',
      label: affected.size > 0 ? `${DspHealthUiConstants.LABEL_DEGRADED} (${affected.size})` : DspHealthUiConstants.LABEL_DEGRADED,
      word: DspHealthUiConstants.LABEL_DEGRADED,
      title: lines.filter((line) => line.length > 0).join('\n'),
    };
  }
  if (summary.errorCount > 0) {
    return {
      visible: true,
      stateClass: 'is-warn',
      label: `${DspHealthUiConstants.LABEL_FAULTS}: ${summary.errorCount}`,
      word: DspHealthUiConstants.LABEL_FAULTS,
      title: `Errors since the start: ${summary.errorCount}. The sound kept running.${summary.lastError ? `\nLast error: ${summary.lastError}` : ''}`,
    };
  }
  return { visible: true, stateClass: 'is-ok', label: DspHealthUiConstants.LABEL_HEALTHY, word: DspHealthUiConstants.LABEL_HEALTHY, title: DspHealthUiConstants.TOOLTIP_HEALTHY };
}

/**
 * The health mark for this report; hidden without one. An engine that failed runs no filter, so that comes first.
 * The warnings of the app stand in its explanation, and give it its text while there is nothing worse. A virtual input
 * that does not run is worse than errors that are over: nobody hears the user.
 */
export function healthPillView(
  summary: DspHealthSummary | null, hasEngineFailed = false, warnings: string[] = [], inputProblem: string[] = [],
): HealthPillView {
  const view = filterPillView(summary, hasEngineFailed);
  const notices = [...inputProblem, ...warnings];
  if (!view.visible || notices.length === 0) return view;
  const title = [view.title, DspHealthUiConstants.TOOLTIP_WARNINGS, ...notices].join('\n');
  const isWorse = view.stateClass === 'is-degraded' || (view.stateClass === 'is-warn' && inputProblem.length === 0);
  if (isWorse) return { ...view, title };
  return { ...view, stateClass: 'is-warn', label: DspHealthUiConstants.LABEL_WARNING, word: DspHealthUiConstants.LABEL_WARNING, title };
}
