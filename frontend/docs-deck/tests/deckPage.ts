// The deck's pages under node: a window, a document and mountComponent.
// Import the page under test with `await import` after this file.
import 'vue'; // loaded before the fake window and document, so Vue does not take them for a browser
import './deckHarness.ts';

Object.assign(globalThis, { window: {}, document: {} });

export const { mountComponent } = await import('../../shared/tests/mountComponent.ts');

/** Let what was asked for arrive and the page show it. */
export async function settle(): Promise<boolean> {
  for (let turn = 0; turn < 5; turn++) await new Promise((done) => setImmediate(done));
  return true;
}
