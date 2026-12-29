// The help texts of the Speech Gate.
import type { ParamClarification } from '../clarifications.ts';
import { MUTE_LABEL, PASS_THROUGH_LABEL, SPEECH_GATE_FAIL_LABEL } from '../settingLabels.ts';

export const SPEECH_GATE_CLARIFICATIONS = {
  sgate_sensitivity: {
    title: 'Speech Sensitivity',
    desc: 'How easily the gate opens for your voice.',
    higher: 'Opens for softer or more distant speech and whispers, but may let some loud non-speech sounds through.',
    lower: 'Only clear, confident speech opens the gate; very quiet words may be missed.',
    suggestions: 'Normal speaking: 50 (Default) | Whispering / far mic: 65 – 80 | Very noisy room: 30 – 40'
  },
  sgate_lookahead: {
    title: 'Look-ahead',
    desc: 'How far the audio is delayed so the detector can decide before the first syllable reaches the output. Prevents clipped word onsets.',
    higher: 'Safer onsets (no clipped first consonant) at the cost of more latency.',
    lower: 'Less latency, but the first few milliseconds of a word may be faded in.',
    suggestions: '120 ms (Default, keeps soft word starts) | 60 ms for fast push-to-talk | Range 20 ms – 4 s: every extra ms is extra delay'
  },
  sgate_min_level: {
    title: 'Minimum Voice Level',
    desc: 'Your voice must be at least this loud before others hear it; watch the level bar in this window. Rejects quiet voices from another room, a call on speakers or a TV, even though they are real speech. Once open, the gate tolerates dips 6 dB below this level.',
    higher: 'Only close, loud speech opens the gate; soft talkers or low mic gain may be cut.',
    lower: 'Quieter and more distant speech opens the gate too. -80 turns the level check off.',
    suggestions: 'Set it a few dB below your own speaking level on that bar | Default: -50 dBFS'
  },
  sgate_min_speech: {
    title: 'Minimum Speech Time',
    desc: 'Speech must be detected continuously for at least this long before the gate opens. Finger snaps, key clicks and door knocks are shorter than a syllable, so they are ignored even when they are loud.',
    higher: 'Ignores longer noises too, but the gate opens later: anything above the Look-ahead cuts the start of your first word.',
    lower: 'Opens almost instantly on the first syllable, but short loud clicks can slip through.',
    suggestions: '40 – 80 ms against clicks and typing (Default 40 ms) | Keep it below the Look-ahead to avoid clipped word starts'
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
    desc: 'How sure the detector must be that you speak before others hear you, and how unsure before the sound is muted again. 0 is surely no speech, 1 is surely speech. Close always stays at least 0.05 below open, so the sound does not flutter.',
    higher: 'Fewer noises get through, but soft words can be missed.',
    lower: 'Soft words get through, but so do more noises.',
    suggestions: 'Open 0.50 / Close 0.35 (Default)'
  },
  sgate_fail_policy: {
    title: SPEECH_GATE_FAIL_LABEL,
    desc: 'What the gate does while the detector is warming up, missing its model, stalled or faulted.',
    higherTag: PASS_THROUGH_LABEL,
    higher: 'Your voice always passes (the gate acts as if off) — safest for calls.',
    lowerTag: MUTE_LABEL,
    lower: 'Audio stays muted until the detector works — safest for privacy.',
    suggestions: `${PASS_THROUGH_LABEL} (Default)`
  },
  sgate_backend: {
    title: 'Detector Backend',
    desc: 'Decides how well the gate tells your voice from noise. Without the downloaded Silero model, the built-in Heuristic does the work.',
    higherTag: 'Silero',
    higher: 'Tells speech from noise far better. It is a neural network and needs its model downloaded once.',
    lowerTag: 'Heuristic',
    lower: 'Always works without a download, but key clicks and humming can open the gate.',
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
    desc: 'Keeps the sound from flickering on and off when the detector is unsure for a moment.',
    higher: 'Calmer on noise, but the gate reacts later to your voice.',
    lower: 'Reacts at once, but the sound may flicker.',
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
    title: 'Level when closed',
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
