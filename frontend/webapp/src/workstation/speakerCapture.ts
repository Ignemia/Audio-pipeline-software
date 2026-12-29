// How the app listens to the speakers for the echo canceller, as GET /api/state tells it.
import { record, text } from './apiValues.ts';

/** LoopbackCaptureState in src/audio/loopback_reference_service/enums.py. */
export const CAPTURE_OPENING = 'opening';
export const CAPTURE_LOST = 'lost';

/** The state of the speaker capture; empty while the app does not say. */
export interface SpeakerCapture {
  state: string;
  /** Why the capture is lost, in the app's words. */
  reason: string;
}

/** Read the state of the speaker capture. */
export function readSpeakerCapture(value: unknown): SpeakerCapture {
  const { state, reason } = record(value);
  return { state: text(state), reason: text(reason) };
}

/** Why the sound of the speakers is missing; empty when nothing is wrong with it. */
export function missingSpeakerText({ state, reason }: SpeakerCapture): string {
  if (state === CAPTURE_OPENING) return 'The app is about to listen to your speakers.';
  if (state !== CAPTURE_LOST) return '';
  const text = 'The app cannot hear your speakers, so their echo stays.';
  return reason ? `${text} ${reason}.` : text;
}
