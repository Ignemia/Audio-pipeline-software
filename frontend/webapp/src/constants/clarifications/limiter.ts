// The help texts of the settings of the peak limiter.
import type { ParamClarification } from '../clarifications.ts';

export const LIMITER_CLARIFICATIONS = {
  lim_ceiling: {
    title: 'Highest Volume (Ceiling)',
    desc: 'The loudest level the limiter lets through. Anything louder, such as a scream, is held there.',
    higher: '0.0 dBFS is the loudest, but Discord and other programs may distort it.',
    lower: '-1.0 dBFS leaves some room, so that a scream or a loud laugh does not distort later.',
    suggestions: 'Calls and streams: -0.5 dBFS to -1.0 dBFS'
  },
  lim_release: {
    title: 'Limiter Release Time',
    desc: 'How quickly the volume comes back after a very loud sound.',
    higher: 'A gentle return; long yells sound cleaner.',
    lower: 'Normal speech is back soon after a clap or a bump.',
    suggestions: 'Speech: 35 – 75 ms (Default: 35 ms)'
  },
  lim_reaction: {
    title: 'How Fast the Volume Comes Back',
    desc: 'How quickly your normal volume is back after a scream.',
    higherTag: 'Smooth',
    higher: 'It comes back gently (75 ms), without sudden jumps in volume.',
    lowerTag: 'Fast',
    lower: 'It is back almost at once (35 ms); good for games with many short shouts.',
    suggestions: 'Games / screams: Fast | Podcast / talking: Smooth'
  },
  lim_lookahead: {
    title: 'Look-ahead',
    desc: 'Delays the sound a little, so that a sudden loud sound is turned down in time.',
    higher: 'Sudden sounds come out cleaner, but everything is heard 2–3 ms later.',
    lower: 'The least delay (0.5 ms), but a very sudden sound may still reach the ceiling.',
    suggestions: 'Balanced: 1.5 ms (Default)'
  },
  lim_hold: {
    title: 'Peak Hold Time',
    desc: 'How long the volume stays down after a loud sound before it starts to come back.',
    higher: '1.0 ms keeps a long scream evenly held down.',
    lower: '0.5 ms lets quiet words after a scream be heard sooner.',
    suggestions: 'Games / screams: 0.5 ms | Discord: 0.75 ms | Broadcast: 1.0 ms'
  },
  lim_true_peak: {
    title: 'True-Peak (4× Inter-Sample) Guard',
    desc: 'Prevents distortion that would only be heard later, in Discord or on the speakers of others.',
    higherTag: 'On',
    higher: 'Short peaks between the measured points are caught as well.',
    lowerTag: 'Off',
    lower: 'Only the measured points are checked: a little less is turned down, but loud sounds may distort later.',
    suggestions: 'Leave On for Discord and streams (Default: True-Peak On)'
  },
  lim_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Brings the volume back quickly after a short loud sound, and slowly after long loud speech.',
    higherTag: 'On',
    higher: 'Long yells sound cleaner, and the volume is back soon after a single clap.',
    lowerTag: 'Off',
    lower: 'The release slider is used as it is, so the return always takes the same time.',
    suggestions: 'Leave On for speech (Default)'
  }
} satisfies Record<string, ParamClarification>;
