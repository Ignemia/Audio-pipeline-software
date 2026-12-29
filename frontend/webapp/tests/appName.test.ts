// The app's name, which the page, the two page titles and the server each need. They must stay equal.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { APP_NAME } from '../src/constants/appInfo.ts';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');

test('the server and both page titles carry the name of the app', () => {
  const metadata = read('../../../src/app_metadata/app_metadata.py');
  assert.equal(metadata.match(/^    NAME: str = "([^"]+)"/m)?.[1], APP_NAME);
  for (const page of ['../index.html', '../review.html']) {
    const title = read(page).match(/<title>([^<]*)<\/title>/)?.[1] ?? '';
    assert.ok(title.startsWith(APP_NAME), `${page}: ${title}`);
  }
});
