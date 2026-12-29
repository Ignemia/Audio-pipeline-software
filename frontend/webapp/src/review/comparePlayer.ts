// The one player of Compare: it plays through the browser and draws on the canvases of the track cards.
import { openAudioContext } from '../audio/openAudioContext.ts';
import { ReviewConstants } from './ReviewConstants.ts';
import { review, reviewCanvases } from './reviewState.ts';
import { TakePlayer } from './TakePlayer.ts';
import { WaveformRenderer } from './WaveformRenderer.ts';

export const comparePlayer = new TakePlayer(review, {
  openContext: () => openAudioContext(),
  readSound: (url) => fetch(url, { cache: 'no-store' }),
  /** Draw both waveforms with the playback position. */
  draw: (raw, processed, ratio) => {
    WaveformRenderer.draw(reviewCanvases.raw, raw, ratio, ReviewConstants.TRACKS.raw.color);
    WaveformRenderer.draw(reviewCanvases.proc, processed, ratio, ReviewConstants.TRACKS.proc.color);
  },
  requestFrame: (run) => requestAnimationFrame(run),
  cancelFrame: (id) => cancelAnimationFrame(id),
});
