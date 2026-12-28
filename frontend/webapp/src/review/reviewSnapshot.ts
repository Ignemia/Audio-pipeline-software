// The short text of one node in the settings of a take: its two main values with units.
import { denoiseEngineName, denoiseStrengthText } from '../constants/denoiseConstants.ts';
import { AEC_MODE_ROW_ID, DEFAULT_SNAPSHOT_TEXT, NOT_ACTIVE_TEXT, SNAPSHOT_CARD_ROWS, SNAPSHOT_SEPARATOR } from '../constants/reviewSnapshot.ts';
import type { SnapshotNodeInfo } from '../types/review.ts';
import type { NodeBaseState, NodeId } from '../types/pipeline.ts';
import { withMinusSign } from '../workstation/minusSign.ts';
import { buildCardView } from '../workstation/nodeCardStats.ts';

/** The settings of one node as a take saved them. */
type Params = Record<string, unknown>;

/** True when the saved settings hold a value for this key. */
const has = (params: Params, key: string): boolean => params[key] !== undefined && params[key] !== null && params[key] !== '';

/** False when the node was switched off or bypassed while the take was recorded. */
export const isNodeOn = (info: SnapshotNodeInfo | undefined): boolean =>
  Boolean(info) && info?.enabled !== false && info?.params?.bypassed !== true;

/** The texts of the graph card rows whose value the take has. */
function cardTexts(nodeId: string, params: Params): string[] {
  const wanted = (SNAPSHOT_CARD_ROWS[nodeId] ?? []).filter((one) => has(params, one.param));
  if (wanted.length === 0) return [];
  const { rows } = buildCardView(nodeId as NodeId, params as unknown as NodeBaseState);
  return wanted.flatMap((one) => {
    const row = rows.find((candidate) => candidate.id === one.rowId);
    return row ? [`${one.prefix ?? ''}${row.value}`] : [];
  });
}

/** Echo cancellation: what it removed, in the words of its graph card. */
function echoTexts(params: Params): string[] {
  if (!has(params, 'cancelSpeakerLoop') && !has(params, 'dereverbEnabled')) return [];
  const mode = buildCardView('aec', params as unknown as NodeBaseState).rows.find((row) => row.id === AEC_MODE_ROW_ID);
  if (!mode) return [];
  const words = mode.value;
  return [words.charAt(0) + words.slice(1).toLowerCase()];
}

/** Graphic EQ: the number of bands, then whether the curve is flat, else the output gain. A take has no preset name. */
function equalizerTexts(params: Params): string[] {
  const gains = Array.isArray(params.gains) ? params.gains : [];
  const count = Number(params.bandCount) || gains.length;
  const texts = count > 0 ? [`${count} bands`] : [];
  if (gains.length > 0 && gains.every((gain) => Number(gain) === 0)) texts.push('Flat');
  else if (has(params, 'outGain')) texts.push(withMinusSign(`Gain ${Number(params.outGain).toFixed(1)} dB`));
  return texts;
}

/** AI Denoise: engine and strength. Its graph card shows the live engine, not the one of the take. */
function denoiseTexts(params: Params): string[] {
  const texts = has(params, 'model') ? [denoiseEngineName(String(params.model))] : [];
  if (has(params, 'limit')) texts.push(denoiseStrengthText(params.limit));
  return texts;
}

const OWN_TEXTS: Record<string, (params: Params) => string[]> = { aec: echoTexts, eq: equalizerTexts, denoise: denoiseTexts };

/** The short line of a node; a take without these values says so instead of showing raw names. */
export function snapshotText(nodeId: string, info: SnapshotNodeInfo | undefined): string {
  if (!isNodeOn(info)) return NOT_ACTIVE_TEXT;
  const params = info?.params ?? {};
  const texts = OWN_TEXTS[nodeId]?.(params) ?? cardTexts(nodeId, params);
  return texts.length > 0 ? texts.join(SNAPSHOT_SEPARATOR) : DEFAULT_SNAPSHOT_TEXT;
}

/** Every saved value, for the tooltip. */
export function snapshotDetails(info: SnapshotNodeInfo | undefined): string {
  const values = Object.entries(info?.params ?? {}).filter(([, value]) => typeof value !== 'object');
  return values.map(([key, value]) => `${key}: ${value}`).join(SNAPSHOT_SEPARATOR) || DEFAULT_SNAPSHOT_TEXT;
}
