// What the Basic values of the compressor set.
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import type { NodeBaseState } from '../types/pipeline';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { clearPresetSelection } from './wsPopup';
import { popup } from './wsState';

/** Fill the compressor's Basic values that are not set yet. */
export function deriveCompSimpleFromDsp(nodeState: NodeBaseState): void {
  if (nodeState.whisperBoost === undefined) nodeState.whisperBoost = CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
  if (nodeState.yellTame === undefined) nodeState.yellTame = CompressorMacroUiMapper.yellTameFromRatio(Number(nodeState.ratio ?? CompressorUiConstants.DEFAULT_RATIO));
  if (nodeState.targetVol === undefined) nodeState.targetVol = CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
}

/** Set the compressor's values from the Basic ones. */
function applyCompSimpleMacros(nodeState: NodeBaseState): void {
  const resolved = CompressorMacroUiMapper.resolveBasic(
    Number(nodeState.whisperBoost ?? CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB),
    Number(nodeState.yellTame ?? CompressorUiConstants.DEFAULT_YELL_TAME_PCT),
    Number(nodeState.targetVol ?? CompressorUiConstants.DEFAULT_TARGET_VOL_DB),
    Number(nodeState.knee ?? CompressorUiConstants.DEFAULT_KNEE_DB),
    Number(nodeState.release ?? CompressorUiConstants.DEFAULT_RELEASE_MS)
  );
  nodeState.thresh = resolved.thresh;
  nodeState.ratio = resolved.ratio;
  nodeState.attack = resolved.attack;
  nodeState.makeup = resolved.makeup;
}

/** Take one Basic value of the compressor. */
export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', val: string | number): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState[key] = parseFloat(String(val));
  applyCompSimpleMacros(nodeState);
  clearPresetSelection();
}
