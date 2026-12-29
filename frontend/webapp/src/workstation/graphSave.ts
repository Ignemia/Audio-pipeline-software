// Saving the wiring.
import { API_PATHS } from '../constants/apiPaths';
import type { GraphEdge, NodeId } from '../types/pipeline';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { readWiring, type Wiring } from './pageValues';
import { settingsLine } from './requestLine';
import { keepWhenSaved } from './savedChange';
import { tellChangeLost } from './saveFailure';
import { showToast } from './toast';
import { isAncEdge } from './wireGeometry';
import { onGraphTopologyChanged } from './wsAudition';
import { apiCall, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { toStoredNodeId } from './wsState';

/** The wires as the app takes them. */
function edgesPayload(edges: GraphEdge[]): Array<Record<string, unknown>> {
  return edges.map((e) => ({
    id: e.id,
    fromNode: toStoredNodeId(e.fromNode),
    fromPin: e.fromPin,
    toNode: toStoredNodeId(e.toNode),
    toPin: e.toPin,
    ...(isAncEdge(e) ? { isAnc: true } : {}),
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

/** Send the wiring on the canvas after the changes before it; a refused one goes back to what the app took last. */
export async function syncGraphEdges(
  previousEdges: GraphEdge[],
  previousActiveNodes: NodeId[] | null = null,
): Promise<boolean> {
  onGraphTopologyChanged();
  if (!connection.online) return false;
  const wiring = readWiring();
  const before = { edges: previousEdges, activeNodes: previousActiveNodes ?? wiring.activeNodes };
  return keepWhenSaved({ wiring }, { wiring: before }, () => settingsLine(() => sendWiring(wiring)));
}
