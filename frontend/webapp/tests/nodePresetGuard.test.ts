// The name of a node's preset goes as soon as one of its values is changed by hand, and only then.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, resetPage, sentTo, settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaNodeModal } = await import('../src/components/RaNodeModal.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');
const { calibrateGateRoomFloor } = await import('../src/workstation/gateCalibration.ts');
const { applyNodePopup, applyNodePreset, applyPopupToggle, cancelNodePopup, onPopupBodyMutated, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { nodeStates, popup } = await import('../src/workstation/wsState.ts');

beforeEach(async () => {
  cancelNodePopup();
  await settle();
  resetPage();
  connection.online = true;
});

test('a moved slider and a switch clear the preset, and it can be chosen again', async () => {
  const { page, unmount } = mountComponent(RaNodeModal);
  openNodePopup('gate');
  applyNodePreset('close_quiet');
  await nextTick();
  const select = page.find('.ra-preset-bar__select');
  assert.equal(select.attr('value'), 'close_quiet');
  page.find('#ra-popup-node-body').find('input[type="range"]').fire('input', { target: { value: '-40' } });
  await nextTick();
  assert.equal(popup.tempState?._activePreset, null);
  assert.equal(page.find('.ra-preset-bar__select').attr('value'), '');
  applyNodePreset('close_quiet');
  applyPopupToggle('sidechainEnabled', false);
  assert.equal(popup.tempState?._activePreset, null);
  applyNodePopup();
  await settle();
  assert.equal(sentTo('PUT /api/nodes/gate').at(-1)?.active_preset, null);
  unmount();
});

test('every preset stays chosen while its values stay', () => {
  for (const [type, presets] of Object.entries(NODE_PRESETS)) {
    for (const key of Object.keys(presets)) {
      openNodePopup(type as never);
      applyNodePreset(key);
      onPopupBodyMutated();
      assert.equal(popup.tempState?._activePreset, key, `${type} ${key}`);
      cancelNodePopup();
    }
  }
});

test('a value that no preset sets keeps the preset', () => {
  openNodePopup('input');
  applyNodePreset('far');
  applyPopupToggle('gainSmoothMs', 9);
  assert.equal(popup.tempState?._activePreset, 'far');
});

test('levels from a room calibration clear the preset', async () => {
  nodeStates.gate._activePreset = 'close_quiet';
  openNodePopup('gate');
  answers['GET /api/nodes/gate'] = { data: { params: { thresh: -61, closeThresh: -67 }, telemetry: { custom_metrics: { calibration_result: 'DONE' } } } };
  window.setTimeout = ((run: () => void) => setImmediate(run)) as unknown as typeof window.setTimeout; // no real wait
  assert.equal(await calibrateGateRoomFloor(), true);
  assert.deepEqual([nodeStates.gate._activePreset, popup.tempState?._activePreset, popup.snapshot?._activePreset], [null, null, null]);
});
