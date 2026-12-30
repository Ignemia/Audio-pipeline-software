// What a screen reader says when the status bar changes: one sentence for each change, nothing while all stays as it is.
import { ref, watch, type Ref } from 'vue';
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants';
import { ANSWERS_AGAIN_SENTENCE, NO_ANSWER_SENTENCE } from '../constants/toastConstants';
import { connection } from './connection';
import { healthPill } from './healthPill';

/** What the status bar says now: that the app does not answer, or the word of the health mark; empty while neither is known. */
function statusNow(): string {
  if (connection.isConnecting) return '';
  if (connection.isOffline) return NO_ANSWER_SENTENCE;
  return healthPill.value.visible ? healthPill.value.word : '';
}

/** The sentence for a change; `before` is empty at the start. */
function newsOf(status: string, before: string): string {
  if (status === NO_ANSWER_SENTENCE) return status;
  const isHealthy = status === DspHealthUiConstants.LABEL_HEALTHY;
  if (before === NO_ANSWER_SENTENCE) return isHealthy ? ANSWERS_AGAIN_SENTENCE : `${ANSWERS_AGAIN_SENTENCE} Status: ${status}.`;
  return isHealthy && before === '' ? '' : `Status: ${status}.`;
}

/** The sentence of the last change; empty until the first one. */
export function useStatusNews(): Ref<string> {
  const news = ref('');
  let before = '';
  watch(statusNow, (status) => {
    if (status === '' || status === before) return; // not known for a moment is no news
    news.value = newsOf(status, before);
    before = status;
  }, { immediate: true });
  return news;
}
