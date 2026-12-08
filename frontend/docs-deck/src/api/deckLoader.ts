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

/** Fetches a deck JSON file and rejects non-JSON bodies (e.g. an index.html SPA fallback). */
async function getDeckJson<T>(path: string, isValid: (body: unknown) => boolean): Promise<T> {
  const body: unknown = await sharedHttpClient.get<unknown>(path);
  if (!isValid(body)) {
    const kind = typeof body === 'string' ? 'text/HTML instead of JSON' : 'JSON with an unexpected shape';
    throw new Error(`${path} returned ${kind}; the server must expose docs/deck_data at ./deck_data/`);
  }
  return body as T;
}

function isRecord(body: unknown): body is Record<string, unknown> {
  return typeof body === 'object' && body !== null && !Array.isArray(body);
}

export async function loadDeckEnvelope(): Promise<StandardizedDeckEnvelope> {
  const [metadata, phases, milestones, rawUml, modDoc] = await Promise.all([
    getDeckJson<DeckMetadata>('./deck_data/metadata.json', isRecord),
    getDeckJson<PhaseSummary[]>('./deck_data/phases.json', Array.isArray),
    getDeckJson<MilestoneDetail[]>('./deck_data/milestones.json', Array.isArray),
    getDeckJson<RawUmlBundle>(
      './deck_data/uml.bundle.json',
      (b) => isRecord(b) && Array.isArray(b.strings) && Array.isArray(b.classes) && Array.isArray(b.edges),
    ),
    getDeckJson<{ modules: ModuleEntry[] }>('./deck_data/modules.bundle.json', (b) => isRecord(b) && Array.isArray(b.modules)),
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
