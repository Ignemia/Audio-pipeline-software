// The help texts of the settings of the microphone and the output.
import type { ParamClarification } from '../clarifications.ts';

export const IO_CLARIFICATIONS = {
  io_gain: {
    title: 'Microphone gain / Output Master Gain',
    desc: 'Digital volume adjustment applied at the start or end of the processing chain.',
    higher: 'Lifts a naturally quiet microphone before processing.',
    lower: 'Reduces digital level if the hardware microphone preamp is coming in too hot.',
    suggestions: 'Aim for raw microphone dialogue to sit around -18 to -12 dBFS (Default: 0.0 dB)'
  },
  io_smooth: {
    title: 'Parameter Zipper-Noise Smoothing',
    desc: 'Exponential ramp duration applied when changing gain or ceiling so live slider drags never click or pop.',
    higher: 'Ultra-smooth transitions (10–25 ms) during live automation.',
    lower: 'Instantaneous step response (0–5 ms) with minimal lag (Default: 5.0 ms).',
    suggestions: 'Real-time dialogue: 5.0 ms (Default) | Instant step tests: 0.0 ms'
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
    title: '5 Hz DC Offset Blocker',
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
    title: 'Stream Into Virtual Input',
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
