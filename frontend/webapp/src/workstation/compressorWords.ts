// The words for the two Basic amounts of the compressor. The value above a slider and the marks below it
// both take them from here, so one amount never has two names.
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';

/** A whisper boost in one word. */
export function whisperWord(boostDb: number): string {
  if (boostDb <= CompressorUiConstants.MIN_WHISPER_BOOST_DB) return 'Off';
  if (boostDb >= CompressorUiConstants.HEAVY_WHISPER_BOOST_DB) return 'Heavy';
  return boostDb >= CompressorUiConstants.MODERATE_WHISPER_BOOST_DB ? 'Moderate' : 'Gentle';
}

/** A yell clamp in one word. */
export function yellWord(amountPct: number): string {
  if (amountPct >= CompressorUiConstants.IRON_CLAMP_YELL_TAME_PCT) return 'Iron Clamp';
  return amountPct >= CompressorUiConstants.HEAVY_YELL_TAME_PCT ? 'Heavy' : 'Balanced';
}
