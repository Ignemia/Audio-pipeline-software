// Saving a node the user changed: its values, and the global settings that belong to it.
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { syncNodeParams } from './nodeParamQueue';
import { followChangedFilter } from './profileList';
import { settingsLine } from './requestLine';
import { saveChange } from './savedChange';
import { type GlobalSyncPayload, pageValuesOf, sendGlobalSettings } from './settingsSave';
import { deepCopy } from './wsState';

/**
 * Show and save a node with new values, and the global settings that belong to it. These take their
 * place among the other settings now, but are sent only once the app took the node.
 */
export async function saveNodeByHand(
  nodeId: NodeId, nodeState: NodeBaseState, alsoSave?: GlobalSyncPayload,
): Promise<boolean> {
  const isNodeTaken = saveChange({ [nodeId]: deepCopy(nodeState) }, () => syncNodeParams(nodeId, nodeState));
  void isNodeTaken.then((isTaken) => isTaken && followChangedFilter());
  if (!alsoSave) return isNodeTaken;
  return saveChange(pageValuesOf(alsoSave), () => settingsLine(async () => (await isNodeTaken) && sendGlobalSettings(alsoSave)));
}
