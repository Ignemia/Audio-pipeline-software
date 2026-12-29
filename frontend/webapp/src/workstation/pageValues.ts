// What the page shows of the settings, by name: read as a copy, and shown again.
import type { GlobalState, GraphEdge, NodeId } from '../types/pipeline';
import { onGraphTopologyChanged } from './wsAudition';
import { activeNodes, adoptMicrophone, globalState, graphEdges } from './wsState';
import { adoptBufferSize } from './wsTransport';

/** The wires and the cards they run between. */
export interface Wiring {
  edges: GraphEdge[];
  activeNodes: NodeId[];
}

/** Everything a change can show before the app has taken it. */
export interface PageValues extends GlobalState {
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

/** The values that belong to no node, for every name in `values`. */
export function readGlobals(values: Partial<GlobalState>): Partial<GlobalState> {
  const names = Object.keys(values) as Array<keyof GlobalState>;
  return Object.fromEntries(names.map((name) => [name, globalState[name]]));
}

/** Show these values. */
export function showOnPage(values: Partial<PageValues>): void {
  const { wiring, mic, buffer, ...globals } = values;
  Object.assign(globalState, globals);
  if (mic !== undefined) adoptMicrophone(mic);
  if (buffer !== undefined) adoptBufferSize(parseInt(buffer, 10));
  if (wiring) showWiring(wiring);
}
