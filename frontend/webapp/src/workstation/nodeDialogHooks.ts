// What the dialogs of single nodes do besides showing the node's values. A node without an entry needs nothing here.
import type { NodeBaseState, NodeId } from '../types/pipeline';
import { loadEqLibrary } from './eqPresetStore';
import { refreshEqResponse } from './eqResponseStore';
import { forgetBuffer, rememberBuffer, restoreMic, takeChosenMic } from './micInputDialog';
import type { GlobalSyncPayload } from './settingsSave';

/** The moments of a dialog a node can take part in. */
interface NodeDialogHooks {
  /** The dialog was opened. */
  onOpened?: () => void;
  /** The dialog took the node's values: when it opened, and again after the app restarted. */
  onFilled?: () => void;
  /** OK: the global settings to save with the node. */
  onSaved?: (nodeState: NodeBaseState) => GlobalSyncPayload | undefined;
  /** Cancel: put back what the dialog changed outside the node. */
  onCancelled?: (before: NodeBaseState, nodeState: NodeBaseState) => void;
  /** The dialog closes or its values were replaced: nothing is put back any more. */
  onDropped?: () => void;
}

/** Load what the equalizer's dialog shows from the app. */
function loadEqDialog(): void {
  void refreshEqResponse();
  void loadEqLibrary();
}

const HOOKS: Partial<Record<NodeId, NodeDialogHooks>> = {
  input: { onOpened: rememberBuffer, onSaved: takeChosenMic, onCancelled: restoreMic, onDropped: forgetBuffer },
  eq: { onFilled: loadEqDialog },
};

/** What the dialog of this node does besides showing its values. */
export function dialogHooks(nodeId: NodeId): NodeDialogHooks {
  return HOOKS[nodeId] ?? {};
}
