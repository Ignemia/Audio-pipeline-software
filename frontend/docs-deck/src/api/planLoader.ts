import { sharedHttpClient } from '@shared/api/HttpClient';
import type { PlanDoc, PlanIndex } from '../types/plan';
import { DECK_DATA_PATHS, deckDataPath } from './deckDataPaths';

let indexPromise: Promise<PlanIndex> | null = null;
const docCache = new Map<string, PlanDoc>();

export function loadPlanIndex(): Promise<PlanIndex> {
  if (!indexPromise) {
    indexPromise = sharedHttpClient
      .get<PlanIndex>(DECK_DATA_PATHS.planIndex)
      .catch(() => ({ schema: 1, plans: [] }));
  }
  return indexPromise;
}

async function loadPlanFile(file: string): Promise<PlanDoc> {
  const hit = docCache.get(file);
  if (hit) return hit;
  const doc = await sharedHttpClient.get<PlanDoc>(deckDataPath(file));
  docCache.set(file, doc);
  return doc;
}

export interface PlanLoadResult {
  docs: PlanDoc[];
  failed: string[];
}

/** Every plan document of a milestone, in index order (several task-level plans per milestone are allowed). Files that fail to load are reported, not fatal. */
export async function loadPlanDocsLazy(milestoneId: string): Promise<PlanLoadResult> {
  const index = await loadPlanIndex();
  const entries = index.plans.filter((p) => p.milestone_id === milestoneId);
  const settled = await Promise.allSettled(entries.map((e) => loadPlanFile(e.file)));
  const docs: PlanDoc[] = [];
  const failed: string[] = [];
  settled.forEach((r, i) => {
    if (r.status === 'fulfilled') docs.push(r.value);
    else failed.push(entries[i].file);
  });
  return { docs, failed };
}
