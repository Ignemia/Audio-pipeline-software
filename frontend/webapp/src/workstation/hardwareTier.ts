// The class of computer the test bar pretends to run on. It is never saved.
import { ref } from 'vue';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { HardwareTier } from '../types/pipeline';

/** The pretended class; null is the real computer. */
export const simulatedTier = ref<HardwareTier | null>(null);

/** Pretend a class of computer; the same one again goes back to the real computer. */
export function simulateTier(tier: HardwareTier): void {
  simulatedTier.value = simulatedTier.value === tier ? null : tier;
}

/** Go on to the next class; after the last one comes the real computer. */
export function simulateNextTier(): void {
  const next = simulatedTier.value === null ? 0 : HARDWARE_TIERS.indexOf(simulatedTier.value) + 1;
  simulatedTier.value = HARDWARE_TIERS[next] ?? null;
}
