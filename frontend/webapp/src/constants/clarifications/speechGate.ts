// The help texts of the Speech Gate.
import type { ParamClarification } from '../clarifications.ts';

export const SPEECH_GATE_CLARIFICATIONS = {
  sgate_sensitivity: {
    title: 'Speech Sensitivity',
    desc: 'How readily the neural detector decides you are speaking. Sets the open threshold (0.80 → 0.20 speech probability) and the close threshold 0.15 below it.',
    higher: 'Opens for softer or more distant speech and whispers, but may let some loud non-speech sounds through.',
    lower: 'Only clear, confident speech opens the gate; very quiet words may be missed.',
    suggestions: 'Normal speaking: 50 (Default) | Whispering / far mic: 65 – 80 | Very noisy room: 30 – 40'
  },
  sgate_singing: {
    title: 'Singing Opens Gate',
    desc: 'Whether singing counts as speaking. Off by default: only speech opens the gate.',
    higherTag: 'Speech + Singing',
    higher: 'Humming and singing also open the gate (needs a detector with a singing head; Silero tends to treat singing as speech anyway).',
    lowerTag: 'Speech Only',
    lower: 'The gate is tuned for spoken words only.',
    suggestions: 'Speech Only for gaming / calls (Default) | Speech + Singing for karaoke or music streams'
  },
  sgate_lookahead: {
    title: 'Lookahead (Pre-Roll)',
    desc: 'How far the audio is delayed so the detector can decide before the first syllable reaches the output. Prevents clipped word onsets.',
    higher: 'Safer onsets (no clipped first consonant) at the cost of more latency.',
    lower: 'Less latency, but the first few milliseconds of a word may be faded in.',
    suggestions: '120 ms (Default, keeps soft word starts) | 60 ms for fast push-to-talk | Range 20 ms – 4 s: every extra ms is extra delay'
  },
  sgate_min_level: {
    title: 'Minimum Voice Level',
    desc: 'The input must be at least this loud (dBFS, watch the Live Input Level meter) before detected speech can open the gate. Rejects quiet voices from another room, a call on speakers or a TV, even though they are real speech. Once open, the gate tolerates dips 6 dB below this level.',
    higher: 'Only close, loud speech opens the gate; soft talkers or low mic gain may be cut.',
    lower: 'Quieter and more distant speech opens the gate too. -80 turns the level check off.',
    suggestions: 'Set it a few dB below your own speaking level on the meter | Default: -50 dBFS'
  },
  sgate_min_speech: {
    title: 'Minimum Speech Time',
    desc: 'Speech must be detected continuously for at least this long before the gate opens. Finger snaps, key clicks and door knocks are shorter than a syllable, so they are ignored even when they are loud.',
    higher: 'Ignores longer noises too, but the gate opens later: anything above the Lookahead (pre-roll) cuts the start of your first word.',
    lower: 'Opens almost instantly on the first syllable, but short loud clicks can slip through.',
    suggestions: '40 – 80 ms against clicks and typing (Default 40 ms) | Keep it below the Lookahead to avoid clipped word starts'
  },
  sgate_hangover: {
    title: 'Close Delay (Hangover)',
    desc: 'How long speech must be absent before the gate closes, so pauses between words do not chop the sentence.',
    higher: 'Smoother sentences with natural pauses, but more trailing room noise after you stop.',
    lower: 'Tighter muting between phrases; very short pauses may close the gate.',
    suggestions: 'Conversation: 300 ms (Default) | Fast PTT: 150 ms | Whispering: 450 ms'
  },
  sgate_thresholds: {
    title: 'Open / Close Probability',
    desc: 'Hysteresis on the smoothed speech probability: the gate opens above the open threshold and closes below the close threshold. Close is always kept at least 0.05 below open.',
    higher: 'Higher thresholds reject more non-speech but can miss soft speech.',
    lower: 'Lower thresholds catch soft speech but admit more false triggers.',
    suggestions: 'Open 0.50 / Close 0.35 (Default)'
  },
  sgate_fail_policy: {
    title: 'Fail Policy',
    desc: 'What the gate does while the detector is warming up, missing its model, stalled or faulted.',
    higherTag: 'Fail Open',
    higher: 'Your voice always passes (the gate acts as if off) — safest for calls.',
    lowerTag: 'Fail Closed',
    lower: 'Audio stays muted until the detector works — safest for privacy.',
    suggestions: 'Fail Open (Default)'
  },
  sgate_backend: {
    title: 'Detector Backend',
    desc: 'Silero VAD (ONNX neural network), ResonantVAD (needs its own model file, which does not come with the app) or the built-in spectral heuristic. When a model is not installed, ResonantVAD falls back to Silero and Silero to the heuristic.',
    higherTag: 'Silero',
    higher: 'Far better speech vs. noise separation; needs onnxruntime and the downloaded model.',
    lowerTag: 'Heuristic',
    lower: 'No dependencies, but keyboard clicks and tonal noise can trigger it.',
    suggestions: 'Silero (Default) | get its model with the “Download Silero Model” button'
  },
  sgate_output: {
    title: 'Gate Output',
    desc: 'Whether the gate changes your sound or only reports when you speak.',
    higherTag: 'Mute',
    higher: 'Mute Non-Speech: only speech is let through.',
    lowerTag: 'Detect only',
    lower: 'Detect Only: the sound passes unchanged and push-to-talk still hears when you speak.',
    suggestions: 'Mute Non-Speech (Default)'
  },
  sgate_smoothing: {
    title: 'Probability Smoothing',
    desc: 'Averages the speech probability over a short time before the gate decides.',
    higher: 'Fewer flickers on noise, but the gate reacts later.',
    lower: 'Reacts at once, but may chatter.',
    suggestions: '20 ms (Default)'
  },
  sgate_min_hold: {
    title: 'Minimum Open Hold',
    desc: 'The shortest time the gate stays open once it has opened.',
    higher: 'Short words and syllables are not chopped.',
    lower: 'Closes sooner after a short sound.',
    suggestions: '150 ms (Default)'
  },
  sgate_attack: {
    title: 'Fade In (Attack)',
    desc: 'How long the sound takes to fade in when the gate opens.',
    higher: 'Softer opening without clicks.',
    lower: 'Word starts come at full level at once.',
    suggestions: '5 ms (Default)'
  },
  sgate_release: {
    title: 'Fade Out (Release)',
    desc: 'How long the sound takes to fade out when the gate closes.',
    higher: 'Word ends die away naturally.',
    lower: 'Room noise is cut off sooner.',
    suggestions: '40 ms (Default)'
  },
  sgate_floor: {
    title: 'Closed Floor',
    desc: 'How much of the sound is left while the gate is closed.',
    higher: 'Towards 0 dB some room sound stays, so the silence sounds natural.',
    lower: 'Full Mute: nothing is heard between sentences.',
    suggestions: 'Full Mute (Default)'
  },
  sgate_ptt_align: {
    title: 'Push-to-Talk Release Alignment',
    desc: 'The gated sound is a little late. This lets the push-to-talk key wait for it.',
    higherTag: 'On',
    higher: 'On: the key stays down until your last word has gone out.',
    lowerTag: 'Off',
    lower: 'Off: the key is released as soon as you stop, which can cut the end.',
    suggestions: 'On (Default)'
  }
} satisfies Record<string, ParamClarification>;
