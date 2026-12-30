// What a screen reader says when the download of a model ends: that it is installed, or why it failed.
import { ref, watch, type Ref } from 'vue';
import { isDownloadActive, type DownloadState } from './modelsApi';

/** One model file as a card shows it. */
export interface DownloadedModel {
  title: string;
  state: DownloadState;
  isInstalled: boolean;
  error: string;
}

/** How the download of this model ended; empty when it was cancelled. */
function resultOf(model: DownloadedModel): string {
  if (model.state === 'failed') return `${model.title}: the download failed. ${model.error}`.trim();
  return model.isInstalled || model.state === 'done' ? `${model.title} is installed.` : '';
}

/**
 * The result of the last download; empty while one runs, so that the same result is spoken again.
 * `refusal` says why a wish about a download was turned down; empty for none.
 */
export function useDownloadNews(models: () => DownloadedModel[], refusal: () => string): Ref<string> {
  const news = ref('');
  let active: string[] = [];
  watch(models, (now) => {
    const ended = now.filter((model) => active.includes(model.title) && !isDownloadActive(model.state));
    const started = now.filter((model) => isDownloadActive(model.state)).map((model) => model.title);
    if (ended.length > 0) news.value = ended.map(resultOf).filter(Boolean).join(' ');
    else if (started.some((title) => !active.includes(title))) news.value = '';
    active = started;
  }, { immediate: true });
  watch(refusal, (reason) => { news.value = reason; });
  return news;
}
