// The name of what is heard: for the status bar and for every recording of it.
import { MASTER_AUDITION_LABEL } from '../constants/auditionConstants';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { AUDITION_MODES } from '../types/pipeline';
import type { AuditionState, NodeId } from '../types/pipeline';

/** The title of a node. */
function displayName(nid: string): string {
  const meta = NODE_CATALOG_META[nid as NodeId];
  return meta ? meta.title : nid;
}

/** What is heard, as text. */
export function formatAuditionSelectionLabel(aud: AuditionState): string {
  const ids = Array.isArray(aud.selected_node_ids) ? aud.selected_node_ids : [];
  if (aud.mode === 'output') return MASTER_AUDITION_LABEL;
  if (aud.mode === 'input') return 'Mic Input';
  if (aud.mode === 'solo' && ids.length === 1) return `Solo (Mic Input → ${displayName(ids[0])})`;
  if (ids.length === 0) return aud.mode === 'multi' ? 'Microphone without filters' : MASTER_AUDITION_LABEL;
  return `Chain (${ids.map(displayName).join(' → ')})`;
}

/** The same name for a saved selection; the app's own label where its parts are missing. */
export function heardNameOf(mode: unknown, nodeIds: unknown, savedLabel: unknown): string {
  const known = AUDITION_MODES.find((candidate) => candidate === mode);
  if (known && Array.isArray(nodeIds)) {
    return formatAuditionSelectionLabel({ mode: known, selected_node_ids: nodeIds.map(String) });
  }
  return typeof savedLabel === 'string' ? savedLabel : '';
}
