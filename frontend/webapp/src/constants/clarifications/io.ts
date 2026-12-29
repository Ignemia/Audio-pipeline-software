// The help texts of the settings of the microphone and the output.
import type { ParamClarification } from '../clarifications.ts';
import { STREAM_TARGET_LABEL } from '../settingLabels.ts';
import { IoUiConstants } from '../ioUiConstants.ts';

export const IO_CLARIFICATIONS = {
  io_gain: {
    title: 'Microphone gain',
    desc: 'Makes your microphone louder or quieter before the filters work on it.',
    higher: 'For a quiet microphone. The noise of your room gets louder with your voice.',
    lower: 'For a microphone that is too loud. A voice that already arrives distorted stays distorted.',
    suggestions: 'Normal speech should sit around -18 to -12 dBFS (Default: 0.0 dB)'
  },
  io_out_gain: {
    title: 'Output Master Gain',
    desc: 'How loud the others hear you: it turns the finished sound up or down.',
    higher: 'You are louder for the others. The Output Volume Cap holds back what gets too loud, and much of that sounds distorted.',
    lower: 'You are quieter for the others.',
    suggestions: 'Raise it when others say you are too quiet (Default: 0.0 dB)'
  },
  io_smooth: {
    title: 'Gain Smoothing Time',
    desc: 'Keeps the sound free of clicks while you move a volume slider: the volume glides to its new value in this time.',
    higher: '10–25 ms gives the softest change.',
    lower: '0–5 ms: the change is heard almost at once (Default: 5.0 ms).',
    suggestions: 'Speech: 5.0 ms (Default) | No gliding: 0.0 ms'
  },
  io_mic: {
    title: 'Recording Input Microphone',
    desc: 'The microphone your voice is taken from.',
    higherTag: 'Better',
    higher: 'A headset or a USB microphone near your mouth gives the cleanest voice.',
    lowerTag: 'Weaker',
    lower: 'A webcam or laptop microphone picks up much more room.',
    suggestions: 'The microphone closest to your mouth'
  },
  io_dc_block: {
    title: `${IoUiConstants.DC_CUTOFF_HZ} Hz DC Offset Blocker`,
    desc: 'Removes a constant offset that some microphones add to the signal.',
    higherTag: 'On',
    higher: 'On: the signal stays centred, which leaves the full level range free.',
    lowerTag: 'Off',
    lower: 'Off: the signal passes as the microphone delivers it.',
    suggestions: 'On (Default)'
  },
  io_polarity: {
    title: 'Polarity',
    desc: 'Turns the signal upside down. You cannot hear it on one microphone alone.',
    higherTag: 'Inverted',
    higher: 'Inverted: for a cable or device that delivers the signal reversed, or when two mixed microphones sound thin.',
    lowerTag: 'Normal',
    lower: 'Normal: the usual choice.',
    suggestions: 'Normal (Default)'
  },
  io_stream: {
    title: STREAM_TARGET_LABEL,
    desc: 'Sends your finished sound to a virtual cable, so that Discord, OBS or Zoom can use it as a microphone.',
    higherTag: 'Set',
    higher: 'Pick the playback side of the cable here, then pick the matching microphone in the other program.',
    lowerTag: 'None',
    lower: 'None: only this app hears the result.',
    suggestions: 'A virtual cable such as CABLE Input'
  },
  io_cap: {
    title: 'Output Volume Cap (Ceiling)',
    desc: 'The loudest level the output sends on. Anything louder is held there.',
    higher: '0 dBFS uses the whole range.',
    lower: 'A lower cap leaves room, but holds loud moments back sooner.',
    suggestions: '0 dBFS (Default)'
  }
} satisfies Record<string, ParamClarification>;
