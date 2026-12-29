// Saving a node the user changed: its values, and that no application preset is in use any more.
import { CUSTOM_PRESET_ID } from '../constants/overarchingPresets';
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { syncNodeParams } from './nodeParamQueue';
import { settingsLine } from './requestLine';
import { saveChange } from './savedChange';
import { type GlobalSyncPayload, pageValuesOf, sendGlobalSettings } from './settingsSave';
import { deepCopy } from './wsState';

/**
 * Show and save a node with new values, and the global settings that belong to it. These take their
 * place among the other settings now, but are sent only once the app took the node.
 */
export async function saveNodeByHand(
  nodeId: NodeId, nodeState: NodeBaseState, alsoSave: GlobalSyncPayload = {},
): Promise<boolean> {
  const isNodeTaken = saveChange({ [nodeId]: deepCopy(nodeState) }, () => syncNodeParams(nodeId, nodeState));
  const payload: GlobalSyncPayload = { ...alsoSave, active_overarching: CUSTOM_PRESET_ID };
  return saveChange(pageValuesOf(payload), () => settingsLine(async () => (await isNodeTaken) && sendGlobalSettings(payload)));
}
