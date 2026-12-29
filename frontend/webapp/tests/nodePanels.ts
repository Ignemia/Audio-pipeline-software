// Every node dialog on the page of mountComponent.ts. Import it after appHarness.ts.
import { reactive, type Component } from 'vue';
import type { NodeBaseState, NodeId } from '../src/types/pipeline.ts';
import { mountComponent, PageNode } from './mountComponent.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

Object.assign(PageNode.prototype, { getContext: () => null }); // nothing is drawn
Object.assign(window, { devicePixelRatio: 1, requestAnimationFrame: () => 1, cancelAnimationFrame: () => {} });
Object.assign(globalThis, { requestAnimationFrame: () => 1, cancelAnimationFrame: () => {} });

export const PANELS: Record<NodeId, string> = {
  input: 'RaPanelInput', output: 'RaPanelOutput', anc_input: 'RaPanelAncInput', anc_filter: 'RaPanelAncFilter', aec: 'RaPanelAec', gate: 'RaPanelGate',
  speech_gate: 'RaPanelSpeechGate', denoise: 'RaPanelDenoise', hpf: 'RaPanelHpf', comp: 'RaPanelComp', eq: 'RaPanelEq', limiter: 'RaPanelLimiter',
};

export interface OpenPanel {
  type: NodeId;
  adv: boolean;
  nodeState: NodeBaseState;
  page: PageNode;
  unmount: () => void;
}

/** A component of the folder of the panels. */
export async function panelPart(name: string): Promise<Component> {
  return (await import(`../src/components/panels/${name}.vue`)).default;
}

/** The dialog of one node with its default settings, or with these ones changed. */
export async function openPanel(type: NodeId, adv: boolean, changes: Record<string, unknown> = {}): Promise<OpenPanel> {
  const nodeState = reactive({ ...createDefaultNodeStates()[type], ...changes }) as NodeBaseState;
  return { type, adv, nodeState, ...mountComponent(await panelPart(PANELS[type]), { type, nodeState, adv }) };
}

/** Every node dialog, in Basic and in Advanced. */
export async function openPanels(): Promise<OpenPanel[]> {
  const panels: OpenPanel[] = [];
  for (const type of Object.keys(PANELS) as NodeId[]) {
    for (const adv of [false, true]) panels.push(await openPanel(type, adv));
  }
  return panels;
}
