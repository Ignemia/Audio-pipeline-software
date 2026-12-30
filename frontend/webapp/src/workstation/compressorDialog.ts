// What the Basic values of the compressor set.
import type { NodeBaseState } from '../types/pipeline';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { settingsOf } from './nodeSettings';
import { clearPresetSelection } from './wsPopup';
import { popup } from './wsState';

/** Set the compressor's values from the Basic ones. */
function applyCompSimpleMacros(nodeState: NodeBaseState): void {
  const { yellTame, targetVol, knee } = settingsOf('comp', nodeState);
  Object.assign(nodeState, CompressorMacroUiMapper.resolveBasic(yellTame, targetVol, knee));
}

/** Take one Basic value of the compressor. */
export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', value: number): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState[key] = value;
  applyCompSimpleMacros(nodeState);
  clearPresetSelection();
}
