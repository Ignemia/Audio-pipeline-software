/** The pages of the deck, in the order of their tabs. */
export const DECK_PAGES = ['main', 'phase', 'milestones', 'milestone', 'uml', 'module'] as const;
export type DeckPageId = (typeof DECK_PAGES)[number];

/** The tabs of a milestone's page, the first one shown when none is named. */
export const MILESTONE_TABS = ['progress', 'plan'] as const;
export type MilestoneTabId = (typeof MILESTONE_TABS)[number];

export interface NavState {
  page: DeckPageId;
  tab?: MilestoneTabId;
  p?: string;
  m?: string;
  task?: string;
  mod?: string;
  /** The name of a class, or the dotted name of a file with functions of its own. */
  cls?: string;
  fn?: string;
}

export interface PhaseSummary {
  id: string;
  number: number;
  title: string;
  goal: string;
  milestone_ids: string[];
  done_count: number;
  total_count: number;
}

export interface DeliverableItem {
  done: boolean;
  text: string;
}

export interface MilestoneTask {
  id: string;
  title: string;
  done: number;
  total: number;
  deliverables: DeliverableItem[];
}

export type MilestoneStatus = 'done' | 'in_progress' | 'pending';

export interface MilestoneDetail {
  id: string;
  /** M07, or a name such as M-GUI. */
  label: string;
  phase_id: string;
  title: string;
  focus: string;
  status: MilestoneStatus;
  tasks: MilestoneTask[];
  done_tasks: number;
  total_tasks: number;
}

export interface DeckMetadata {
  phase_count: number;
  milestone_count: number;
  class_count: number;
  edge_count: number;
  module_count: number;
}

export interface RawUmlBundle {
  strings: string[];
  classes: Array<[number, number, number, number, number, number, number[], Array<[number, number, number]>]>;
  edges: Array<[number, number, number]>;
}

export interface DecodedMethodMeta {
  name: string;
  signature: string;
  doc: string;
}

export interface DecodedClass {
  /** Names the class in the address and its flowchart file; other classes do not change it. */
  id: string;
  name: string;
  module: string;
  file: string;
  line: number;
  doc: string;
  bases: string[];
  methods: DecodedMethodMeta[];
}

export type ClassEdgeKind = 'inherits' | 'uses';

export type CfgNodeKind =
  | 'entry'
  | 'stmt'
  | 'branch'
  | 'loop'
  | 'try'
  | 'except'
  | 'finally'
  | 'return'
  | 'raise'
  | 'exit';

export interface DecodedEdge {
  srcId: string;
  dstId: string;
  kind: ClassEdgeKind;
}

export interface ModuleEntry {
  module: string;
  layer: string;
  /** Position of the module's column in ModulesBundle.columns; -1 for a package without one. */
  column: number;
  inputs: string[];
  /** Ids of its classes, and of its files with functions outside of classes. */
  class_ids: string[];
  /** How many of them are classes. */
  class_count: number;
}

export interface ModulesBundle {
  /** The titles of the module map's columns, left to right. */
  columns: string[];
  /** The layer names of plans, left to right. */
  layer_order: string[];
  modules: ModuleEntry[];
}

export interface CfgMethodDoc {
  fn: string;
  nodes: Array<[number, CfgNodeKind, string]>;
  edges: Array<[number, number, string]>;
}

export interface ClassCfgBundle {
  class_id: string;
  class_name: string;
  file: string;
  methods: Record<string, CfgMethodDoc>;
}
