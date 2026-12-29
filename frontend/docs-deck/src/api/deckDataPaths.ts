/** Addresses of the deck data files, relative to the page. */
export const DECK_DATA_ROOT = './deck_data/';

export const DECK_DATA_PATHS = {
  metadata: `${DECK_DATA_ROOT}metadata.json`,
  phases: `${DECK_DATA_ROOT}phases.json`,
  milestones: `${DECK_DATA_ROOT}milestones.json`,
  umlBundle: `${DECK_DATA_ROOT}uml.bundle.json`,
  modulesBundle: `${DECK_DATA_ROOT}modules.bundle.json`,
  planIndex: `${DECK_DATA_ROOT}plans/index.json`,
} as const;

/** Address of the control-flow chunk of one class. */
export function classCfgPath(classId: string): string {
  return `${DECK_DATA_ROOT}cfg/${encodeURIComponent(classId)}.json`;
}

/** Address of a file the plan index names, relative to the deck data folder. */
export function deckDataPath(file: string): string {
  return `${DECK_DATA_ROOT}${file}`;
}
