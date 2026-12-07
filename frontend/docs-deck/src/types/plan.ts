export type PlanStatus = 'plan' | 'plan_review' | 'approved' | 'implementing' | 'done';
export type PlanStereotype = 'class' | 'enum' | 'interface' | 'constants';
export type PlanChange = 'new' | 'edit' | 'existing';
export type PlanRelationKind = 'inherits' | 'implements' | 'composes' | 'uses';
export type PlanTestStatus = 'written' | 'pending';

export interface PlanResearchRef {
  id: string;
  label: string;
  url: string;
}

export interface PlanMethod {
  name: string;
  signature: string;
  doc: string;
}

export interface PlanClass {
  name: string;
  stereotype: PlanStereotype;
  change: PlanChange;
  layer: string;
  module: string;
  doc: string;
  attributes: string[];
  methods: PlanMethod[];
}

export interface PlanRelation {
  src: string;
  dst: string;
  kind: PlanRelationKind;
  label: string;
}

export interface PlanMessage {
  from: string;
  to: string;
  text: string;
  note: string;
}

export interface PlanSequence {
  id: string;
  title: string;
  participants: string[];
  messages: PlanMessage[];
}

export interface PlanStep {
  id: string;
  title: string;
  layer: string;
  files: string[];
  tests: string[];
  gate: string;
}

export interface PlanTest {
  id: string;
  file: string;
  name: string;
  verifies: string;
  threshold: string;
  status: PlanTestStatus;
}

export interface PlanDecision {
  id: string;
  text: string;
}

export interface PlanDoc {
  schema: number;
  milestone_id: string;
  task_id: string;
  version: string;
  status: PlanStatus;
  title: string;
  summary: string;
  source_md: string;
  research: PlanResearchRef[];
  classes: PlanClass[];
  relations: PlanRelation[];
  sequences: PlanSequence[];
  steps: PlanStep[];
  tests: PlanTest[];
  decisions: PlanDecision[];
}

export interface PlanIndexEntry {
  milestone_id: string;
  file: string;
}

export interface PlanIndex {
  schema: number;
  plans: PlanIndexEntry[];
}
