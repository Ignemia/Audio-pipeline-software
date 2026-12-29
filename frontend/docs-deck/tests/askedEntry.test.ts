// An address that names a function or plan which is gone must not show another one in its place.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { askedOrFirst } from '../src/components/askedEntry.ts';

const NAMES = ['first', 'second'];
const same = (name: string): string => name;

test('the address picks by name, and only no name means the first', () => {
  assert.equal(askedOrFirst(NAMES, same, 'second'), 'second');
  assert.equal(askedOrFirst(NAMES, same, undefined), 'first');
  assert.equal(askedOrFirst(NAMES, same, 'gone'), undefined);
});

test('the class page and the plan view say that the asked one is not there', () => {
  const source = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');
  assert.match(source('../src/pages/RaPageUmlGraph.vue'), /There is no function "\{\{ selectedFnName \}\}"/);
  assert.match(source('../src/components/RaPlanView.vue'), /There is no plan "\{\{ task \}\}"/);
});
