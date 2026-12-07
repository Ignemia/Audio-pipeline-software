import { sharedHttpClient } from '@shared/api/HttpClient';
import type { PlanDoc, PlanIndex } from '../types/plan';

let indexPromise: Promise<PlanIndex> | null = null;
const docCache = new Map<string, PlanDoc>();

export function loadPlanIndex(): Promise<PlanIndex> {
  if (!indexPromise) {
    indexPromise = sharedHttpClient
      .get<PlanIndex>('./deck_data/plans/index.json')
      .catch(() => ({ schema: 1, plans: [] }));
  }
  return indexPromise;
}

export async function loadPlanDocLazy(milestoneId: string): Promise<PlanDoc | null> {
  const hit = docCache.get(milestoneId);
  if (hit) return hit;
  const index = await loadPlanIndex();
  const entry = index.plans.find((p) => p.milestone_id === milestoneId);
  if (!entry) return null;
  const doc = await sharedHttpClient.get<PlanDoc>(`./deck_data/${entry.file}`);
  docCache.set(milestoneId, doc);
  return doc;
}
