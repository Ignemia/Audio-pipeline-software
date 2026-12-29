// The help texts of the settings of the echo canceller.
import type { ParamClarification } from '../clarifications.ts';

export const AEC_CLARIFICATIONS = {
  aec_loop: {
    title: 'Echo Cancelling',
    desc: 'Listens to what your speakers play and takes it out of your microphone, so others do not hear it a second time.',
    higherTag: 'On',
    higher: 'The sound of your speakers is removed from your microphone.',
    lowerTag: 'Off',
    lower: 'Nothing is removed (fine with closed headphones; Room Echo / Dereverb still works).',
    suggestions: 'Enable whenever using desk speakers, soundbars, or open-back headphones.'
  },
  aec_ref_device: {
    title: 'Speakers to listen to',
    desc: 'Which speakers the canceller listens to: the ones you hear sound from.',
    higherTag: 'A chosen speaker',
    higher: 'Pick the speaker you really use when you have several.',
    lowerTag: 'Default',
    lower: 'Follows the default playback speakers of Windows.',
    suggestions: 'Recommended: Windows Default Playback Speakers (Auto)'
  },
  aec_strength: {
    title: 'Echo Cancelling Strength',
    desc: 'How hard the sound of your speakers is removed from your microphone.',
    higher: 'Removes the most (80–100%), but your own voice may be cut a little more.',
    lower: 'Gentler (30–60%): your voice stays fuller while the speakers play.',
    suggestions: 'Desk speakers: 75% (Default) | Loud far speakers: 85–95%'
  },
  aec_dereverb: {
    title: 'Room Echo / Dereverb',
    desc: 'Turns down the room echo (“boxy hall sound”) that hard walls add to your voice.',
    higherTag: 'On',
    higher: 'Your voice sounds closer and drier. Echo Cancelling can stay off.',
    lowerTag: 'Off',
    lower: 'Your voice keeps the sound of your room.',
    suggestions: 'Untreated room / distant mic: On at 45–65%'
  },
  aec_dereverb_strength: {
    title: 'Dereverb Strength',
    desc: 'How much of the room echo is turned down while Room Echo / Dereverb is on.',
    higher: 'Stronger dereverb (55–80%) makes untreated rooms sound closer and drier.',
    lower: 'Subtle (25–45%) reduces hollow tails without thinning vocal warmth.',
    suggestions: 'Untreated room / distant mic: 45–65%'
  },
  aec_tail: {
    title: 'Adaptive Tail Length',
    desc: 'How long an echo of your speakers may last and still be taken out.',
    higher: '200–256 ms is for large rooms where the sound bounces around for longer.',
    lower: '64–128 ms needs less computing power and learns your room faster.',
    suggestions: 'Speakers on the desk: 128 ms | Large room with echo: 200 ms'
  },
  aec_delay: {
    title: 'Delay Alignment Mode',
    desc: 'Lines up the sound of your speakers with what your microphone hears. When they are apart, others still hear the echo.',
    higherTag: 'Manual',
    higher: 'You set a delay you measured yourself, with Manual Delay Offset.',
    lowerTag: 'Auto',
    lower: 'The delay from your speakers to your microphone is found and followed for you (0–250 ms).',
    suggestions: 'Recommended: Auto'
  },
  aec_manual_delay: {
    title: 'Manual Delay Offset',
    desc: 'How much later the sound of your speakers arrives in your microphone. It counts only while Delay Alignment Mode is Manual.',
    higher: 'For speakers that play late, such as Bluetooth ones.',
    lower: 'For speakers with a cable, close to your microphone.',
    suggestions: 'Start with the Auto Delay that the live view shows in Auto'
  },
  aec_step: {
    title: 'Adaptation Step Size',
    desc: 'How quickly the echo is gone again after you moved the microphone or the speakers.',
    higher: '0.76–0.85 follows a move fastest, but a little more noise may stay.',
    lower: '0.20–0.74 removes more echo while nothing moves, and loud speech disturbs it less.',
    suggestions: 'Balanced: about 0.72 (Default)'
  },
  aec_dtd: {
    title: 'Double-Talk Sensitivity',
    desc: 'Keeps your own voice whole when you speak while your speakers play. The leftover-echo cut and the howl guard then hold back.',
    higher: '0.70–0.85 protects your voice more, but more leftover echo may come through while you speak.',
    lower: '0.45–0.55 removes the echo sooner and still protects your voice.',
    suggestions: 'Default: 0.675'
  },
  aec_res: {
    title: 'Residual Echo Suppression',
    desc: 'How much the faint echo that is still left is turned down.',
    higher: '24–36 dB: hardly any echo is left, but your voice may be cut more.',
    lower: '12–18 dB keeps your voice clear when you and the speakers are heard together.',
    suggestions: 'Balanced: 16.5 dB (Default)'
  },
  aec_floor: {
    title: 'Spectral Gain Floor',
    desc: 'How quiet the sound may get while leftover echo is turned down. A little room sound stays, so that it does not cut in and out harshly.',
    higher: '-12 to -18 dBFS leaves soft, natural room sound.',
    lower: '-30 to -45 dBFS is almost silent between sentences.',
    suggestions: 'Default: -24 dBFS'
  },
  aec_rt60: {
    title: 'Room RT60 Decay',
    desc: 'How long a sound, such as a hand clap, rings on in your room. The room echo is turned down to match.',
    higher: '700–1200 ms is for halls with concrete, glass or tiles.',
    lower: '200–450 ms is for rooms with carpet and soft furniture.',
    suggestions: 'Ordinary bedroom or office: 450 ms (Default)'
  },
  aec_early: {
    title: 'Early Reflection Protection',
    desc: 'How much of the first room sound after each word stays. It makes a voice sound full; what comes later is turned down as room echo.',
    higher: '45–60 ms keeps your voice warmer, with a little more room in it.',
    lower: '20–32 ms sounds very dry and close.',
    suggestions: 'Default: 32 ms'
  },
  aec_guard: {
    title: 'Divergence Guard',
    desc: 'Watches the echo canceller and resets it when its estimate of the echo goes wrong.',
    higherTag: 'On',
    higher: 'On: a wrong estimate is dropped at once, so echo cancelling does not add noise.',
    lowerTag: 'Off',
    lower: 'Off: it is left to recover on its own.',
    suggestions: 'On (Default)'
  }
} satisfies Record<string, ParamClarification>;
