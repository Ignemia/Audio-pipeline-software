// What the Basic values of the compressor set.
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import type { NodeBaseState } from '../types/pipeline';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { settingsOf } from './nodeSettings';
import { clearPresetSelection } from './wsPopup';
import { popup } from './wsState';

/** Fill the compressor's Basic values that are not set yet. */
export function deriveCompSimpleFromDsp(nodeState: NodeBaseState): void {
  if (nodeState.whisperBoost === undefined) nodeState.whisperBoost = CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
  if (nodeState.yellTame === undefined) nodeState.yellTame = CompressorMacroUiMapper.yellTameFromRatio(settingsOf('comp', nodeState).ratio);
  if (nodeState.targetVol === undefined) nodeState.targetVol = CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
}

/** Set the compressor's values from the Basic ones. */
function applyCompSimpleMacros(nodeState: NodeBaseState): void {
  const { whisperBoost, yellTame, targetVol, knee, release } = settingsOf('comp', nodeState);
  const resolved = CompressorMacroUiMapper.resolveBasic(whisperBoost, yellTame, targetVol, knee, release);
  nodeState.thresh = resolved.thresh;
  nodeState.ratio = resolved.ratio;
  nodeState.attack = resolved.attack;
  nodeState.makeup = resolved.makeup;
}

/** Take one Basic value of the compressor. */
export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', value: number): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState[key] = value;
  applyCompSimpleMacros(nodeState);
  clearPresetSelection();
}
