import { createDefaultNodeStates } from '../constants/pipelineDefaults';
import type { TypedNodeSettings } from '../types/nodeSettings';
import type { NodeBaseState } from '../types/pipeline';

const DEFAULT_STATES = createDefaultNodeStates();

/** The stored value when it is of the default's kind and no broken number, else the default. */
const usable = (stored: unknown, preset: unknown): unknown =>
  typeof stored === typeof preset && !Number.isNaN(stored) ? stored : preset;

/** The settings of a node for reading: a missing or unusable value is the node's default. */
export function settingsOf<K extends keyof TypedNodeSettings>(id: K, nodeState: NodeBaseState): TypedNodeSettings[K] {
  const entries = Object.entries(DEFAULT_STATES[id]).map(([key, preset]) => [key, usable(nodeState[key], preset)]);
  return Object.fromEntries(entries) as TypedNodeSettings[K];
}
