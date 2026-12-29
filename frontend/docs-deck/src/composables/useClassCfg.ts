import { ref, watch } from 'vue';
import { loadClassCfgLazy } from '../api/deckLoader';
import type { ClassCfgBundle } from '../types/deck';

/** The flowcharts of the chosen class: loading state, error, and only the answer still wanted. */
export function useClassCfg(
  classId: () => string | undefined,
  loadCfg: (clsId: string) => Promise<ClassCfgBundle> = loadClassCfgLazy
) {
  const cfgBundle = ref<ClassCfgBundle | null>(null);
  const cfgLoading = ref(false);
  const cfgError = ref('');

  /** Load one class; an answer that arrives after another class was chosen is dropped. */
  async function refreshCfg(clsId: string): Promise<boolean> {
    /** False once another class was chosen. */
    const isWanted = (): boolean => classId() === clsId;
    cfgBundle.value = null;
    cfgError.value = '';
    cfgLoading.value = true;
    try {
      const loaded = await loadCfg(clsId);
      if (!isWanted()) return false;
      cfgBundle.value = loaded;
      return true;
    } catch (err) {
      if (isWanted()) cfgError.value = String(err);
      return false;
    } finally {
      if (isWanted()) cfgLoading.value = false;
    }
  }

  watch(
    classId,
    (clsId) => {
      if (clsId !== undefined) void refreshCfg(clsId);
    },
    { immediate: true }
  );

  return { cfgBundle, cfgLoading, cfgError, refreshCfg };
}
