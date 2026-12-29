// The help texts of the two noise cancelling nodes.
import type { ParamClarification } from '../clarifications.ts';

export const ANC_CLARIFICATIONS = {
  anc_input_dev: {
    title: 'ANC Reference Microphone',
    desc: 'Selects the auxiliary hardware microphone directed away from the speaker to sample ambient room noise.',
    higherTag: 'Aim',
    higher: 'Point it away from your mouth, so your voice is not cancelled.',
    lowerTag: 'Driver',
    lower: 'Use a device with steady timing, or the two microphones drift apart.',
    suggestions: 'Rear-facing mic capsule, webcam mic pointing into room, or desk room sensor.'
  },
  anc_input_trim: {
    title: 'Ambient Gain Trim',
    desc: 'Calibrates the input amplitude of the room noise reference to match room acoustic levels on the main mic.',
    higher: 'Amplifies weak room sensor microphones.',
    lower: 'Prevents clipping on loud background clatter.',
    suggestions: 'Calibrate so ambient noise matches main microphone room level.'
  },
  anc_input_delay: {
    title: 'Physical Distance Delay Compensation',
    desc: 'Compensates for the sound wave arrival time difference between the mouth mic and ambient noise mic.',
    higher: 'Sound travels at ~343 m/s (~1 ms per 34 cm). Match the physical distance between your two microphones.',
    lower: 'The two microphones must line up in time, or the noise is not cancelled.',
    suggestions: 'Headset rear capsule: 0.5–1.0 ms | Desk mic to room mic: 2.0–5.0 ms'
  },
  anc_filter_strength: {
    title: 'ANC Cancellation Depth',
    desc: 'Controls how aggressively the ambient microphone signal is subtracted from the primary vocal stream.',
    higher: 'Higher depths eliminate louder background hums, but require accurate phase alignment to prevent hollow acoustic artifacts.',
    lower: 'Subtle depths preserve 100% natural vocal body while gently attenuating steady room drones.',
    suggestions: 'General streaming: 75–85% (-16 to -20 dB) | Heavy AC/Fans: 90–95%'
  },
  anc_filter_phase: {
    title: 'Fine Phase Alignment',
    desc: 'Fine-tunes phase offset to achieve exact 180° inverted destructive wave cancellation at the subtraction junction.',
    higher: 'Adjust until ambient noise nulls out completely on the monitor.',
    lower: 'Misalignment causes comb filtering or incomplete cancellation.',
    suggestions: 'Listen on the monitor while adjusting to find the acoustic null point.'
  },
  anc_filter_leak: {
    title: 'Voice Bleed Protection',
    desc: 'Prevents the ANC filter from subtracting speech if your voice faintly bleeds into the ambient reference mic.',
    higher: 'Protects voice warmth and fullness; pauses subtraction when voice energy is detected in the reference.',
    lower: 'Maximum noise cancellation, but may slightly thin voice if room mic is close to mouth.',
    suggestions: 'Recommended: 45–60% for desk mics, 35–45% for rear headset capsules.'
  },
  anc_polarity: {
    title: 'Polarity Inversion',
    desc: 'Turns the signal of the room microphone upside down before it is subtracted.',
    higherTag: 'Inverted',
    higher: 'For hardware that already delivers the signal reversed.',
    lowerTag: 'Normal',
    lower: 'The usual choice.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_device: {
    title: 'Hardware Sensor Device',
    desc: 'The microphone that listens to the room, not to you.',
    higherTag: 'Good',
    higher: 'A microphone of its own, far from your mouth.',
    lowerTag: 'Avoid',
    lower: 'A capsule close to your mouth would take your voice away too.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_buffer: {
    title: 'Ring Buffer Length',
    desc: 'How much sound of the room microphone is held so that both microphones stay in step.',
    higher: 'Safer against dropouts, with more delay.',
    lower: 'Less delay, but dropouts are more likely.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_prefilter: {
    title: 'Ambient Rumble Cut',
    desc: 'Removes deep rumble from the room microphone before it is used.',
    higher: '80 Hz also takes away handling thumps.',
    lower: '40 Hz or no cut keeps more of the low noise to subtract.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_fine_delay: {
    title: 'Exact Fine Delay',
    desc: 'The distance delay between the two microphones, counted in single samples.',
    higher: 'For a room microphone further from the noise path.',
    lower: 'For two microphones close together.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_dc: {
    title: 'DC Offset Removal',
    desc: 'Removes a constant offset that some microphones add to the signal.',
    higherTag: 'Enabled',
    higher: 'The signal stays centred around silence.',
    lowerTag: 'Disabled',
    lower: 'The signal is passed as the microphone delivers it.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_band: {
    title: 'Cancellation Frequency Range',
    desc: 'The part of the sound the room noise is removed from.',
    higherTag: 'Wide',
    higher: 'Full band treats everything.',
    lowerTag: 'Narrow',
    lower: 'A narrower band aims at one noise: fans (low) or keyboard clicks (high).',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_algorithm: {
    title: 'Adaptive Algorithm',
    desc: 'The method that learns how the noise reaches your microphone.',
    higherTag: 'Faster learning',
    higher: 'APF and RLS learn faster and need more computing power.',
    lowerTag: 'Lighter',
    lower: 'NLMS is simple and light.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_order: {
    title: 'Filter Length',
    desc: 'How much of the path of the noise the filter can remember.',
    higher: 'Longer handles rooms with more echo, with more work.',
    lower: 'Shorter is lighter and reacts faster.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_step: {
    title: 'Learning Step Size',
    desc: 'How quickly the filter follows changing noise.',
    higher: 'Follows changes faster, but can become restless.',
    lower: 'Steadier, but slow to adapt.',
    suggestions: 'Planned node: it does not process sound yet.'
  },
  anc_oversubtraction: {
    title: 'Spectral Oversubtraction',
    desc: 'How much more than the measured noise is taken away.',
    higher: 'Less noise is left, but the voice can sound thin.',
    lower: 'A more natural voice with some noise left.',
    suggestions: 'Planned node: it does not process sound yet.'
  }
} satisfies Record<string, ParamClarification>;
