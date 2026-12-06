import { sharedHttpClient } from '@shared/api/HttpClient';
import type {
  ClassCfgBundle,
  DecodedClass,
  DecodedEdge,
  DeckMetadata,
  MilestoneDetail,
  ModuleEntry,
  PhaseSummary,
  RawUmlBundle,
} from '../types/deck';

export interface StandardizedDeckEnvelope {
  metadata: DeckMetadata;
  phases: PhaseSummary[];
  milestones: MilestoneDetail[];
  classes: DecodedClass[];
  edges: DecodedEdge[];
  modules: ModuleEntry[];
}

const cfgCache = new Map<number, ClassCfgBundle>();

function decodeUmlBundle(raw: RawUmlBundle): { classes: DecodedClass[]; edges: DecodedEdge[] } {
  const s = raw.strings;
  const classes: DecodedClass[] = raw.classes.map(([id, nameIdx, modIdx, fileIdx, line, docIdx, basesIdx, methods]) => ({
    id,
    name: s[nameIdx] ?? '',
    module: s[modIdx] ?? '',
    file: s[fileIdx] ?? '',
    line,
    doc: s[docIdx] ?? '',
    bases: basesIdx.map((bi) => s[bi] ?? ''),
    methods: methods.map(([fnIdx, sigIdx, kindIdx]) => ({
      name: s[fnIdx] ?? '',
      signature: s[sigIdx] ?? '()',
      kind: s[kindIdx] ?? 'member',
    })),
  }));
  const edges: DecodedEdge[] = raw.edges.map(([srcId, dstId, kindIdx]) => ({
    srcId,
    dstId,
    kind: s[kindIdx] ?? 'uses',
  }));
  return { classes, edges };
}

export async function loadDeckEnvelope(): Promise<StandardizedDeckEnvelope> {
  const [metadata, phases, milestones, rawUml, modDoc] = await Promise.all([
    sharedHttpClient.get<DeckMetadata>('./deck_data/metadata.json'),
    sharedHttpClient.get<PhaseSummary[]>('./deck_data/phases.json'),
    sharedHttpClient.get<MilestoneDetail[]>('./deck_data/milestones.json'),
    sharedHttpClient.get<RawUmlBundle>('./deck_data/uml.bundle.json'),
    sharedHttpClient.get<{ modules: ModuleEntry[] }>('./deck_data/modules.bundle.json'),
  ]);
  const decoded = decodeUmlBundle(rawUml);
  return {
    metadata,
    phases,
    milestones,
    classes: decoded.classes,
    edges: decoded.edges,
    modules: modDoc.modules,
  };
}

export async function loadClassCfgLazy(classId: number): Promise<ClassCfgBundle> {
  const hit = cfgCache.get(classId);
  if (hit) return hit;
  const loaded = await sharedHttpClient.get<ClassCfgBundle>(`./deck_data/cfg/${classId}.json`);
  cfgCache.set(classId, loaded);
  return loaded;
}
