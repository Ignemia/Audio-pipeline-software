// The class of computer the test environment pretends to run on.
import { HARDWARE_TIERS } from '../types/pipeline';
import type { HardwareTier } from '../types/pipeline';
import { connection } from './connection';
import { globalState } from './wsState';
import { syncGlobalSettings } from './settingsSave';

/** Choose the assumed class of computer. */
export function setHardwareTier(tier: HardwareTier): void {
  if (!HARDWARE_TIERS.includes(tier)) return;
  if (connection.isHydrating) globalState.hardwareTier = tier;
  else void syncGlobalSettings({ hardware_tier: tier });
}

/** Go on to the next class of computer. */
export function cycleHardwareTier(): void {
  const current = globalState.hardwareTier || 'high';
  setHardwareTier(HARDWARE_TIERS[(HARDWARE_TIERS.indexOf(current) + 1) % HARDWARE_TIERS.length]);
}
