// Compare says why a take cannot be heard and why one is still there after it was to be deleted.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { answers, resetPage, takeMistakes } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaReviewSidebar } = await import('../src/components/RaReviewSidebar.vue');
const { default: RaReviewTrackCard } = await import('../src/components/RaReviewTrackCard.vue');
const { review } = await import('../src/review/reviewState.ts');
const { deleteTake, selectTake } = await import('../src/review/takeLibrary.ts');

const TAKE = { recording_id: 'one', raw_audio_url: '/raw', processed_audio_url: '/proc' };

test('a browser that makes no sound says so at the take, not as a missing list', async () => {
  assert.equal(await selectTake(TAKE), false); // the window of the test has no sound output
  assert.equal(review.loadError, false);
  const { page, unmount } = mountComponent(RaReviewTrackCard, { track: 'raw', name: 'Raw', isHeard: true });
  assert.match(page.find('.ra-track__wave-problem').textContent, /cannot play/);
  unmount();
});

test('a take that was not deleted says why, until the next try', async () => {
  resetPage();
  const shown = (): string[] => mountComponent(RaReviewSidebar).page.findAll('.ra-takes__error').map((line) => line.textContent);
  const key = `DELETE /api/recordings/${TAKE.recording_id}`;
  answers[key] = { isRefused: true, message: 'It is still being recorded.' };
  assert.equal(await deleteTake('one'), false);
  assert.deepEqual(shown(), ['The recording was not deleted. It is still being recorded.']);
  answers[key] = { isLost: true };
  await deleteTake('one');
  assert.deepEqual(shown(), ['The recording was not deleted. The app does not answer.']);
  delete answers[key];
  assert.equal(await deleteTake('one'), true);
  assert.deepEqual(shown(), []);
  takeMistakes(); // apiSamples.json has no DELETE: the real server would need a recording for it
});
