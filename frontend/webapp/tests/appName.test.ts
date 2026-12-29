// Words the page shares with the server: the app's name and the address of Compare. They must stay
// equal.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { APP_NAME } from '../src/constants/appInfo.ts';
import { hashOf } from '../src/constants/appTabs.ts';

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');

test('the server and both page titles carry the name of the app', () => {
  const metadata = read('../../../src/app_metadata/app_metadata.py');
  assert.equal(metadata.match(/^    NAME: str = "([^"]+)"/m)?.[1], APP_NAME);
  for (const page of ['../index.html', '../review.html']) {
    const title = read(page).match(/<title>([^<]*)<\/title>/)?.[1] ?? '';
    assert.ok(title.startsWith(APP_NAME), `${page}: ${title}`);
  }
});

test('the server, the app and the old page use one address for Compare', () => {
  const launcher = read('../../../src/app/launcher_constants/launcher_constants.py');
  assert.equal(launcher.match(/^    COMPARE_PAGE_HASH: str = "([^"]+)"/m)?.[1], hashOf('compare'));
  const link = read('../review.html').match(/href="index\.html([^"]*)"/)?.[1];
  assert.equal(link, hashOf('compare'));
});
