// The limiter's reaction text names the release time of the node, not that of the mode.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { LimiterPresetUiCatalog } from '../src/constants/limiterPresetUiCatalog.ts';
import type { LimiterReactionMode } from '../src/types/nodeChoices.ts';
import { reactionText } from '../src/workstation/limiterReaction.ts';

test('every limiter preset reads with its own release time', () => {
  for (const { values } of Object.values(LimiterPresetUiCatalog.PRESETS)) {
    const text = reactionText(values.reactionMode as LimiterReactionMode, Number(values.release));
    assert.ok(text.endsWith(` (${Number(values.release)} ms)`), text);
  }
  assert.equal(reactionText('fast', 50), 'Instant (50 ms)');
  assert.equal(reactionText('smooth', 75), 'Smooth (75 ms)');
});
