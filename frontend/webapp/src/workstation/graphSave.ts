// Saving the wiring.
import { API_PATHS } from '../constants/apiPaths';
import type { GraphEdge, NodeId } from '../types/pipeline';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { readWiring, type Wiring } from './pageValues';
import { settingsLine } from './requestLine';
import { keepWhenSaved, type SaveAnswer, saveChange } from './savedChange';
import { tellChangeLost } from './saveFailure';
import { showToast } from './toast';
import { isAncEdge } from './wireGeometry';
import { repeatWiringChange } from './wiringChange';
import { onGraphTopologyChanged } from './wsAudition';
import { apiCall, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { toStoredNodeId } from './wsState';

let replacedCount = 0; // how often the page got a wiring that a waiting change does not know

/** The app replaced the wiring: a change that still waits was made on the one before. */
export function noteWiringReplaced(): void {
  replacedCount += 1;
}

/** The wires as the app takes them. */
function edgesPayload(edges: GraphEdge[]): Array<Record<string, unknown>> {
  return edges.map((edge) => ({
    id: edge.id,
    fromNode: toStoredNodeId(edge.fromNode),
    fromPin: edge.fromPin,
    toNode: toStoredNodeId(edge.toNode),
    toPin: edge.toPin,
    ...(isAncEdge(edge) ? { isAnc: true } : {}),
  }));
}

/** Send a wiring once. */
async function sendWiring({ edges, activeNodes }: Wiring): Promise<boolean> {
  try {
    const res = await apiCall('POST', API_PATHS.graphEdges, { edges: edgesPayload(edges), active_nodes: activeNodes });
    if (isSuccess(res)) {
      tellChangeWarning(res);
      return true;
    }
    showToast(`The wiring was not changed. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return false;
  } catch {
    return tellChangeLost();
  }
}

/** Make a change again on the wiring that replaced its own and send that; false when it makes no sense there. */
async function sendOnNewWiring(before: Wiring, after: Wiring): Promise<SaveAnswer> {
  const wiring = repeatWiringChange(before, after, readWiring());
  if (!wiring) return false;
  noteWiringReplaced(); // for the changes that wait behind this one
  return (await saveChange({ wiring }, () => sendWiring(wiring))) && { wiring };
}

/** Send the wiring on the canvas after the changes before it; a refused one goes back to what the app took last. */
export async function syncGraphEdges(
  previousEdges: GraphEdge[],
  previousActiveNodes: NodeId[] | null = null,
): Promise<boolean> {
  onGraphTopologyChanged();
  if (!connection.online) return false;
  const wiring = readWiring();
  const before = { edges: previousEdges, activeNodes: previousActiveNodes ?? wiring.activeNodes };
  const countAtChange = replacedCount;
  /** Send this change when it is its turn. */
  const send = (): Promise<SaveAnswer> =>
    countAtChange === replacedCount ? sendWiring(wiring) : sendOnNewWiring(before, wiring);
  return keepWhenSaved({ wiring }, { wiring: before }, () => settingsLine(send));
}
