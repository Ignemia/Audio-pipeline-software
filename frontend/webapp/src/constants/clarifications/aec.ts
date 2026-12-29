// The help texts of the settings of the echo canceller.
import type { ParamClarification } from '../clarifications.ts';

export const AEC_CLARIFICATIONS = {
  aec_loop: {
    title: 'Cancel Speakers Feedback Loop',
    desc: 'Listens to what your speakers play and takes it out of your microphone, so others do not hear it a second time.',
    higherTag: 'On',
    higher: 'The sound of your speakers is removed from your microphone.',
    lowerTag: 'Off',
    lower: 'Nothing is removed (fine with closed headphones; Room Dereverb still works).',
    suggestions: 'Enable whenever using desk speakers, soundbars, or open-back headphones.'
  },
  aec_ref_device: {
    title: 'Speaker Loopback Reference Endpoint',
    desc: 'Which speakers the canceller listens to: the ones you hear sound from.',
    higherTag: 'A chosen speaker',
    higher: 'Pick the speaker you really use when you have several.',
    lowerTag: 'Default',
    lower: 'Follows the default playback speakers of Windows.',
    suggestions: 'Recommended: Windows Default Playback Speakers (Auto)'
  },
  aec_strength: {
    title: 'AEC Cancellation Strength',
    desc: 'How hard the sound of your speakers is removed from your microphone.',
    higher: 'Removes the most (80–100%), but your own voice may be cut a little more.',
    lower: 'Gentler (30–60%): your voice stays fuller while the speakers play.',
    suggestions: 'Desk speakers: 75% (Default) | Loud far speakers: 85–95%'
  },
  aec_dereverb: {
    title: 'Room Echo / Dereverb',
    desc: 'Turns down the room echo (“boxy hall sound”) that hard walls add to your voice.',
    higher: 'Stronger dereverb (55–80%) makes untreated rooms sound closer and drier.',
    lower: 'Subtle (25–45%) reduces hollow tails without thinning vocal warmth.',
    suggestions: 'Untreated room / distant mic: On at 45–65%'
  },
  aec_tail: {
    title: 'Adaptive Filter Tail Length',
    desc: 'Duration of acoustic impulse response memory modeled by the partitioned FFT adaptive filter.',
    higher: '200–256 ms handles large, reverberant rooms where speaker reflections bounce multiple times.',
    lower: '64–128 ms uses less CPU and converges faster in dry desk setups.',
    suggestions: 'Near-field desk monitors: 128 ms | Large reverberant room: 200 ms'
  },
  aec_delay: {
    title: 'Bulk Acoustic & USB Buffering Delay',
    desc: 'Aligns Windows loopback audio against mic arrival timing before the adaptive filter.',
    higherTag: 'Manual',
    higher: 'You set a delay you measured yourself.',
    lowerTag: 'Auto',
    lower: 'The delay from your speakers to your microphone is found and followed for you (0–250 ms).',
    suggestions: 'Recommended: Auto (GCC-PHAT)'
  },
  aec_step: {
    title: 'PBFDAF Adaptation Step Size',
    desc: 'Controls how quickly the partitioned frequency-domain NLMS weights adapt to speaker movement or room changes.',
    higher: '0.46–0.52 adapts fastest after moving your mic or chair, slightly noisier steady state. Above 0.52 nothing changes.',
    lower: '0.12–0.45 gives deep steady-state cancellation and strong robustness to vocal bursts. Below 0.12 nothing changes.',
    suggestions: 'Balanced: 0.45 (Default)'
  },
  aec_dtd: {
    title: 'Double-Talk Detector Sensitivity',
    desc: 'Detects when you speak at the same time your speakers play. While you do, the leftover-echo cut and the howl guard hold back so your own voice is not taken away.',
    higher: 'More eager voice protection (0.70–0.85) — more leftover echo may come through while you speak.',
    lower: 'Balanced (0.45–0.55) allows rapid echo convergence while protecting vocal timbre.',
    suggestions: 'Default: 0.55'
  },
  aec_res: {
    title: 'Residual Echo Suppression Depth',
    desc: 'Post-filter spectral suppression applied to leftover non-linear speaker harmonics after PBFDAF subtraction.',
    higher: '24–36 dB crushes faint speaker bleed.',
    lower: '12–18 dB keeps speech transparent when speakers and voice overlap.',
    suggestions: 'Balanced: 18 dB (Default)'
  },
  aec_floor: {
    title: 'Spectral Post-Filter Gain Floor',
    desc: 'Minimum linear attenuation cap applied in the spectral post-filter so background tone never chops to harsh digital zeros.',
    higher: '-12 to -18 dBFS leaves soft natural room ambience.',
    lower: '-30 to -45 dBFS produces near-silent speaker muting between phrases.',
    suggestions: 'Default: -24 dBFS'
  },
  aec_rt60: {
    title: 'Estimated Room RT60 Decay',
    desc: 'Target room reverberation decay constant used by the exponential spectral decay estimator.',
    higher: '700–1200 ms models concrete, glass, or tiled halls with long echoes.',
    lower: '200–450 ms fits carpeted bedrooms or desk nooks.',
    suggestions: 'Typical untreated bedroom/office: 450 ms (Default)'
  },
  aec_early: {
    title: 'Early Reflections Protection Boundary',
    desc: 'Time offset dividing beneficial early chest reflections from smeared late room reverb tails.',
    higher: '45–60 ms preserves natural room warmth longer before suppressing late decay.',
    lower: '20–32 ms starts dereverb earlier for a very dry studio close-mic tone.',
    suggestions: 'Default: 32 ms'
  },
  aec_guard: {
    title: 'Divergence Guard',
    desc: 'Watches the echo canceller and resets it when its estimate of the echo goes wrong.',
    higherTag: 'On',
    higher: 'On: a wrong estimate is dropped at once, so echo removal does not add noise.',
    lowerTag: 'Off',
    lower: 'Off: it is left to recover on its own.',
    suggestions: 'On (Default)'
  }
} satisfies Record<string, ParamClarification>;
