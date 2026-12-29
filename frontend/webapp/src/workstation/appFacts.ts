// What the app is: its environment with the locked nodes, and the version of its settings. Only this module changes it.
import { reactive } from 'vue';
import { SETTINGS_SCHEMA_FALLBACK_VERSION } from '../constants/pipelineDefaults';
import type { EnvironmentState } from '../types/pipeline';

export const appFacts = reactive({
  settingsSchemaVersion: SETTINGS_SCHEMA_FALLBACK_VERSION as number,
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

/** Take over the version of the app's settings, to send it back with them. */
export function takeSchemaVersion(version: number): void {
  appFacts.settingsSchemaVersion = version;
}

/** True when this environment locks the node. */
export function isNodeLocked(nodeId: string): boolean {
  const locked = appFacts.environment?.locked_nodes;
  return Array.isArray(locked) && locked.includes(nodeId);
}
