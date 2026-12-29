// Saving the wiring.
import { API_PATHS } from '../constants/apiPaths';
import type { GraphEdge, NodeId } from '../types/pipeline';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { restoreUnlessSaved } from './savedChange';
import { tellChangeLost } from './saveFailure';
import { showToast } from './toast';
import { isAncEdge } from './wireGeometry';
import { onGraphTopologyChanged } from './wsAudition';
import { apiCall, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { activeNodes, graphEdges, toDomNodeId } from './wsState';

/** The wires as the app takes them. */
function edgesPayload(edges: GraphEdge[]): Array<Record<string, unknown>> {
  return edges.map((e) => ({
    id: e.id,
    fromNode: toDomNodeId(e.fromNode),
    fromPin: e.fromPin,
    toNode: toDomNodeId(e.toNode),
    toPin: e.toPin,
    ...(isAncEdge(e) ? { isAnc: true } : {}),
  }));
}

/** Send the wiring; a refused one is taken back. */
export async function syncGraphEdges(
  previousEdges: GraphEdge[],
  previousActiveNodes: NodeId[] | null = null,
): Promise<boolean> {
  onGraphTopologyChanged();
  if (!connection.online) return false;
  /** Send the wiring once. */
  const send = async (): Promise<boolean> => {
    try {
      const res = await apiCall('POST', API_PATHS.graphEdges, {
        edges: edgesPayload(graphEdges.value),
        active_nodes: Array.from(activeNodes),
      });
      if (isSuccess(res)) {
        tellChangeWarning(res);
        return true;
      }
      showToast(`The wiring was not changed. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    } catch {
      return tellChangeLost();
    }
  };
  return restoreUnlessSaved(send, () => {
    graphEdges.value = previousEdges;
    if (previousActiveNodes) {
      activeNodes.clear();
      for (const nodeId of previousActiveNodes) activeNodes.add(nodeId);
    }
    onGraphTopologyChanged();
  });
}
