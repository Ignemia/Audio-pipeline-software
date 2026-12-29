// The level meters: their scale and the word for a level below it.
/** Shown in place of a level that is below what the meters read. */
export const SILENCE_TEXT = 'Silence';

/** The scale of the level bars of the input and output, on the card and in the dialog. */
export class LevelMeterUiConstants {
  static FLOOR_DBFS = -80.0;
  /** Stands for a level that nothing reports. */
  static NO_LEVEL_DBFS = -120.0;
  /** A peak this close to full scale counts as clipping. */
  static CLIP_PEAK_DBFS = -0.05;
}
