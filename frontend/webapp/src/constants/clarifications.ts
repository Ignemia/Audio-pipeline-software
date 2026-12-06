import type { ClarificationItem } from '@shared/types/common';

export const PARAM_CLARIFICATIONS: Record<string, ClarificationItem> = {
  aecStrength: { title: 'Echo Cancellation Strength', text: 'Overall NLMS adaptive suppression intensity against speaker bleed into your microphone.' },
  cancelSpeakerLoop: { title: 'Cancel Speaker Bleed', text: 'Subdues game/voice speaker audio picked up by the microphone before voice gating.' },
  dereverbEnabled: { title: 'Spectral Dereverb', text: 'Tames late room reflections on untreated desks and bare walls.' },
  gateThresh: { title: 'Gate Open Threshold', text: 'Signal level (dBFS) required to open the noise gate and let speech pass.' },
  gateCloseThresh: { title: 'Gate Close Threshold (Hysteresis)', text: 'Lower threshold where the gate closes again; prevents fluttering at quiet endings.' },
  gateFloor: { title: 'Attenuation Floor', text: 'Maximum attenuation applied while the gate is closed (-18 dB keeps subtle room ambiance; -80 dB hard mutes).' },
  compWhisperBoost: { title: 'Boost Whispers', text: 'Raises threshold/ratio balance and makeup gain to bring soft speech closer to speaking volume.' },
  compYellTame: { title: 'Tame Yells & Laughs', text: 'Controls upward slope / fast attack response when shouting peaks hit the compressor.' },
  limiterCeiling: { title: 'True-Peak Ceiling', text: 'Absolute maximum output peak (dBTP) guaranteed not to exceed downstream encoder headroom.' },
  hpfCutoff: { title: 'High-Pass Cutoff Frequency', text: 'Removes desk bumps, HVAC rumble, and plosive sub-bass below the vocal fundamental.' },
  denoiseLimit: { title: 'Suppression Attenuation Limit', text: 'Caps maximum AI noise reduction depth to avoid watery speech artifacts.' },
};
