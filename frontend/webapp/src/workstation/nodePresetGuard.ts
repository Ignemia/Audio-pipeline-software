// A node's preset is chosen only while the dialog holds its values. The equalizer has a guard of its own (eqPresets.ts).
import { NODE_PRESETS } from '../constants/nodePresets';
import type { NodeBaseState, NodeId } from '../types/pipeline';

/** Forget the chosen preset once one of its values was changed; true when it was forgotten. */
export function dropChangedPreset(type: NodeId, state: NodeBaseState): boolean {
  const preset = NODE_PRESETS[type]?.[String(state._activePreset ?? '')];
  if (!preset || Object.entries(preset.values).every(([key, value]) => state[key] === value)) return false;
  state._activePreset = null;
  return true;
}
