// The UML page shows the flowcharts of the class that is chosen now, not of a late answer.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick, ref } from 'vue';
import './deckHarness.ts';

const { useClassCfg } = await import('../src/composables/useClassCfg.ts');

const bundleOf = (id: number) => ({ class_id: id, class_name: `C${id}`, file: '', methods: {} });

test('a late answer for the class chosen before is dropped', async () => {
  const chosen = ref(1);
  const answers = new Map<number, () => void>();
  const load = (id: number) =>
    new Promise<ReturnType<typeof bundleOf>>((done) => answers.set(id, () => done(bundleOf(id))));
  const { cfgBundle, cfgLoading } = useClassCfg(() => chosen.value, load);
  chosen.value = 2;
  await nextTick();
  answers.get(2)?.();
  await new Promise((done) => setImmediate(done));
  answers.get(1)?.();
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value?.class_id, 2);
  assert.equal(cfgLoading.value, false);
});

test('a failed load leaves no flowchart of another class and says why', async () => {
  const chosen = ref(1);
  const load = async (id: number) => {
    if (id === 2) throw new Error('not there');
    return bundleOf(id);
  };
  const { cfgBundle, cfgError } = useClassCfg(() => chosen.value, load);
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value?.class_id, 1);
  chosen.value = 2;
  await new Promise((done) => setImmediate(done));
  assert.equal(cfgBundle.value, null);
  assert.match(cfgError.value, /not there/);
});
