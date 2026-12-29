// What Compare shows; the templates read it.
import { reactive } from 'vue';
import type { RecordingTake, ReviewTrack } from '../types/review';
import { ReviewConstants } from './ReviewConstants.ts';

export const review = reactive({
  takes: [] as RecordingTake[],
  selectedTake: null as RecordingTake | null,
  activeTrack: ReviewConstants.TRACK_B as ReviewTrack,
  isPlaying: false,
  isLooping: false,
  positionSec: 0,
  durationSec: 0,
  loadError: false,
  isListed: false, // the app has answered with the list at least once
  volume: '1.0',
});

// Canvases registered by the track cards once mounted.
export const reviewCanvases: Record<ReviewTrack, HTMLCanvasElement | null> = { raw: null, proc: null };
