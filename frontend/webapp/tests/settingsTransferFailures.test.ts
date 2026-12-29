// Every way an export or an import can fail ends in a message that says what happened.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { resetPage } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, ui } = await import('../src/workstation/wsState.ts');
const { exportSettings, importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');
const { buildReportChips, buildReportGroups, readImportReport } = await import('../src/workstation/importReportView.ts');
const realDocument = globalThis.document;

/** A chosen file with this content; size is its length unless a test says otherwise. */
const chosen = (content: string, size = content.length): File => ({ size, text: async () => content }) as unknown as File;

/** Every request from here on gets this answer; returns the paths that were asked. */
function serverAnswers(body: unknown, isAccepted = true): string[] {
  const asked: string[] = [];
  globalThis.fetch = (async (path: string) => {
    asked.push(path);
    return { ok: isAccepted, status: isAccepted ? 200 : 400, json: async () => body };
  }) as unknown as typeof fetch;
  return asked;
}

function serverIsGone(): void {
  globalThis.fetch = (async () => Promise.reject(new TypeError('Failed to fetch'))) as typeof fetch;
}

const toast = (): [string, string] => [ui.toast.message, ui.toast.variant];

beforeEach(() => {
  resetPage();
  connection.online = true;
  ui.importReport = null;
  ui.importReportOpen = false;
  Object.assign(ui.toast, { visible: false, message: '', variant: '' });
});

afterEach(() => {
  globalThis.document = realDocument;
});

test('a file that cannot be a settings file is refused before anything is sent', async () => {
  const cases: [File, RegExp][] = [
    [chosen('{}', 1048577), /larger than 1 MB/],
    [chosen('not json'), /not a settings file of Simply Voice/],
    [chosen('[1]'), /not a settings file of Simply Voice/],
    [chosen('7'), /not a settings file of Simply Voice/],
  ];
  const asked = serverAnswers({ success: true });
  for (const [file, message] of cases) {
    assert.equal(await importSettingsFile(file), false);
    assert.match(ui.toast.message, message);
    assert.equal(ui.toast.variant, 'error');
  }
  assert.equal(await importSettingsFile(null), false);
  assert.deepEqual(asked, []);
});

test('a file of a newer app is refused with its report', async () => {
  const report = { summary: { rejected: 1 } };
  serverAnswers({ success: false, message: 'Any wording of the app', data: { report, refusal: 'newer_schema' } }, false);
  assert.equal(await importSettingsFile(chosen('{}')), false);
  assert.deepEqual(toast(), ['The settings were not imported. The file comes from a newer version of Simply Voice.', 'error']);
  assert.equal(ui.importReportOpen, true);
  assert.equal(ui.importReport?.counts.rejected, 1);
});

test('a refused import shows the reason of the server', async () => {
  serverAnswers({ success: false, message: 'No section to import', data: { report: {} } }, false);
  assert.equal(await importSettingsFile(chosen('{}')), false);
  assert.deepEqual(toast(), ['The settings were not imported. No section to import', 'error']);
  serverAnswers({ success: false, message: 'Body too large' }, false);
  ui.importReportOpen = false;
  assert.equal(await importSettingsFile(chosen('{}')), false);
  assert.deepEqual(toast(), ['The settings were not imported. Body too large', 'error']);
  assert.equal(ui.importReportOpen, false, 'there is no report to show');
  serverIsGone();
  assert.equal(await importSettingsFile(chosen('{}')), false);
  assert.deepEqual(toast(), ['The settings were not imported. The app does not answer.', 'error']);
});

test('an import that is live but not saved is shown and not called refused', async () => {
  const settings = { nodes: { gate: { params: { thresh: -31 } } } };
  serverAnswers({ success: false, message: 'No room', data: { report: {}, settings, live_applied: true } }, false);
  assert.equal(await importSettingsFile(chosen('{}')), false);
  assert.deepEqual(toast(), ['The imported settings are in use but were not saved. No room', 'error']);
  assert.equal(nodeStates.gate.thresh, -31);
});

test('without the server, export and import say that it is not running', async () => {
  connection.online = false;
  const asked = serverAnswers({ success: true });
  for (const act of [exportSettings, () => importSettingsFile(chosen('{}'))]) {
    ui.toast.message = '';
    assert.equal(await act(), false);
    assert.match(ui.toast.message, /^The app is not running\. Start it to export or import settings\.$/);
  }
  assert.deepEqual(asked, []);
});

test('a refused or unanswered export names the reason', async () => {
  serverAnswers({ success: false, message: 'Disk is read-only' }, false);
  assert.equal(await exportSettings(), false);
  assert.deepEqual(toast(), ['Export failed: Disk is read-only', 'error']);
  serverAnswers({ success: true, data: {} });
  assert.equal(await exportSettings(), false);
  assert.deepEqual(toast(), ['Export failed: the app refused the export', 'error']);
  serverIsGone();
  assert.equal(await exportSettings(), false);
  assert.deepEqual(toast(), ['Export failed: The app does not answer.', 'error']);
});

test('an export downloads the document under the name of the server', async () => {
  const links: { href: string; download: string; click: () => void }[] = [];
  globalThis.document = {
    createElement: () => {
      const link = { href: '', download: '', click: () => links.push(link) };
      return link;
    },
    body: { appendChild: () => {}, removeChild: () => {} },
  } as unknown as Document;
  serverAnswers({ success: true, data: { document: { global: {} }, filename: 'mine.json' } });
  assert.equal(await exportSettings(), true);
  assert.deepEqual(links.map((link) => link.download), ['mine.json']);
  assert.deepEqual(toast(), ['↓ Exported mine.json', 'success']);
});

test('an export that the browser does not save is told', async () => {
  serverAnswers({ success: true, data: { document: { global: {} }, filename: 'mine.json' } });
  globalThis.document = { createElement: () => { throw new Error('blocked'); } } as unknown as Document;
  assert.equal(await exportSettings(), false);
  assert.deepEqual(toast(), ['Export failed: the browser did not save the file', 'error']);
});

test('the report counts each action and groups the rows by section', () => {
  const report = readImportReport({
    summary: { applied: 2, rejected: 1, clamped: 'many' },
    notes: ['upgraded', null],
    entries: [
      { path: 'nodes.gate.thresh', action: 'clamped', from: -200, to: -90, reason: 'below range' },
      { path: 'nodes.gate.release', action: 'applied', to: [1] },
      { path: 'mystery', from: {} },
    ],
  });
  assert.deepEqual(buildReportChips(report).map((chip) => `${chip.label} ${chip.count}`), ['Applied 2', 'Adjusted 0', 'Rejected 1', 'Skipped 0']);
  assert.deepEqual(report.notes, ['upgraded', '']);
  const groups = buildReportGroups(report);
  assert.deepEqual(groups.map((group) => [group.section, group.title, group.rows.length]), [['Node parameters', 'Noise Gate', 2], ['mystery', 'Mystery', 1]]);
  assert.deepEqual(groups[0].rows[0], { path: 'nodes.gate.thresh', name: 'Threshold', action: 'clamped', result: 'Adjusted', from: '-200', to: '-90', reason: 'below range' });
  assert.deepEqual([groups[0].rows[1].from, groups[0].rows[1].to], ['—', '1 value']);
  assert.deepEqual([groups[1].rows[0].action, groups[1].rows[0].from], ['skipped', 'a group of settings']);
  assert.deepEqual([buildReportGroups(null), readImportReport({ notes: 'x' }).notes], [[], []]);
});

test('the report names a setting as its dialog does', () => {
  const keys = ['gate.lookaheadMs', 'gate.floor', 'speech_gate.floorDb', 'speech_gate.failPolicy', 'denoise.failPolicy', 'gate.closeThresh'];
  const entries = keys.map((key) => ({ path: `nodes.${key.replace('.', '.params.')}`, action: 'applied', from: 1, to: 2 }));
  const report = readImportReport({ counts: { applied: keys.length }, entries });
  const names = buildReportGroups(report).flatMap((group) => group.rows.map((row) => row.name));
  assert.deepEqual(names.sort(), ['Close threshold', 'If detection fails', 'Level when closed', 'Level when closed', 'Look-ahead', "When the PC can't keep up"]);
});
