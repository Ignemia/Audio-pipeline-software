// How each phase of the two gates shows: the word on the card and in the dialog, and the class of the live card.
import type { GateState, SpeechGateMode, VoiceActivityState } from '../types/pipeline';

/** What one phase looks like. */
export interface GateStateLook {
  badge: string;
  liveClass: string;
}

export const GATE_STATE_LOOKS: Record<GateState, GateStateLook> = {
  OPEN: { badge: 'OPEN', liveClass: 'is-open' },
  ATTACK: { badge: 'OPEN', liveClass: 'is-open' },
  HOLD: { badge: 'HOLD', liveClass: 'is-hold' },
  RELEASE: { badge: 'CLOSED', liveClass: 'is-release' },
  CLOSED: { badge: 'CLOSED', liveClass: 'is-closed' },
};

/** True for a word that names a phase of the noise gate. */
export function isGateState(word: string): word is GateState {
  return Object.prototype.hasOwnProperty.call(GATE_STATE_LOOKS, word);
}

/** The word for each phase of the speech gate. While it only observes, nothing is closed: the word says what is heard. */
export const SPEECH_GATE_WORDS: Record<SpeechGateMode, Record<VoiceActivityState, string>> = {
  gate: { SILENT: 'CLOSED', ONSET_DEBOUNCE: 'ONSET', ACTIVE: 'OPEN', HANGOVER: 'HOLD' },
  observe: { SILENT: 'SILENT', ONSET_DEBOUNCE: 'ONSET', ACTIVE: 'SPEECH', HANGOVER: 'SPEECH' },
};
