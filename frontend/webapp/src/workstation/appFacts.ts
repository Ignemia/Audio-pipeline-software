// What the app is: its environment with the locked nodes. Only this module changes it.
import { reactive } from 'vue';
import type { EnvironmentState } from '../types/pipeline';

export const appFacts = reactive({
  environment: {
    mode: 'full_workstation',
    label: 'Full Workstation',
    implemented_only: false,
    implemented_nodes: [],
    locked_nodes: [],
  } as EnvironmentState,
});

/** Take over the environment. */
export function takeEnvironment(environment: EnvironmentState): void {
  appFacts.environment = environment;
}

/** True when this environment locks the node. */
export function isNodeLocked(nodeId: string): boolean {
  const locked = appFacts.environment?.locked_nodes;
  return Array.isArray(locked) && locked.includes(nodeId);
}
