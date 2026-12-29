// What the page knows of the app is kept by topic, and only the module of a topic changes it.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { test } from 'node:test';

const SOURCES = new URL('../src/', import.meta.url);
/** The stores and the modules that own them. */
const OWNERS: Record<string, string> = {
  appFacts: 'appFacts.ts',
  audioDevices: 'audioDevices.ts',
  calibration: 'gateCalibration.ts',
  connection: 'connection.ts',
  engineHealth: 'statePoll.ts',
  listening: 'wsAudition.ts',
  liveMonitor: 'wsTransport.ts',
  liveValues: 'telemetryFeed.ts',
  recording: 'abRecording.ts',
};

/** Finds what changes a store: a new value, a changed set or list, or Object.assign. */
function changesOf(store: string): RegExp {
  const changed = '(?:[-+*/|&?]*=(?![=>])|\\+\\+|--|\\.(?:add|delete|clear|push|splice)\\()';
  return new RegExp(`(?<![\\w.])${store}\\.\\w+\\s*${changed}|Object\\.assign\\(${store}\\b`);
}

test('only the module of a topic changes its values', () => {
  const files = readdirSync(SOURCES, { recursive: true, encoding: 'utf8' }).filter((name) => /\.(ts|vue)$/.test(name));
  const texts = files.map((name) => ({ name: basename(name), text: readFileSync(new URL(name.replaceAll('\\', '/'), SOURCES), 'utf8') }));
  for (const [store, owner] of Object.entries(OWNERS)) {
    const writers = texts.filter(({ text }) => changesOf(store).test(text)).map(({ name }) => name);
    assert.deepEqual(writers, [owner], store);
  }
});
