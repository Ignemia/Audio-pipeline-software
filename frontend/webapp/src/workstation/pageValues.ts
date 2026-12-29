// What the page shows of the settings, by name: read as a copy, and shown again.
import type { GraphEdge, NodeId } from '../types/pipeline';
import { onGraphTopologyChanged } from './wsAudition';
import { activeNodes, graphEdges } from './wsState';

/** The wires and the cards they run between. */
export interface Wiring {
  edges: GraphEdge[];
  activeNodes: NodeId[];
}

/** Everything a change can show before the app has taken it. */
export interface PageValues {
  wiring: Wiring;
}

/** The wires and cards on the canvas now. */
export function readWiring(): Wiring {
  return { edges: graphEdges.value.map((wire) => ({ ...wire })), activeNodes: Array.from(activeNodes) };
}

/** Draw these wires and cards. */
function showWiring({ edges, activeNodes: nodeIds }: Wiring): void {
  graphEdges.value = edges;
  activeNodes.clear();
  for (const nodeId of nodeIds) activeNodes.add(nodeId);
  onGraphTopologyChanged();
}

/** Show these values. */
export function showOnPage(values: Partial<PageValues>): void {
  if (values.wiring) showWiring(values.wiring);
}
