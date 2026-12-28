// The total delay is typed into OBS, so an old number must not stay when the app stops answering.
import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';
import './appHarness.ts';

const originalFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = originalFetch;
});

const { bridge } = await import('../src/workstation/wsState.ts');
const { refreshDspHealth } = await import('../src/workstation/wsBridge.ts');
const { delayHelp, NO_VALUE } = await import('../src/workstation/statsView.ts');
const { voiceDelayText } = await import('../src/workstation/statusBarTexts.ts');

test('a delay that can no longer be read becomes a dash', async () => {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
  Object.assign(bridge, { online: true, voiceDelayMs: 93 });
  assert.equal(await refreshDspHealth(), false);
  assert.equal(voiceDelayText(bridge.voiceDelayMs), NO_VALUE);
});

test('without a streaming virtual input the number is called incomplete', () => {
  assert.match(delayHelp(false), /Choose a virtual input first/);
  assert.doesNotMatch(delayHelp(true), /Choose a virtual input first/);
});
