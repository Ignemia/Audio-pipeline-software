// The Basic slider "Target Output Volume" of the compressor changes the makeup gain over its whole range.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { CompressorUiConstants } from '../src/constants/compressorUiConstants.ts';
import { CompressorMacroUiMapper } from '../src/workstation/compressorMacroUiMapper.ts';

const STEP_DB = 0.5;

test('each step of the target volume changes the makeup gain by that step', () => {
  const { MIN_TARGET_VOL_DB: lowest, MAX_TARGET_VOL_DB: highest, DEFAULT_KNEE_DB: knee } = CompressorUiConstants;
  const makeup = (yellTame: number, target: number) => CompressorMacroUiMapper.resolveBasic(yellTame, target, knee).makeup;
  for (const yellTame of [0, 45, 100]) {
    for (let target = lowest; target < highest; target += STEP_DB) {
      const change = makeup(yellTame, target + STEP_DB) - makeup(yellTame, target);
      // Each of the two values is rounded to one decimal.
      assert.ok(Math.abs(change - STEP_DB) <= 0.1 + 1e-9, `${yellTame} %, ${target} dB: ${change}`);
    }
  }
});
