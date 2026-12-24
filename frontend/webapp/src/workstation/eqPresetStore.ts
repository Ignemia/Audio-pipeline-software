// State of the preset bar: the library fetched for the open popup, and what its controls do.
import { reactive } from 'vue';
import { PRESET_TEXT, type VoicePitch } from '../constants/eqPresetConstants';
import type { NodeBaseState } from '../types/pipeline';
import { createPreset, fetchLibrary, removePreset, updatePreset, type LibraryReply } from './eqPresetApi';
import {
  activePreset, curveFromState, guardActivePreset, keyForOption, loadPreset, ownKey, parsePresetKey, pitchKey,
  type EqPresetLibrary,
} from './eqPresets';
import { scheduleNodePreview } from './wsSync';
import { bridge, nodeStates, popup } from './wsState';

export const eqPresetState = reactive<{
  library: EqPresetLibrary | null;
  loading: boolean;
  busy: boolean;
  error: string; // shown in the bar; the equalizer itself keeps working
  chosenPitch: VoicePitch | null;
}>({ library: null, loading: false, busy: false, error: '', chosenPitch: null });

let loadSerial = 0; // a reply for an earlier opening of the popup is dropped
let fetchedFor: NodeBaseState | null = null; // the popup state the library was fetched for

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
  eqPresetState.busy = false;
  eqPresetState.error = '';
  eqPresetState.chosenPitch = parsePresetKey(openState()?._activePreset)?.pitch ?? eqPresetState.chosenPitch;
  eqPresetState.loading = bridge.online;
  if (!bridge.online) {
    eqPresetState.error = PRESET_TEXT.offline;
    return false;
  }
  const reply = await fetchLibrary();
  if (serial !== loadSerial) return false;
  eqPresetState.loading = false;
  if (reply.ok) eqPresetState.library = reply.library;
  else eqPresetState.error = `${PRESET_TEXT.loadFailed}: ${reply.error}`;
  return reply.ok;
}

function apply(state: NodeBaseState, key: string): boolean {
  const library = eqPresetState.library;
  if (!library || !loadPreset(state, library, key)) return false;
  popup.renderKey += 1;
  scheduleNodePreview('eq', state);
  return true;
}

export function choosePreset(value: string): boolean {
  const state = openState();
  const library = eqPresetState.library;
  const key = library ? keyForOption(library, value, eqPresetState.chosenPitch) : null;
  return state && key ? apply(state, key) : false;
}

export function choosePitch(pitch: VoicePitch): boolean {
  const state = openState();
  const library = eqPresetState.library;
  const active = state && library ? activePreset(library, state._activePreset) : null;
  if (!state || !active || active.own) return false;
  eqPresetState.chosenPitch = pitch;
  return apply(state, pitchKey(active.id, pitch));
}

/** Send one change of the library and take the new list; the error text, empty when it worked. */
async function change(send: () => Promise<LibraryReply>, done: (savedId: string) => void = () => {}): Promise<string> {
  if (eqPresetState.busy) return '';
  const serial = loadSerial;
  eqPresetState.busy = true;
  eqPresetState.error = '';
  const reply = await send();
  if (serial !== loadSerial) {
    // The popup was opened again meanwhile: the change still happened, so finish it and take a new list.
    if (!reply.ok) return reply.error;
    done(reply.savedId);
    if (openState() && !eqPresetState.busy) void loadEqLibrary();
    return '';
  }
  eqPresetState.busy = false;
  if (!reply.ok) return reply.error;
  eqPresetState.library = reply.library;
  done(reply.savedId);
  return '';
}

export function saveAsPreset(title: string): Promise<string> {
  const state = openState();
  if (!state) return Promise.resolve('');
  const curve = curveFromState(state);
  return change(() => createPreset(title, curve), (savedId) => {
    if (popup.tempState !== state || !savedId) return;
    state._activePreset = ownKey(savedId); // the guard takes it back if the curve moved meanwhile
    scheduleNodePreview('eq', state);
  });
}

export const renamePreset = (id: string, title: string): Promise<string> => change(() => updatePreset(id, { title }));

/** Forget a deleted preset everywhere, so that Cancel or OK never names it again. */
function dropPresetKey(key: string): void {
  for (const state of [popup.snapshot, popup.tempState, nodeStates.eq]) {
    if (state && state._activePreset === key) state._activePreset = null;
  }
  const state = openState();
  if (state) scheduleNodePreview('eq', state);
}

export async function deletePreset(id: string): Promise<boolean> {
  const error = await change(() => removePreset(id), () => dropPresetKey(ownKey(id)));
  eqPresetState.error = error;
  return !error;
}

export async function setPresetHidden(id: string, hidden: boolean): Promise<boolean> {
  const error = await change(() => updatePreset(id, { hidden }));
  eqPresetState.error = error;
  return !error;
}
