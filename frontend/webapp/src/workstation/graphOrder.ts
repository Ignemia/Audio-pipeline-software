// The order the sound runs through the nodes, by the rules of s_Sort and s_FindActiveNodes
// in src/dsp_graph/execution_plan_compiler/execution_plan_compiler.py.

/** One wire, by the nodes at its ends. */
export interface Wire {
  fromNode: string;
  toNode: string;
}

/** The nodes that the wires lead to from each node, or that lead into it when read backwards. */
function neighboursOf(ids: string[], wires: Wire[], isBackwards = false): Map<string, string[]> {
  const neighbours = new Map<string, string[]>(ids.map((id) => [id, []]));
  for (const { fromNode, toNode } of wires) {
    if (!neighbours.has(fromNode) || !neighbours.has(toNode) || fromNode === toNode) continue;
    if (isBackwards) neighbours.get(toNode)!.push(fromNode);
    else neighbours.get(fromNode)!.push(toNode);
  }
  return neighbours;
}

/** Every node reached from a start, the start with it. */
function reachedFrom(start: string, neighbours: Map<string, string[]>): Set<string> {
  const reached = new Set<string>();
  const waiting = [start];
  while (waiting.length > 0) {
    const id = waiting.pop()!;
    if (reached.has(id)) continue;
    reached.add(id);
    waiting.push(...(neighbours.get(id) ?? []));
  }
  return reached;
}

/** The nodes in signal order; equal ones stay in the order given. Nodes of a loop are left out. */
export function signalOrder(ids: string[], wires: Wire[]): string[] {
  const following = neighboursOf(ids, wires);
  const openInputs = new Map<string, number>(ids.map((id) => [id, 0]));
  for (const targets of following.values()) for (const id of targets) openInputs.set(id, openInputs.get(id)! + 1);
  const ordered: string[] = [];
  const waiting = new Set(ids);
  /** The first node that all nodes before it are done for. */
  const nextReady = (): string | undefined => [...waiting].find((id) => openInputs.get(id) === 0);
  for (let id = nextReady(); id !== undefined; id = nextReady()) {
    ordered.push(id);
    waiting.delete(id);
    for (const target of following.get(id)!) openInputs.set(target, openInputs.get(target)! - 1);
  }
  return ordered;
}

/** The nodes on a way into the output, in signal order; none when no wire leads there from the microphone. */
export function wiredChain(ids: string[], wires: Wire[], inputId: string, outputId: string): string[] {
  if (!ids.includes(inputId) || !ids.includes(outputId)) return [];
  if (!reachedFrom(inputId, neighboursOf(ids, wires)).has(outputId)) return [];
  const intoOutput = reachedFrom(outputId, neighboursOf(ids, wires, true));
  const ordered = signalOrder(ids, wires);
  return (ordered.length === ids.length ? ordered : ids).filter((id) => intoOutput.has(id));
}
