// The page's one spectrum stream: opened and closed from the popup, the choice, the backend and the tab.
import { reactive, ref, watch } from 'vue';
import { QuietWatch } from './eqPlotNotice';
import { outputGainInSpectrum, seriesToDraw } from './spectrumLayer';
import { spectrumPrefs } from './spectrumPrefs';
import { isWithoutAudio, SpectrumStream, wantsSpectrumStream } from './spectrumStream';
import { bridge, popup } from './wsState';

export const spectrumStream = new SpectrumStream({
  /** Open the event stream; null where the browser has none. */
  openSource: (url) => (typeof EventSource === 'undefined' ? null : new EventSource(url)),
  /** Run once after the delay. */
  setTimer: (run, delayMs) => window.setTimeout(run, delayMs),
  /** Drop a waiting run. */
  clearTimer: (id) => window.clearTimeout(id),
});

/** What the plot says about the spectrum; kept here because the panel is rebuilt on every preset change. */
export const spectrumStatus = reactive({ failed: false, quiet: false, noAudio: false });

const quietWatch = new QuietWatch((quiet) => {
  spectrumStatus.quiet = quiet;
}, (run, delayMs) => window.setTimeout(run, delayMs), (id) => window.clearTimeout(id));

spectrumStream.subscribe((frame, failed) => {
  spectrumStatus.failed = failed;
  spectrumStatus.noAudio = isWithoutAudio(frame);
  const outGainDb = popup.tempState ? outputGainInSpectrum(popup.tempState) : 0;
  quietWatch.note(seriesToDraw(frame, spectrumPrefs.viewAb, outGainDb).length > 0);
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
  (wanted) => {
    spectrumStream.setWanted(wanted);
    if (wanted) quietWatch.note(false);
    else quietWatch.stop();
  },
  { immediate: true }
);
