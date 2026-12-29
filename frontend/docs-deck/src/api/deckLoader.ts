import type {
  ClassCfgBundle,
  ClassEdgeKind,
  DecodedClass,
  DecodedEdge,
  DeckMetadata,
  MilestoneDetail,
  ModuleEntry,
  ModulesBundle,
  PhaseSummary,
  RawUmlBundle,
} from '../types/deck';
import { classCfgPath, DECK_DATA_PATHS } from './deckDataPaths';
import { getDeckJson, isRecord } from './deckJson';

export interface StandardizedDeckEnvelope {
  metadata: DeckMetadata;
  phases: PhaseSummary[];
  milestones: MilestoneDetail[];
  classes: DecodedClass[];
  edges: DecodedEdge[];
  modules: ModuleEntry[];
  moduleColumns: string[];
  layerOrder: string[];
}

const cfgCache = new Map<string, ClassCfgBundle>();

/**
 * Field order of a packed class, written by position by uml_bundle_packer.py:
 * id, name, module, file, line, docstring, bases, methods. Everything but the line
 * is a position in the string table; a method is [name, signature, doc].
 */
function decodeUmlBundle(raw: RawUmlBundle): { classes: DecodedClass[]; edges: DecodedEdge[] } {
  const strings = raw.strings;
  const classes: DecodedClass[] = raw.classes.map(([idIdx, nameIdx, modIdx, fileIdx, line, docIdx, basesIdx, methods]) => ({
    id: strings[idIdx] ?? '',
    name: strings[nameIdx] ?? '',
    module: strings[modIdx] ?? '',
    file: strings[fileIdx] ?? '',
    line,
    doc: strings[docIdx] ?? '',
    bases: basesIdx.map((baseIdx) => strings[baseIdx] ?? ''),
    methods: methods.map(([fnIdx, sigIdx, methodDocIdx]) => ({
      name: strings[fnIdx] ?? '',
      signature: strings[sigIdx] ?? '()',
      doc: strings[methodDocIdx] ?? '',
    })),
  }));
  const edges: DecodedEdge[] = raw.edges.map(([srcIdx, dstIdx, kindIdx]) => ({
    srcId: strings[srcIdx] ?? '',
    dstId: strings[dstIdx] ?? '',
    kind: (strings[kindIdx] ?? 'uses') as ClassEdgeKind,
  }));
  return { classes, edges };
}

/** Loads the files every page needs and unpacks the class graph. */
export async function loadDeckEnvelope(): Promise<StandardizedDeckEnvelope> {
  const [metadata, phases, milestones, rawUml, modDoc] = await Promise.all([
    getDeckJson<DeckMetadata>(DECK_DATA_PATHS.metadata, isRecord),
    getDeckJson<PhaseSummary[]>(DECK_DATA_PATHS.phases, Array.isArray),
    getDeckJson<MilestoneDetail[]>(DECK_DATA_PATHS.milestones, Array.isArray),
    getDeckJson<RawUmlBundle>(
      DECK_DATA_PATHS.umlBundle,
      (body) =>
        isRecord(body) && Array.isArray(body.strings) && Array.isArray(body.classes) && Array.isArray(body.edges),
    ),
    getDeckJson<ModulesBundle>(
      DECK_DATA_PATHS.modulesBundle,
      (body) =>
        isRecord(body) &&
        Array.isArray(body.modules) &&
        Array.isArray(body.columns) &&
        Array.isArray(body.layer_order),
    ),
  ]);
  const decoded = decodeUmlBundle(rawUml);
  return {
    metadata,
    phases,
    milestones,
    classes: decoded.classes,
    edges: decoded.edges,
    modules: modDoc.modules,
    moduleColumns: modDoc.columns,
    layerOrder: modDoc.layer_order,
  };
}

/** The flowcharts of one class, fetched when first asked for and then kept. */
export async function loadClassCfgLazy(classId: string): Promise<ClassCfgBundle> {
  const hit = cfgCache.get(classId);
  if (hit) return hit;
  const loaded = await getDeckJson<ClassCfgBundle>(
    classCfgPath(classId),
    (body) => isRecord(body) && isRecord(body.methods)
  );
  cfgCache.set(classId, loaded);
  return loaded;
}
