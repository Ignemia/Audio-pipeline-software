// The marks under the sliders of the dialogs. A mark that names a value stands at the place that value has
// on its slider; one without a value only describes a direction.
import { AncUiConstants } from '../constants/ancUiConstants.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { GateUiConstants } from '../constants/gateUiConstants.ts';
import type { SliderRange } from '../constants/sliderRange.ts';
import { SpeechGateUiConstants } from '../constants/speechGateUiConstants.ts';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { whisperWord, yellWord } from './compressorWords.ts';
import { signedText } from './minusSign.ts';
import {
  LOG_SLIDER_STEPS, LOOKAHEAD_DEFAULT_MS, LOOKAHEAD_MAX_MS, LOOKAHEAD_MIN_MS, lookaheadToPlace, ONSET_MAX_MS,
  ONSET_MIN_MS, onsetToPlace,
} from './speechGateParams.ts';

/** A text under a slider and its place, from 0 at the left end to 1 at the right one. */
export interface SliderMark {
  place: number;
  text: string;
}

const MIDDLE = 0.5;
/** Longer than a mouse click or a key press. */
const CLICK_LENGTH_MS = 80;
const NORMAL_GATE_THRESH_DB = -48;
const FAR_VOICE_LEVEL_DB = -50;
const HALF_YELL_TAME_PCT = 50;
const SUBTLE_ANC_DEPTH_DB = -6;
const BALANCED_ANC_DEPTH_DB = -18;

/** A mark at a value of a linear slider. */
function mark(range: Pick<SliderRange, 'min' | 'max'>, value: number, name: string, unit = ''): SliderMark {
  return { place: (value - range.min) / (range.max - range.min), text: `${name} (${value}${unit})` };
}

/** A mark at a boost in dB, named like the value above the slider. */
function whisperMark(boostDb: number): SliderMark {
  const range = { min: CompressorUiConstants.MIN_WHISPER_BOOST_DB, max: CompressorUiConstants.MAX_WHISPER_BOOST_DB };
  const { place } = mark(range, boostDb, '');
  return { place, text: `${whisperWord(boostDb)} (${signedText(boostDb, 0)})` };
}

/** A mark at a yell clamp, named like the value above the slider and with the ratio it gives. */
function yellMark(amountPct: number): SliderMark {
  const range = { min: CompressorUiConstants.MIN_YELL_TAME_PCT, max: CompressorUiConstants.MAX_YELL_TAME_PCT };
  const { ratio } = CompressorMacroUiMapper.resolveBasic(amountPct, 0, CompressorUiConstants.DEFAULT_KNEE_DB);
  const { place } = mark(range, amountPct, '');
  return { place, text: `${yellWord(amountPct)} (${ratio}:1)` };
}

/** A mark at the noise cancelling strength that cuts this deep. */
function ancDepthMark(depthDb: number, name: string): SliderMark {
  const { place } = mark(AncUiConstants.STRENGTH_SLIDER, -depthDb / AncUiConstants.DEPTH_DB_PER_PCT, '');
  return { place, text: `${name} (${depthDb} dB)` };
}

const SAFE_ONSETS: SliderMark = {
  place: lookaheadToPlace(LOOKAHEAD_DEFAULT_MS) / LOG_SLIDER_STEPS,
  text: `Safe Onsets (${LOOKAHEAD_DEFAULT_MS} ms)`,
};

export const SENSITIVITY_MARKS: readonly SliderMark[] = [
  { place: 0, text: 'Clear Speech Only' }, { place: MIDDLE, text: 'Balanced' }, { place: 1, text: 'Whispers Too' },
];
export const MIN_LEVEL_MARKS: readonly SliderMark[] = [
  mark(SpeechGateUiConstants.MIN_LEVEL_SLIDER, SpeechGateUiConstants.MIN_LEVEL_SLIDER.min, 'Off'),
  mark(SpeechGateUiConstants.MIN_LEVEL_SLIDER, FAR_VOICE_LEVEL_DB, 'Far Voices'),
  mark(SpeechGateUiConstants.MIN_LEVEL_SLIDER, SpeechGateUiConstants.MIN_LEVEL_SLIDER.max, 'Close Mic'),
];
export const MIN_SPEECH_MARKS: readonly SliderMark[] = [
  { place: 0, text: `${ONSET_MIN_MS} ms` },
  { place: onsetToPlace(CLICK_LENGTH_MS) / LOG_SLIDER_STEPS, text: `Ignore Clicks (${CLICK_LENGTH_MS} ms)` },
  { place: 1, text: `${ONSET_MAX_MS / 1000} s` },
];
export const CLOSE_DELAY_MARKS: readonly SliderMark[] = [
  { place: 0, text: `Snappy (${SpeechGateUiConstants.BASIC_CLOSE_DELAY_SLIDER.min} ms)` },
  { place: MIDDLE, text: 'Natural' },
  { place: 1, text: `Smooth (${SpeechGateUiConstants.BASIC_CLOSE_DELAY_SLIDER.max / 1000} s)` },
];
export const LOOKAHEAD_MARKS: readonly SliderMark[] = [
  { place: 0, text: `Fast (${LOOKAHEAD_MIN_MS} ms)` }, SAFE_ONSETS, { place: 1, text: `Max (${LOOKAHEAD_MAX_MS / 1000} s)` },
];
/** The same marks for a card of half the width. */
export const LOOKAHEAD_SHORT_MARKS: readonly SliderMark[] = [
  { place: 0, text: `${LOOKAHEAD_MIN_MS} ms` }, SAFE_ONSETS, { place: 1, text: `${LOOKAHEAD_MAX_MS / 1000} s` },
];
export const GATE_THRESH_MARKS: readonly SliderMark[] = [
  mark(GateUiConstants.BASIC_THRESH_SLIDER, GateUiConstants.BASIC_THRESH_SLIDER.min, 'Quiet Room', ' dB'),
  mark(GateUiConstants.BASIC_THRESH_SLIDER, NORMAL_GATE_THRESH_DB, 'Normal', ' dB'),
  mark(GateUiConstants.BASIC_THRESH_SLIDER, GateUiConstants.BASIC_THRESH_SLIDER.max, 'Noisy Room', ' dB'),
];
export const WHISPER_MARKS: readonly SliderMark[] = [
  CompressorUiConstants.MIN_WHISPER_BOOST_DB, CompressorUiConstants.MODERATE_WHISPER_BOOST_DB,
  CompressorUiConstants.MAX_WHISPER_BOOST_DB,
].map(whisperMark);
export const YELL_MARKS: readonly SliderMark[] = [
  CompressorUiConstants.MIN_YELL_TAME_PCT, HALF_YELL_TAME_PCT, CompressorUiConstants.MAX_YELL_TAME_PCT,
].map(yellMark);
export const ANC_DEPTH_MARKS: readonly SliderMark[] = [
  ancDepthMark(SUBTLE_ANC_DEPTH_DB, 'Subtle'), ancDepthMark(BALANCED_ANC_DEPTH_DB, 'Balanced'),
  ancDepthMark(-AncUiConstants.STRENGTH_SLIDER.max * AncUiConstants.DEPTH_DB_PER_PCT, 'Maximum'),
];
