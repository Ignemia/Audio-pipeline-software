// What the page shows of the settings, by name: read as a copy, and shown again.
import type { GlobalState, GraphEdge, NodeBaseState, NodeId, NodeStateMap } from '../types/pipeline';
import { onGraphTopologyChanged } from './wsAudition';
import { activeNodes, adoptMicrophone, deepCopy, globalState, graphEdges, nodeStates } from './wsState';
import { adoptBufferSize } from './wsTransport';

/** The wires and the cards they run between. */
export interface Wiring {
  edges: GraphEdge[];
  activeNodes: NodeId[];
}

/** Everything a change can show before the app has taken it. */
export interface PageValues extends GlobalState, NodeStateMap {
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

/** A copy of one value the page shows. */
function readValue(name: keyof PageValues): unknown {
  if (name === 'wiring') return readWiring();
  if (name in globalState) return globalState[name as keyof GlobalState];
  return deepCopy(nodeStates[name as NodeId]);
}

/** The values with these names, as the page shows them now. */
export function readPage(names: Array<keyof PageValues>): Partial<PageValues> {
  return Object.fromEntries(names.map((name) => [name, readValue(name)]));
}

/** Show these values. The microphone counts for the Mic Input node too, whatever its own values say. */
export function showOnPage(values: Partial<PageValues>): void {
  const { wiring, mic, buffer, ...others } = values;
  if (mic !== undefined) adoptMicrophone(mic);
  if (buffer !== undefined) adoptBufferSize(parseInt(buffer, 10));
  for (const [name, value] of Object.entries(others)) {
    if (name in globalState) Object.assign(globalState, { [name]: value });
    else nodeStates[name as NodeId] = deepCopy(value as NodeBaseState); // the page may change its own later
  }
  if (others.input) adoptMicrophone(globalState.mic);
  if (wiring) showWiring(wiring);
}
