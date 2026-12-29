// Roadmap texts show as formatted words, not as raw Markdown.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { plainText, richTokens } = await import('../src/components/richTextTokens.ts');

test('code, bold, italics and links are told apart from plain text', () => {
  const tokens = richTokens('Add `eq` in **Phase 4** *(done)*, see [the plan](./docs/p.md).');
  assert.deepEqual(
    tokens.filter((token) => token.kind !== 'text'),
    [
      { kind: 'code', text: 'eq' },
      { kind: 'bold', text: 'Phase 4' },
      { kind: 'italic', text: '(done)' },
      { kind: 'link', text: 'the plan', href: './docs/p.md' },
    ]
  );
});

test('marks inside a code span stay as they are', () => {
  assert.deepEqual(richTokens('`src/api/*_controller/` and `a[0](b)`'), [
    { kind: 'code', text: 'src/api/*_controller/' },
    { kind: 'text', text: ' and ' },
    { kind: 'code', text: 'a[0](b)' },
  ]);
});

test('nested marks are removed from the plain words', () => {
  assert.equal(plainText('**Use `AudioNode`** and [`BACKLOG.md`](./BACKLOG.md)'), 'Use AudioNode and BACKLOG.md');
  assert.equal(plainText('2 * 3 * 4 is 24'), '2 * 3 * 4 is 24');
});
