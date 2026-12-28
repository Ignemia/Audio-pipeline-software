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
  cls?: number;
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
  status_label: string;
  tasks: MilestoneTask[];
  done_tasks: number;
  total_tasks: number;
}

export interface DeckMetadata {
  project: string;
  phase_count: number;
  milestone_count: number;
  class_count: number;
  edge_count: number;
  module_count: number;
}

export interface RawUmlBundle {
  version: number;
  strings: string[];
  classes: Array<[number, number, number, number, number, number, number[], Array<[number, number, number, number]>]>;
  edges: Array<[number, number, number]>;
}

export interface DecodedMethodMeta {
  name: string;
  signature: string;
  kind: string;
  doc: string;
}

export interface DecodedClass {
  id: number;
  name: string;
  module: string;
  file: string;
  line: number;
  doc: string;
  bases: string[];
  methods: DecodedMethodMeta[];
}

export interface DecodedEdge {
  srcId: number;
  dstId: number;
  kind: string;
}

export interface ModuleEntry {
  module: string;
  layer: string;
  inputs: string[];
  outputs: string[];
  class_ids: number[];
  class_names: string[];
}

export interface CfgMethodDoc {
  fn: string;
  start_line: number;
  end_line: number;
  nodes: Array<[number, string, string]>;
  edges: Array<[number, number, string]>;
}

export interface ClassCfgBundle {
  class_id: number;
  class_name: string;
  file: string;
  methods: Record<string, CfgMethodDoc>;
}
