// State of the preset bar: the library fetched for the open popup, and what its controls do.
import { reactive } from 'vue';
import { PRESET_TEXT, type VoicePitch } from '../constants/eqPresetConstants';
import type { NodeBaseState } from '../types/pipeline';
import { connection } from './connection';
import { createPreset, fetchLibrary, removePreset, updatePreset, type LibraryReply } from './eqPresetApi';
import {
  activePreset, curveFromState, guardActivePreset, keyForOption, loadPreset, ownKey, parsePresetKey, pitchKey,
  sameCurve, type EqPresetLibrary,
} from './eqPresets';
import { scheduleNodePreview } from './nodeParamQueue';
import { nodeStates, popup, redrawPopup } from './wsState';

export const eqPresetState = reactive<{
  library: EqPresetLibrary | null; // null and no error: still loading
  busy: boolean;
  error: string; // shown in the bar; the equalizer itself keeps working
  chosenPitch: VoicePitch | null;
}>({ library: null, busy: false, error: '', chosenPitch: null });

let loadSerial = 0; // a reply for an earlier opening of the popup is dropped
let fetchedFor: NodeBaseState | null = null; // the popup state the library was fetched for

/** How a change of the library ended; a change that was not sent must not look like a saved one. */
export type PresetChange = { outcome: 'done' } | { outcome: 'notSent' | 'failed'; error: string };

const NOT_SENT: PresetChange = { outcome: 'notSent', error: PRESET_TEXT.notSent };

/** The settings in the open equalizer popup, or null. */
const openState = (): NodeBaseState | null => (popup.nodeType === 'eq' ? popup.tempState : null);

guardActivePreset(() => {
  const state = openState();
  // The list of an earlier opening must not judge a newly opened curve.
  const library = eqPresetState.library;
  return state && library && state === fetchedFor ? { state, library } : null;
});

/** Fetch the library for a newly opened equalizer popup. */
export async function loadEqLibrary(): Promise<boolean> {
  const serial = ++loadSerial;
  fetchedFor = openState();
  eqPresetState.library = null;
  eqPresetState.error = '';
  eqPresetState.chosenPitch = parsePresetKey(openState()?._activePreset)?.pitch ?? eqPresetState.chosenPitch;
  if (!connection.online) {
    eqPresetState.error = PRESET_TEXT.offline;
    return false;
  }
  const reply = await fetchLibrary();
  if (serial !== loadSerial) return false;
  if (reply.ok) eqPresetState.library = reply.library;
  else eqPresetState.error = `${PRESET_TEXT.loadFailed}: ${reply.error}`;
  return reply.ok;
}

/** Put a preset into the open popup and let it be heard. */
function apply(state: NodeBaseState, key: string): boolean {
  const library = eqPresetState.library;
  if (!library || !loadPreset(state, library, key)) return false;
  redrawPopup();
  scheduleNodePreview('eq', state);
  return true;
}

/** Load the preset picked in the list; false when it is not known. */
export function choosePreset(value: string): boolean {
  const state = openState();
  const library = eqPresetState.library;
  const key = library ? keyForOption(library, value, eqPresetState.chosenPitch) : null;
  return state && key ? apply(state, key) : false;
}

/** Load the active preset for another pitch and keep that pitch for the next presets. */
export function choosePitch(pitch: VoicePitch): boolean {
  const state = openState();
  const library = eqPresetState.library;
  const active = state && library ? activePreset(library, state._activePreset) : null;
  if (!state || !active || active.own) return false;
  eqPresetState.chosenPitch = pitch;
  return apply(state, pitchKey(active.id, pitch));
}

/** Load a voice preset outside the popup, in the pitch in use; false when it could not be done. */
export async function loadVoicePreset(state: NodeBaseState, presetId: string): Promise<boolean> {
  if (!connection.online) return false;
  const pitch = parsePresetKey(state._activePreset)?.pitch ?? eqPresetState.chosenPitch;
  const reply = await fetchLibrary();
  if (!reply.ok) return false;
  const key = keyForOption(reply.library, presetId, pitch);
  return key !== null && loadPreset(state, reply.library, key);
}

/** Send one change of the library and take the new list. Only one change runs at a time. */
async function change(
  send: () => Promise<LibraryReply>, done: (savedId: string) => void = () => {}
): Promise<PresetChange> {
  if (eqPresetState.busy) return NOT_SENT;
  const serial = loadSerial;
  eqPresetState.busy = true;
  eqPresetState.error = '';
  let refreshAfter = false;
  try {
    const reply = await send();
    if (!reply.ok) return { outcome: 'failed', error: reply.error };
    if (serial !== loadSerial) {
      // The popup was opened again meanwhile: the change still happened, so finish it and take a new list.
      done(reply.savedId);
      refreshAfter = Boolean(openState());
      return { outcome: 'done' };
    }
    loadSerial += 1;
    eqPresetState.library = reply.library;
    done(reply.savedId);
    return { outcome: 'done' };
  } finally {
    eqPresetState.busy = false;
    if (refreshAfter) void loadEqLibrary();
  }
}

/** Save the curve in the popup as a new preset and select it. */
export function saveAsPreset(title: string): Promise<PresetChange> {
  const state = openState();
  if (!state) return Promise.resolve(NOT_SENT);
  const curve = curveFromState(state);
  return change(() => createPreset(title, curve), (savedId) => {
    if (popup.tempState !== state || !savedId || !sameCurve(curveFromState(state), curve)) return;
    state._activePreset = ownKey(savedId);
    scheduleNodePreview('eq', state);
  });
}

/** Give an own preset a new name. */
export const renamePreset = (id: string, title: string): Promise<PresetChange> =>
  change(() => updatePreset(id, { title }));

/**
 * Where the bar's error is told. A tight dialog has no line for it: a refused change is a message there, and
 * the reason a list did not load is the tooltip of the list.
 */
export function errorPlace(isTight: boolean, hasLibrary: boolean): 'line' | 'message' | 'tooltip' {
  if (!isTight) return 'line';
  return hasLibrary ? 'message' : 'tooltip';
}

/** Show a refused change in the bar; true only when the change was made. */
function reportInBar(result: PresetChange): boolean {
  if (result.outcome === 'failed') eqPresetState.error = result.error;
  return result.outcome === 'done';
}

/** Forget a deleted preset everywhere, so that Cancel or OK never names it again. */
function dropPresetKey(key: string): void {
  let dropped = false;
  for (const state of [popup.snapshot, popup.tempState, nodeStates.eq]) {
    if (state && state._activePreset === key) {
      state._activePreset = null;
      dropped = true;
    }
  }
  const state = openState();
  if (dropped && state) scheduleNodePreview('eq', state);
}

/** Delete an own preset; true once the backend did it. */
export async function deletePreset(id: string): Promise<boolean> {
  return reportInBar(await change(() => removePreset(id), () => dropPresetKey(ownKey(id))));
}

/** Take a preset off the list or bring it back; true once the backend did it. */
export async function setPresetHidden(id: string, hidden: boolean): Promise<boolean> {
  return reportInBar(await change(() => updatePreset(id, { hidden })));
}
