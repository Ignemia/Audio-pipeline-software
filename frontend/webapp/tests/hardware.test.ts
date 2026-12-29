// What the app says about this computer, in words: "Your PC", and the hint in AI Denoise.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { hardwareStore, refreshHardware } = await import('../src/workstation/hardwareStore.ts');
const { cardText, lowMemoryText, memoryText, modelWarningText, processorText } = await import('../src/constants/hardwareTexts.ts');
const { readHardwareReport } = await import('../src/workstation/hardwareApi.ts');
const { default: RaSettingsComputer } = await import('../src/components/RaSettingsComputer.vue');
const { default: RaDenoiseDeviceCard } = await import('../src/components/panels/RaDenoiseDeviceCard.vue');
const { denoiseStore } = await import('../src/workstation/denoiseStore.ts');
const { windowSize } = await import('../src/workstation/wsState.ts');

const HARDWARE = 'GET /api/hardware';
const TIGHT = { id: 'model_tight', node_id: 'denoise', model: 'dpdfnet8', device: 'cpu', basis: 'measured', numbers: { p95_ms: 8.24, limit_ms: 10 } };
const REPORT = {
  state: 'ready', tier: 'high', processor: { name: 'Test 9', cores: 12 }, memory_mb: 95924, warnings: [TIGHT],
  graphics: [{ key: 'gpu-1', name: 'Test Card', memory_mb: 11994 }],
};
const DEVICES = [{ key: 'cpu', kind: 'cpu', name: 'Processor', memory_mb: 0, used_by_games: false, untried: false, models: ['dpdfnet8', 'dpdfnet2'] }];

beforeEach(() => {
  resetPage();
  hardwareStore.report = null;
  denoiseStore.status = null;
});

test('an app that says nothing about the computer leaves the page as it was', async () => {
  answers[HARDWARE] = { isRefused: true };
  assert.equal(await refreshHardware(), false);
  assert.equal(hardwareStore.report, null);
  const { page, unmount } = mountComponent(RaDenoiseDeviceCard, { nodeState: { model: 'dpdfnet8', device: 'cpu' } });
  assert.equal(page.findAll('#ra-denoise-heavy').length, 0);
  unmount();
});

test('"Your PC" shows the class and the parts', async () => {
  answers[HARDWARE] = { data: REPORT };
  await refreshHardware();
  await settle();
  const { page, unmount } = mountComponent(RaSettingsComputer);
  assert.match(page.textContent, /High-end PC.*Test 9 · 12 cores.*Test Card · 12 GB.*96 GB/);
  unmount();
});

test('what is not known says so', () => {
  const report = readHardwareReport({ state: 'ready', tier: 'giant', processor: null, graphics: 'none' });
  assert.deepEqual([report.tier, report.processorName, report.graphics, report.memoryMb], [null, '', [], 0]);
  assert.deepEqual([processorText('', 0), memoryText(0), cardText('Card', 0)], ['Unknown', 'Unknown', 'Card']);
  assert.deepEqual([7990, 15800, 32450].map(memoryText), ['8 GB', '16 GB', '32 GB']);
});

test('a look that failed is not "no graphics card"', async () => {
  for (const [graphics, words] of [[null, /Graphics\s*Unknown/], [[], /Graphics\s*None found/]] as const) {
    hardwareStore.report = readHardwareReport({ ...REPORT, graphics });
    const { page, unmount } = mountComponent(RaSettingsComputer);
    assert.match(page.textContent, words);
    unmount();
  }
});

test('a PC of which no part is known has no class', () => {
  hardwareStore.report = readHardwareReport({ state: 'ready', tier: null, processor: {}, graphics: null, memory_mb: 0, warnings: [] });
  const { page, unmount } = mountComponent(RaSettingsComputer);
  assert.match(page.textContent, /Class\s*Unknown.*Graphics\s*Unknown/);
  assert.doesNotMatch(page.textContent, /Mid-range|None found/);
  unmount();
});

test('the hint is only for the chosen model on its device', () => {
  denoiseStore.status = { devices: DEVICES, models: [], inworld: {}, npu: {}, node: {} } as unknown as typeof denoiseStore.status;
  hardwareStore.report = readHardwareReport(REPORT);
  for (const [model, count] of [['dpdfnet8', 1], ['dpdfnet2', 0], ['auto', 0]] as const) {
    const { page, unmount } = mountComponent(RaDenoiseDeviceCard, { nodeState: { model, device: 'cpu' } });
    assert.equal(page.findAll('#ra-denoise-heavy').length, count, model);
    unmount();
  }
});

/** The texts below the two lists of the device card: which of trouble, hint and usual line are shown. */
function deviceCardTexts(node: object, hasLiveTab: boolean): string[] {
  denoiseStore.status = { devices: DEVICES, models: [], inworld: {}, npu: {}, node } as unknown as typeof denoiseStore.status;
  const { page, unmount } = mountComponent(RaDenoiseDeviceCard, { nodeState: { model: 'dpdfnet8', device: 'cpu', failPolicy: 'mute' }, hasLiveTab });
  const shown = ['trouble', 'heavy', 'restart-hint'].filter((id) => page.findAll(`#ra-denoise-${id}`).length > 0);
  const words = page.findAll('#ra-denoise-trouble').map((line) => line.textContent);
  unmount();
  return [...shown, ...words];
}

test('the first tab says that no noise is removed where the live card is a tab of its own', () => {
  const before = { ...windowSize };
  Object.assign(windowSize, { width: 720, height: 480 });
  const paused = "Noise removal paused: the PC can't keep up. Your microphone is muted.";
  assert.deepEqual(deviceCardTexts({ health: 'dry' }, true), ['trouble', paused]);
  assert.match(deviceCardTexts({ health: 'missing_model' }, true)[1], /^Noise removal is not active/);
  assert.match(deviceCardTexts({ health: 'fault' }, true)[1], /pick another model/);
  assert.deepEqual(deviceCardTexts({ health: 'dry' }, false), ['restart-hint'], 'the live card above the tabs says it');
  assert.deepEqual(deviceCardTexts({ health: 'running' }, true), ['restart-hint']);
  assert.deepEqual(deviceCardTexts({ health: 'dry', restart_required: true }, true), ['restart-hint']);
  hardwareStore.report = readHardwareReport(REPORT);
  assert.deepEqual(deviceCardTexts({ health: 'dry' }, true), ['trouble', paused], 'one text in a low window');
  assert.deepEqual(deviceCardTexts({ health: 'running' }, true), ['heavy']);
  Object.assign(windowSize, before);
});

test('a guess is called one, and a number stands only where there is one', () => {
  const [tight] = readHardwareReport(REPORT).warnings;
  const offered = ['dpdfnet8', 'dpdfnet2'];
  assert.match(modelWarningText(tight, 'cpu', offered), /^\*\*DPDFNet-8\*\* is close to the limit of your processor: it needs 8\.2 of 10 ms\..*\*\*DPDFNet-2\*\* is safer\.$/);
  assert.doesNotMatch(modelWarningText(tight, 'cpu', ['dpdfnet8']), /safer/);
  const guess = { ...tight, id: 'model_too_slow' as const, basis: 'guessed' as const, p95Ms: null };
  assert.match(modelWarningText(guess, 'directml', offered), /^Probably: .* is too slow for your graphics card\. The app/);
  assert.match(lowMemoryText(7.8), /only 8 GB of memory/);
  const failed = { ...guess, id: 'model_failed' as const, basis: 'measured' as const };
  assert.match(modelWarningText(failed, 'directml', offered), /^\*\*DPDFNet-8\*\* did not run on your graphics card/);
  assert.doesNotMatch(modelWarningText(failed, 'directml', offered), /is too slow for|close to the limit/);
});

test('two equal graphics cards are two rows with keys of their own', async (context) => {
  const warned = context.mock.method(console, 'warn', () => {});
  const card = (name: string): object => ({ key: name, name, memory_mb: 8192 });
  const report = (...names: string[]) => readHardwareReport({ ...REPORT, graphics: names.map(card) });
  hardwareStore.report = report('Twin', 'Twin');
  const { page, unmount } = mountComponent(RaSettingsComputer);
  // New cards at both ends make Vue compare the keys.
  hardwareStore.report = report('New', 'Twin', 'Twin', 'Other');
  await settle();
  assert.equal(page.findAll('.ra-computer__card').length, 4);
  assert.deepEqual(warned.mock.calls.map((call) => String(call.arguments[0])), []);
  unmount();
});
