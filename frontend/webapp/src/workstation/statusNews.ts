// What a screen reader says when the status bar changes: one sentence for each change, nothing while all stays as it is.
import { ref, watch, type Ref } from 'vue';
import { ANSWERS_AGAIN_SENTENCE, NO_ANSWER_SENTENCE } from '../constants/toastConstants';
import { connection } from './connection';

/** The sentence of the last change; empty until the first one. */
export function useStatusNews(): Ref<string> {
  const news = ref('');
  watch(() => (connection.isConnecting ? null : connection.isOffline), (isOffline, wasOffline) => {
    if (isOffline) news.value = NO_ANSWER_SENTENCE;
    else if (wasOffline) news.value = ANSWERS_AGAIN_SENTENCE;
  });
  return news;
}
