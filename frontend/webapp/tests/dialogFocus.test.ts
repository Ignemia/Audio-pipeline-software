// With an open dialog the Tab key stays in it, and closing it puts the keyboard back where it was.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick } from 'vue';
import './appHarness.ts';
import { body, firePage, mountComponent, PageNode } from './mountComponent.ts';

const { default: RaAddNodeDropup } = await import('../src/components/RaAddNodeDropup.vue');
const { default: RaContextMenu } = await import('../src/components/RaContextMenu.vue');
const { default: RaHelpPopover } = await import('../src/components/RaHelpPopover.vue');
const { default: RaImportReportModal } = await import('../src/components/RaImportReportModal.vue');
const { default: RaAppStatusBar } = await import('../src/components/RaAppStatusBar.vue');
const { default: RaHealthDialog } = await import('../src/components/RaHealthDialog.vue');
const { setOffline } = await import('../src/workstation/connection.ts');
const { engineHealth } = await import('../src/workstation/statePoll.ts');
const { ui } = await import('../src/workstation/wsState.ts');

const hasFocus = (node?: PageNode): boolean => (document as unknown as { activeElement: PageNode }).activeElement === node;
/** Press Tab; true when the page moved the focus itself. */
const tab = (shiftKey = false): boolean => !firePage(document, 'keydown', { key: 'Tab', shiftKey });
/** Let the page draw and move the focus. */
const drawn = async (): Promise<void> => {
  for (let turn = 0; turn < 3; turn++) await nextTick();
};

Object.assign(window, { matchMedia: () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }) });
const opener = new PageNode('button');
const { page } = mountComponent(RaImportReportModal);
mountComponent(RaHelpPopover);

test('Tab goes around in the dialog, and closing it gives the focus back', async () => {
  opener.focus();
  ui.importReportOpen = true;
  await drawn();
  assert.ok(hasFocus(page.find('[role="dialog"]')));
  const [first, last] = page.findAll('button');
  assert.equal(tab(), true);
  assert.ok(hasFocus(first));
  assert.equal(tab(), false, 'the browser goes on to the next one');
  tab(true);
  assert.ok(hasFocus(last));
  tab();
  assert.ok(hasFocus(first));
  body.focus(); // a press beside the controls
  tab();
  assert.ok(hasFocus(first));
  ui.importReportOpen = false;
  await drawn();
  assert.ok(hasFocus(opener));
  assert.equal(tab(), false, 'the page has the key again');
});

test('the health mark of the status bar opens its lines, and closing them gives the focus back', async () => {
  setOffline(false);
  engineHealth.dspHealth = { degraded: false, consecutive: 0, bypassed: [], failing: [], faulted: [], errorCount: 2, lastError: 'boom' };
  const mark = mountComponent(RaAppStatusBar).page.find('#ra-dsp-health-pill');
  const { page: report } = mountComponent(RaHealthDialog);
  assert.equal(mark.tag, 'button');
  assert.match(mark.attr('aria-label') ?? '', /^Errors: 2, opens What the app reports$/);
  mark.focus();
  mark.fire('click');
  await drawn();
  assert.ok(hasFocus(report.find('[role="dialog"]')));
  assert.deepEqual(report.find('.ra-health-list').findAll('div').map((line) => line.textContent), ['Errors since the start: 2. The sound kept running.', 'Last error: boom']);
  report.find('.ra-dialog-close').fire('click');
  await drawn();
  assert.equal(ui.healthOpen, false);
  assert.ok(hasFocus(mark));
  engineHealth.dspHealth = null;
});

test('"The app does not answer" opens what to do, without asking the app', async () => {
  setOffline(true);
  const { page: bar } = mountComponent(RaAppStatusBar);
  const { page: report } = mountComponent(RaHealthDialog);
  const mark = bar.find('#ra-live-telemetry-text').find('button');
  assert.equal(mark.textContent, 'The app does not answer');
  mark.focus();
  mark.fire('click');
  await drawn();
  assert.equal(ui.healthOpen, true);
  assert.deepEqual(report.find('.ra-health-list').findAll('div').map((line) => line.textContent), [
    'The app does not answer.', 'Check that the app is still running, and start it again if it is not. This page then connects by itself.',
  ]);
  ui.healthOpen = false;
  await drawn();
  assert.ok(hasFocus(mark));
  setOffline(false);
});

test('a help box over a dialog takes the keys and gives them back to the dialog', async () => {
  opener.focus();
  ui.importReportOpen = true;
  await drawn();
  const [first] = page.findAll('button');
  first.focus();
  ui.help = { key: 'comp_ratio', anchor: { left: 0, top: 0, bottom: 0 } };
  await drawn();
  tab();
  assert.ok(hasFocus(body.find('.ra-help-popover').find('button')));
  ui.help = null;
  await drawn();
  assert.ok(hasFocus(first));
  tab(true);
  assert.ok(hasFocus(page.findAll('button').at(-1)));
  ui.importReportOpen = false;
  await drawn();
});

test('a focus that the user moved elsewhere stays there', async () => {
  opener.focus();
  ui.help = { key: 'comp_ratio', anchor: { left: 0, top: 0, bottom: 0 } };
  await drawn();
  const other = new PageNode('input');
  other.focus();
  ui.help = null;
  await drawn();
  assert.ok(hasFocus(other));
});

test('the right-click menu gives the focus back before it does what was chosen', () => {
  opener.focus();
  let wasBack = false;
  const { page: menu } = mountComponent(RaContextMenu, {
    items: [{ action: 'open', label: 'Open settings' }], x: 0, y: 0, onChoose: () => (wasBack = hasFocus(opener)),
  });
  menu.find('button').focus();
  menu.find('button').fire('click');
  assert.equal(wasBack, true);
});

test('Escape in the menu of the filters puts the focus on its button, and leaves a focus elsewhere alone', () => {
  const { page: menu } = mountComponent(RaAddNodeDropup);
  for (const [inside, end] of [[menu.find('.ra-add-node__action'), menu.find('#ra-btn-add-node')], [opener, opener]]) {
    ui.dropupOpen = true;
    inside.focus();
    firePage(document, 'keydown', { key: 'Escape' });
    assert.equal(ui.dropupOpen, false);
    assert.ok(hasFocus(end));
  }
});
