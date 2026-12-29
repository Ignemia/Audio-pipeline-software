import type { SliderRange } from './sliderRange.ts';

/** Echo cancellation values of the live telemetry. */
export class AecUiConstants {
  static TELEM_ERLE_DB = 'erle_db';
  static TELEM_LOOPBACK_DBFS = 'loopback_dbfs';
  static TELEM_LOOPBACK_ACTIVE = 'loopback_active';
  static TELEM_STATE = 'aec_state';
  static TELEM_HOWL_BINS = 'howl_bins_suppressed';
  static TELEM_DEREVERB_DB = 'dereverb_reduction_db';
  static TELEM_DTD_ACTIVE = 'dtd_active';
  static TELEM_DELAY_MS = 'estimated_delay_ms';
  static TELEM_DELAY_LOCKED = 'delay_locked';
  static STATE_IDLE = 'IDLE_NO_REF';

  // The sliders of the dialog.
  static readonly TAIL_SLIDER: SliderRange = { min: 32, max: 256, step: 8 };
  static readonly MANUAL_DELAY_SLIDER: SliderRange = { min: 0, max: 250, step: 1 };
  static readonly STEP_SIZE_SLIDER: SliderRange = { min: 0.2, max: 0.85, step: 0.01 };
  static readonly DTD_SLIDER: SliderRange = { min: 0.1, max: 0.9, step: 0.025 };
  static readonly RES_DEPTH_SLIDER: SliderRange = { min: 0, max: 36, step: 0.5 };
  static readonly GAIN_FLOOR_SLIDER: SliderRange = { min: -60, max: -6, step: 1 };
  static readonly STRENGTH_SLIDER: SliderRange = { min: 0, max: 100, step: 1 };
  static readonly ROOM_RT60_SLIDER: SliderRange = { min: 150, max: 1200, step: 25 };
  static readonly EARLY_REFLECT_SLIDER: SliderRange = { min: 20, max: 60, step: 2 };
}
