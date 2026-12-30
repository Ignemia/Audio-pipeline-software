// What the app reports in rare moments, made up for the layout check: every text of the status bar and every badge of the cards has to fit.
import { DspHealthUiConstants } from '../src/constants/dspHealthUiConstants.ts';

/** How the server treats a request: with an answer, with an error, or not at all. */
export type AnswerMode = 'answers' | 'refuses' | 'waits';

/** What the server says; `state` replaces values in the sample of `GET /api/state`. */
export interface ShownState {
  mode: AnswerMode;
  state: Record<string, unknown>;
  /** Replaces values in the sample of `GET /api/output-routing`. */
  routing?: Record<string, unknown>;
  /** The texts beside it are long too: every reading, what is monitored, and the badge of a speech gate that only detects. */
  isCrowded: boolean;
}

const LONG_DELAY_MS = 188;
export const LONG_FILTER_TIME_US = 12_340;

export const USUAL_STATE: ShownState = { mode: 'answers', state: {}, isCrowded: false };
/** Before the first answer. The app's window still has its first size then. */
export const CONNECTING_STATE: ShownState = { ...USUAL_STATE, mode: 'waits' };

const { KEY_DEGRADED, KEY_BYPASSED_NODES, KEY_FAILING_NODES, KEY_ERROR_COUNT, HEALTH_KEY, ERRORS_KEY } = DspHealthUiConstants;

const CROWDED_STATE: ShownState = { ...USUAL_STATE, isCrowded: true };
/** One filter heard alone has a long name. */
export const LONG_AUDITION = { mode: 'solo', selected_node_ids: ['hpf'] };
/** The chosen virtual input is not connected any more. */
const LOST_INPUT = 'CABLE-A Input (VB-Audio Virtual Cable A)';
const LOST_INPUT_ROUTING = {
  master_output_device: LOST_INPUT,
  status: { master: { device: LOST_INPUT, state: 'missing', message: `The output device '${LOST_INPUT}' was not found` } },
};
/** An estimate is longer than a measured delay. */
export const LONG_READINGS = {
  voice_delay_ms: 0,
  node_delays: [{ node_id: 'input', own_ms: LONG_DELAY_MS, total_ms: LONG_DELAY_MS }],
};

/** The report that all these nodes are in this list of problems; the copy for the monitor makes the number longer. */
function troubleWith(listKey: string, nodes: string[]): ShownState {
  const health = { [KEY_DEGRADED]: true, [listKey]: [...nodes, `${nodes[0]} (audition)`] };
  return { ...CROWDED_STATE, state: { [HEALTH_KEY]: health } };
}

/** The rare states by name. The first is there when the page loads, the next ones come while it is open. */
export function rareStates(nodes: string[]): [string, ShownState][] {
  const troubled = nodes.filter((id) => id !== 'speech_gate'); // its own badge is looked at instead
  return [
    ['filters switched off', troubleWith(KEY_BYPASSED_NODES, troubled)],
    ['filters with problems', troubleWith(KEY_FAILING_NODES, troubled)],
    ['errors', { ...CROWDED_STATE, state: { [ERRORS_KEY]: { [KEY_ERROR_COUNT]: 999 } } }],
    ['notice', { ...CROWDED_STATE, state: { settings_status: { warnings: ['A made-up warning'] } } }],
    ['virtual input gone', { ...CROWDED_STATE, routing: LOST_INPUT_ROUTING }],
    ['no sound', { ...CROWDED_STATE, state: { engine_status: 'ERROR' } }],
    ['no answer', { ...CROWDED_STATE, mode: 'refuses' }],
  ];
}
