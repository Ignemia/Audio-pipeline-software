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
import { classCfgPath, DECK_DATA_PATHS, DECK_DATA_ROOT } from './deckDataPaths';

export interface StandardizedDeckEnvelope {
  metadata: DeckMetadata;
  phases: PhaseSummary[];
  milestones: MilestoneDetail[];
  classes: DecodedClass[];
  edges: DecodedEdge[];
  modules: ModuleEntry[];
}

const cfgCache = new Map<number, ClassCfgBundle>();

/**
 * Field order of a packed class, written by position by python_ast_scanner.py:
 * id, name, module, file, line, docstring, bases, methods. Names, texts and bases are positions
 * in the string table; a method is [name, signature, kind, doc].
 */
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
    methods: methods.map(([fnIdx, sigIdx, kindIdx, methodDocIdx]) => ({
      name: s[fnIdx] ?? '',
      signature: s[sigIdx] ?? '()',
      kind: s[kindIdx] ?? 'member',
      doc: s[methodDocIdx] ?? '',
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
    throw new Error(`${path} returned ${kind}; the server must expose docs/deck_data at ${DECK_DATA_ROOT}`);
  }
  return body as T;
}

function isRecord(body: unknown): body is Record<string, unknown> {
  return typeof body === 'object' && body !== null && !Array.isArray(body);
}

export async function loadDeckEnvelope(): Promise<StandardizedDeckEnvelope> {
  const [metadata, phases, milestones, rawUml, modDoc] = await Promise.all([
    getDeckJson<DeckMetadata>(DECK_DATA_PATHS.metadata, isRecord),
    getDeckJson<PhaseSummary[]>(DECK_DATA_PATHS.phases, Array.isArray),
    getDeckJson<MilestoneDetail[]>(DECK_DATA_PATHS.milestones, Array.isArray),
    getDeckJson<RawUmlBundle>(
      DECK_DATA_PATHS.umlBundle,
      (b) => isRecord(b) && Array.isArray(b.strings) && Array.isArray(b.classes) && Array.isArray(b.edges),
    ),
    getDeckJson<{ modules: ModuleEntry[] }>(DECK_DATA_PATHS.modulesBundle, (b) => isRecord(b) && Array.isArray(b.modules)),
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
  const loaded = await sharedHttpClient.get<ClassCfgBundle>(classCfgPath(classId));
  cfgCache.set(classId, loaded);
  return loaded;
}
