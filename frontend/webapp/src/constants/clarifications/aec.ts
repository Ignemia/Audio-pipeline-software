// The help texts of the settings of the echo canceller.
import type { ParamClarification } from '../clarifications.ts';

export const AEC_CLARIFICATIONS = {
  aec_loop: {
    title: 'Cancel Speakers Feedback Loop',
    desc: 'Uses Windows WASAPI speaker loopback audio as a real-time far-end reference to subtract speaker playback before it loops back through your mic.',
    higher: 'ON: Adapts a PBFDAF linear echo model + residual post-filter against the active playback speakers.',
    lower: 'OFF: Disables speaker loopback subtraction (useful if wearing closed headphones and only using Room Dereverb).',
    suggestions: 'Enable whenever using desk speakers, soundbars, or open-back headphones.'
  },
  aec_ref_device: {
    title: 'Speaker Loopback Reference Endpoint',
    desc: 'Selects which Windows audio playback endpoint feeds the AEC reference path (zero-latency WASAPI loopback).',
    higher: 'Choose your exact active speaker output if multiple audio devices exist.',
    lower: 'Default follows your current Windows Default Playback Speakers.',
    suggestions: 'Recommended: Windows Default Playback Speakers (Auto)'
  },
  aec_strength: {
    title: 'AEC Cancellation Strength',
    desc: 'Controls overall aggressiveness of both the adaptive PBFDAF filter step rate and residual spectral echo suppression.',
    higher: 'Maximum speaker suppression (80–100%), cutting stubborn room speaker tail at slightly higher residual gating risk.',
    lower: 'Gentle cancellation (30–60%) preserving full natural ambient bloom during double-talk.',
    suggestions: 'Desk speakers: 75% (Default) | Loud far speakers: 85–95%'
  },
  aec_dereverb: {
    title: 'Room Echo / Dereverb',
    desc: 'Suppresses late room reflections ("boxy hall echo") caused by hard walls in untreated rooms, sharing the 512-pt STFT pass.',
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
    higher: 'Manual Delay lets you lock a measured ms offset.',
    lower: 'Auto (GCC-PHAT) continuously locks onto speaker-to-mic propagation delay (0–250 ms).',
    suggestions: 'Recommended: Auto (GCC-PHAT)'
  },
  aec_step: {
    title: 'PBFDAF Adaptation Step Size',
    desc: 'Controls how quickly the partitioned frequency-domain NLMS weights adapt to speaker movement or room changes.',
    higher: '0.60–0.85 adapts rapidly after moving your mic or chair, slightly noisier steady state.',
    lower: '0.20–0.45 gives deep steady-state cancellation and strong robustness to vocal bursts.',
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
