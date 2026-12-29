// The help texts of the settings of the equalizer.
import type { ParamClarification } from '../clarifications.ts';
import { EQ_MAX_DB } from '../eqLimits.ts';

export const EQ_CLARIFICATIONS = {
  eq_faders: {
    title: 'Graphic EQ Bands',
    desc: 'Changes the tone of your voice band by band. In the plot, the thick blue line is the curve you set, the thin green line is what you really get, and red shading marks what is removed.',
    higher: 'Boost (+dB); adds energy at that frequency (e.g. +3 dB at 4 kHz adds crisp vocal presence).',
    lower: `Cut (-dB); attenuates boxiness (e.g. -2 dB at 250–500 Hz cleans up muddy room reflections). At -${EQ_MAX_DB} dB the band is removed: HP (first band) also removes everything below it, LP (last band) everything above it, CUT only the band itself.`,
    suggestions: 'Rule of thumb: Cut narrow boxy mud first, boost broad presence gently (+1 to +3 dB).'
  }
} satisfies Record<string, ParamClarification>;
