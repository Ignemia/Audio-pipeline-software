// Summarises GET /api/state dsp_health + dsp_errors into the status bar pill view model and
// per-node fault badge states. Fail-safe on bad payloads.
import { DspHealthUiConstants } from '../constants/dspUiConstants';

/** How a filter is doing. */
export type NodeFaultState = 'ok' | 'recovered' | 'failing' | 'bypassed';

/** The health report of the app, checked and in one shape. */
export interface DspHealthSummary {
  degraded: boolean;
  consecutive: number;
  bypassed: string[];
  failing: string[];
  faulted: Array<Record<string, unknown>>;
  errorCount: number;
  lastError: string;
}

/** What the health mark of the status bar shows. */
export interface HealthPillView {
  visible: boolean;
  stateClass: string;
  label: string;
  title: string;
}

/** The non-empty texts of a list in the report. */
function stringList(health: Record<string, unknown>, key: string): string[] {
  const raw = health[key];
  if (!Array.isArray(raw)) return [];
  return raw.filter((e): e is string => typeof e === 'string' && e.length > 0);
}

/** Read the report; null when there is none. */
export function summarizeDspHealth(
  health: Record<string, unknown> | null,
  errors: Record<string, unknown> | null
): DspHealthSummary | null {
  if (!health || typeof health !== 'object') return null;
  const faultedRaw = Array.isArray(health[DspHealthUiConstants.KEY_FAULTED_NODES]) ? (health[DspHealthUiConstants.KEY_FAULTED_NODES] as unknown[]) : [];
  const faulted = faultedRaw.filter((e): e is Record<string, unknown> => Boolean(e) && typeof e === 'object');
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
function faultMap(summary: DspHealthSummary | null): Map<string, Record<string, unknown>> {
  const map = new Map<string, Record<string, unknown>>();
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
function lastErrorOf(summary: DspHealthSummary | null, entry: Record<string, unknown> | undefined): string {
  const own = entry?.[DspHealthUiConstants.KEY_LAST_ERROR];
  if (typeof own === 'string') return own;
  return summary ? summary.lastError : '';
}

/** The explanation shown on a faulted card. */
export function nodeFaultTooltip(summary: DspHealthSummary | null, nodeId: string): string {
  const entry = faultMap(summary).get(nodeId);
  const total = Number(entry ? entry[DspHealthUiConstants.KEY_TOTAL_FAILURES] : 0) || 0;
  const lastError = lastErrorOf(summary, entry);
  const state = nodeFaultState(summary, nodeId);
  const headline = {
    ok: 'No contained DSP failures reported for this node.',
    recovered: `Recovered — ${total} contained failure(s) since start.`,
    failing: `Failing now — ${total} contained failure(s), breaker not yet tripped.`,
    bypassed: `Circuit breaker OPEN — node auto-bypassed after ${total} contained failure(s).`,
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

/** The health mark for this report; hidden without one. */
export function healthPillView(summary: DspHealthSummary | null): HealthPillView {
  if (!summary) {
    return { visible: false, stateClass: '', label: DspHealthUiConstants.LABEL_HEALTHY, title: DspHealthUiConstants.TOOLTIP_UNKNOWN };
  }
  const affected = new Set([...summary.bypassed, ...summary.failing]);
  if (summary.degraded) {
    const lines = [
      'Audio is flowing with reduced processing.',
      summary.bypassed.length > 0 ? `Auto-bypassed: ${summary.bypassed.join(', ')}` : '',
      summary.failing.length > 0 ? `Failing now: ${summary.failing.join(', ')}` : '',
      `Consecutive worker errors: ${summary.consecutive}`,
      `DSP errors since start (contained node failures + dropped blocks): ${summary.errorCount}`,
      summary.lastError ? `Last error: ${summary.lastError}` : '',
    ];
    return {
      visible: true,
      stateClass: 'is-degraded',
      label: affected.size > 0 ? `${DspHealthUiConstants.LABEL_DEGRADED} (${affected.size})` : DspHealthUiConstants.LABEL_DEGRADED,
      title: lines.filter((l) => l.length > 0).join('\n'),
    };
  }
  if (summary.errorCount > 0) {
    return {
      visible: true,
      stateClass: 'is-warn',
      label: `${DspHealthUiConstants.LABEL_FAULTS}: ${summary.errorCount}`,
      title: summary.lastError
        ? `${summary.errorCount} DSP error(s) since start (contained node failures + dropped blocks); processing continued.\nLast error: ${summary.lastError}`
        : `${summary.errorCount} DSP error(s) since start (contained node failures + dropped blocks); processing continued.`,
    };
  }
  return { visible: true, stateClass: 'is-ok', label: DspHealthUiConstants.LABEL_HEALTHY, title: DspHealthUiConstants.TOOLTIP_HEALTHY };
}
