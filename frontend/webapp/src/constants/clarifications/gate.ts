// The help texts of the settings of the noise gate.
import type { ParamClarification } from '../clarifications.ts';
import { GateUiConstants } from '../gateUiConstants.ts';

export const GATE_CLARIFICATIONS = {
  gate_room: {
    title: 'Measure Room Noise',
    desc: `Listens to your room for ${GateUiConstants.CALIBRATION_SEC} seconds and sets the thresholds just above its noise.`,
    higherTag: 'While it runs',
    higher: 'Do not speak or type. Sound louder than your room would raise the threshold, and the gate would cut off your voice.',
    lowerTag: 'To undo it',
    lower: 'Move the threshold back to the number the message shows, or choose a preset.',
    suggestions: 'Measure again when a fan or the heating starts, or after you moved the microphone.'
  },
  gate_thresh: {
    title: 'Open Threshold',
    desc: 'The volume level required to open the gate and let your voice through.',
    higher: 'Gate stays closed more aggressively; only loud speech opens it. May cut off quiet words.',
    lower: 'Gate opens easily for quiet whispers, but may leak background keyboard clicks or fan hum.',
    suggestions: 'Default: -48 dB | Quiet room: -54 dB | Loud keyboard: -36 dB'
  },
  gate_close_thresh: {
    title: 'Close Threshold',
    desc: 'The level below which the gate closes. Setting this lower than the Open Threshold prevents rapid stuttering on trailing words.',
    higher: 'Closes earlier, closer to opening level. Can cause chatter or fluttering on trailing syllables.',
    lower: 'Allows natural speech decay before shutting, ensuring smooth sentences.',
    suggestions: 'Keep 4 to 8 dB below Open Threshold (Default: -54 dB)'
  },
  gate_attack: {
    title: 'Attack Time',
    desc: 'How quickly the gate transitions from muted to fully open once voice is detected.',
    higher: 'Gate opens slowly; initial consonants like "P", "T", or "K" may sound clipped or muffled.',
    lower: 'Instantaneous opening. Voice starts cleanly without swallowing your first syllable.',
    suggestions: 'Standard vocal: 1.0 – 2.5 ms (Default: 2.0 ms)'
  },
  gate_hold: {
    title: 'Hold Time',
    desc: 'How long the gate waits before beginning to close after speech drops below the threshold.',
    higher: 'Keeps gate open during brief natural pauses between words, eliminating choppy speech.',
    lower: 'Gate begins closing immediately when you pause, risking premature sentence cutoffs.',
    suggestions: 'Conversational speech: 100 – 200 ms (Default: 150 ms)'
  },
  gate_lookahead: {
    title: 'Look-ahead',
    desc: 'Delays the audio by this much so the gate is already open when your voice crosses the threshold. Keeps the quiet build-up of the first syllable instead of jumping straight to full loudness. The gate also stays open this much longer at the end of a word.',
    higher: 'Longer soft word starts survive, at the cost of that much extra delay.',
    lower: 'Less delay; quiet starts of words below the threshold are muted. Off = no delay.',
    suggestions: '20 ms (Default) | 40 ms with a high threshold or slow word starts | Off when every millisecond counts'
  },
  gate_release: {
    title: 'Release Time',
    desc: 'How long the gate takes to smoothly fade to silence after the hold period expires.',
    higher: 'Smooth, natural decay. Prevents abrupt sentence cutoffs.',
    lower: 'Snaps shut quickly. Eliminates background room noise, but can sound unnatural.',
    suggestions: 'Conversational speech: 150 – 250 ms (Default: 200 ms)'
  },
  gate_auto_floor: {
    title: 'Auto Floor Guard (Anti-Latch)',
    desc: 'Keeps room noise from holding the gate open: it opens at least 6.5 dB above the measured noise of the room and closes at least 2.5 dB above it, even if your thresholds are lower.',
    higher: 'The thresholds rise when the room gets louder. Recommended with open speakers or a noisy room.',
    lower: 'Only your own thresholds count. A threshold below the room noise leaves the gate open.',
    suggestions: 'On (Default)',
    higherTag: 'On',
    lowerTag: 'Off'
  },
  gate_floor: {
    title: 'Level when closed',
    desc: 'How much the audio is muted when the gate is closed.',
    higher: 'Leaves subtle natural room tone (e.g. -40 dB) instead of total dead air.',
    lower: 'Total silence (-80 dB to -96 dB); completely silences room hum between words.',
    suggestions: 'Full silence: -80 dB | Clean room: -40 dB (Default) | Natural room presence: -18 dB'
  },
  gate_detect_mode: {
    title: 'Level Detector Mode',
    desc: 'Decides whether a short click can open the gate or only a sound that lasts, like a syllable.',
    higherTag: 'Peak',
    higher: 'Opens at the first loud instant and stays open more easily. Quiet word starts are kept, but key clicks get through too.',
    lowerTag: 'RMS',
    lower: 'Goes by the average loudness of a short moment. Single clicks open the gate less often.',
    suggestions: 'RMS (Default) | Peak when quiet word starts are cut off'
  },
  gate_rms_window: {
    title: 'RMS Integration Window',
    desc: 'How long a sound must last to open the gate: the loudness is averaged over this time. It counts with the RMS detector.',
    higher: 'Short clicks open the gate less often, but it reacts a little later to your voice.',
    lower: 'The gate follows the start of a word more closely, but also short clicks.',
    suggestions: '15 ms (Default)'
  },
  gate_sidechain: {
    title: 'Sidechain Voice Bandpass',
    desc: 'The gate judges loudness on the voice range only. Your sound itself is not filtered.',
    higherTag: 'On',
    higher: 'On: rumble and hiss do not open the gate.',
    lowerTag: 'Off',
    lower: 'Off: every sound counts, at any pitch.',
    suggestions: 'On (Default)'
  },
  gate_sc_hpf: {
    title: 'Sidechain High-Pass',
    desc: 'Sounds below this pitch are not counted when the gate measures loudness.',
    higher: 'Ignores more rumble and desk thumps.',
    lower: 'Counts deep voices fully.',
    suggestions: '250 Hz (Default)'
  },
  gate_sc_lpf: {
    title: 'Sidechain Low-Pass',
    desc: 'Sounds above this pitch are not counted when the gate measures loudness.',
    higher: 'Counts sharp consonants fully.',
    lower: 'Ignores more hiss and key clicks.',
    suggestions: '4500 Hz (Default)'
  }
} satisfies Record<string, ParamClarification>;
