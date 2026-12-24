// The page's one spectrum stream: opened and closed from the popup, the choice, the backend and the tab.
import { ref, watch } from 'vue';
import { spectrumPrefs } from './spectrumPrefs';
import { SpectrumStream, wantsSpectrumStream } from './spectrumStream';
import { bridge, popup } from './wsState';

export const spectrumStream = new SpectrumStream({
  openSource: (url) => (typeof EventSource === 'undefined' ? null : new EventSource(url)),
  setTimer: (run, delayMs) => window.setTimeout(run, delayMs),
  clearTimer: (id) => window.clearTimeout(id),
});

const hidden = ref(document.hidden);
document.addEventListener('visibilitychange', () => {
  hidden.value = document.hidden;
});

watch(
  () => wantsSpectrumStream({
    eqPopupOpen: popup.nodeType === 'eq',
    showSpectrum: spectrumPrefs.showSpectrum,
    online: bridge.online,
    hidden: hidden.value,
  }),
  (wanted) => spectrumStream.setWanted(wanted),
  { immediate: true }
);
