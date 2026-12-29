// The UML page shows the flowcharts of the class that is chosen now, not of a late answer.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick, ref } from 'vue';
import './deckHarness.ts';

const { useClassCfg } = await import('../src/composables/useClassCfg.ts');

const bundleOf = (id: string) => ({ class_id: id, class_name: id, file: '', methods: {} });

test('a late answer for the class chosen before is dropped', async () => {
  const chosen = ref('A');
  const answers = new Map<string, () => void>();
  const load = (id: string) =>
    new Promise<ReturnType<typeof bundleOf>>((done) => answers.set(id, () => done(bundleOf(id))));
  const { cfgBundle, cfgLoading } = useClassCfg(() => chosen.value, load);
  chosen.value = 'B';
  await nextTick();
  answers.get('B')?.();
  await new Promise((done) => setImmediate(done));
  answers.get('A')?.();
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value?.class_id, 'B');
  assert.equal(cfgLoading.value, false);
});

test('a failed load can be tried again', async () => {
  let isOffline = true;
  const { cfgBundle, cfgError, refreshCfg } = useClassCfg(
    () => 'A',
    async (id: string) => {
      if (isOffline) throw new Error('offline');
      return bundleOf(id);
    }
  );
  await new Promise((done) => setImmediate(done));
  assert.match(cfgError.value, /offline/);
  isOffline = false;
  assert.equal(await refreshCfg('A'), true);
  assert.deepEqual([cfgBundle.value?.class_id, cfgError.value], ['A', '']);
});

test('a failed load leaves no flowchart of another class and says why', async () => {
  const chosen = ref('A');
  const load = async (id: string) => {
    if (id === 'B') throw new Error('not there');
    return bundleOf(id);
  };
  const { cfgBundle, cfgError } = useClassCfg(() => chosen.value, load);
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value?.class_id, 'A');
  chosen.value = 'B';
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value, null);
  assert.match(cfgError.value, /not there/);
});
