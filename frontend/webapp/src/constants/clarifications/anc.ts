// The help texts of the two noise cancelling nodes.
import type { ParamClarification } from '../clarifications.ts';

/** Stands where a tip would be, for the settings that only the planned node has. */
const PLANNED_NODE_TEXT = 'Planned node: it does not process sound yet.';

export const ANC_CLARIFICATIONS = {
  anc_input_dev: {
    title: 'ANC Reference Microphone',
    desc: 'A second microphone that hears the noise of your room, so that this noise can be taken out of your voice.',
    higherTag: 'Aim',
    higher: 'Point it away from your mouth, so your voice is not cancelled.',
    lowerTag: 'Driver',
    lower: 'Use a device with steady timing, or the two microphones drift apart.',
    suggestions: 'A microphone that points into the room: on the back of a headset, in a webcam or on the desk.'
  },
  anc_input_trim: {
    title: 'Ambient Gain Trim',
    desc: 'How loud the room microphone is. The noise should be as loud on it as on your main microphone.',
    higher: 'For a room microphone that is too quiet.',
    lower: 'For one that is so loud that it distorts.',
    suggestions: 'Set it so that the room sounds equally loud on both microphones.'
  },
  anc_input_delay: {
    title: 'Physical Distance Delay Compensation',
    desc: 'Makes up for the distance between your two microphones: the noise reaches one of them a little later.',
    higher: 'For microphones further apart: about 1 ms for every 34 cm.',
    lower: 'For microphones close together. With a wrong time the noise is not cancelled.',
    suggestions: 'Back of a headset: 0.5–1.0 ms | From desk to room: 2.0–5.0 ms'
  },
  anc_filter_strength: {
    title: 'ANC Cancellation Depth',
    desc: 'How much of the room noise is taken out of your voice.',
    higher: 'Removes louder hum, but your voice may sound hollow when the two microphones do not line up.',
    lower: 'Keeps your voice fully natural and only softens steady noise.',
    suggestions: 'Streaming: 75–85% (-16 to -20 dB) | Loud fans: 90–95%'
  },
  anc_filter_phase: {
    title: 'Fine Phase Alignment',
    desc: 'Finds the point where the room noise is quietest.',
    higher: 'Move it slowly until the noise is as quiet as it gets.',
    lower: 'At a wrong place noise is left over, or your voice sounds thin.',
    suggestions: 'Listen on the monitor while you move it.'
  },
  anc_filter_leak: {
    title: 'Voice Bleed Protection',
    desc: 'Keeps your own voice from being taken out when the room microphone hears it too.',
    higher: 'Your voice stays full: less is removed while you speak.',
    lower: 'Removes the most noise, but your voice may sound thin when the room microphone is near your mouth.',
    suggestions: 'Desk microphone: 45–60% | Back of a headset: 35–45%'
  },
  anc_polarity: {
    title: 'Polarity Inversion',
    desc: 'Turns the signal of the room microphone upside down before it is subtracted.',
    higherTag: 'Inverted',
    higher: 'For hardware that already delivers the signal reversed.',
    lowerTag: 'Normal',
    lower: 'The usual choice.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_device: {
    title: 'Hardware Sensor Device',
    desc: 'The microphone that listens to the room, not to you.',
    higherTag: 'Good',
    higher: 'A microphone of its own, far from your mouth.',
    lowerTag: 'Avoid',
    lower: 'A capsule close to your mouth would take your voice away too.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_buffer: {
    title: 'Ring Buffer Length',
    desc: 'How much sound of the room microphone is held so that both microphones stay in step.',
    higher: 'Safer against dropouts, with more delay.',
    lower: 'Less delay, but dropouts are more likely.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_prefilter: {
    title: 'Ambient Rumble Cut',
    desc: 'Removes deep rumble from the room microphone before it is used.',
    higher: '80 Hz also takes away handling thumps.',
    lower: '40 Hz or no cut keeps more of the low noise to subtract.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_fine_delay: {
    title: 'Exact Fine Delay',
    desc: 'The distance delay between the two microphones, counted in single samples.',
    higher: 'For a room microphone further from the noise path.',
    lower: 'For two microphones close together.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_band: {
    title: 'Cancellation Frequency Range',
    desc: 'The part of the sound the room noise is removed from.',
    higherTag: 'Wide',
    higher: 'Full band treats everything.',
    lowerTag: 'Narrow',
    lower: 'A narrower band aims at one noise: fans (low) or keyboard clicks (high).',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_algorithm: {
    title: 'Adaptive Algorithm',
    desc: 'The method that learns how the noise reaches your microphone.',
    higherTag: 'Faster learning',
    higher: 'APF and RLS learn faster and need more computing power.',
    lowerTag: 'Lighter',
    lower: 'NLMS is simple and light.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_order: {
    title: 'Filter Length',
    desc: 'How much of the path of the noise the filter can remember.',
    higher: 'Longer handles rooms with more echo, with more work.',
    lower: 'Shorter is lighter and reacts faster.',
    suggestions: PLANNED_NODE_TEXT
  },
  anc_step: {
    title: 'Learning Step Size',
    desc: 'How quickly the filter follows changing noise.',
    higher: 'Follows changes faster, but can become restless.',
    lower: 'Steadier, but slow to adapt.',
    suggestions: PLANNED_NODE_TEXT
  }
} satisfies Record<string, ParamClarification>;
