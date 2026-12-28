// What the add node menu lists. Nodes that cannot be added now go to the last section.
import type { NodeId } from '../types/pipeline.ts';
import { MAX_BANDS, MIN_BANDS } from './eqLimits.ts';

export interface AddNodeEntry {
  id: NodeId;
  icon: string;
  name: string;
  desc: string;
  tag?: { cls: string; text: string };
}

export interface AddNodeSection { title: string; entries: AddNodeEntry[] }

const SECTIONS: readonly AddNodeSection[] = [
  {
    title: 'Acoustic Noise Cancellation (Dual-Mic)',
    entries: [
      { id: 'anc_input', icon: '📡', name: 'ANC Mic Input', tag: { cls: 'ra-tag-anc', text: 'AUX SOURCE' }, desc: 'Secondary room mic facing away from you to capture ambient noise reference.' },
      { id: 'anc_filter', icon: '🛡️', name: 'ANC Filter', tag: { cls: 'ra-tag-two-in', text: '2-IN · 1-OUT' }, desc: 'Subtracts ambient room noise from main vocal stream using adaptive phase alignment.' },
    ],
  },
  {
    title: 'Echo & Room Cancellation (WASAPI Loopback)',
    entries: [
      { id: 'aec', icon: '🔁', name: 'Echo Cancellation', tag: { cls: 'ra-tag-two-in', text: '1-IN · 1-OUT · LOOPBACK' }, desc: 'Cancels desktop speaker feedback via Windows WASAPI loopback and optionally suppresses untreated room reverb.' },
    ],
  },
  {
    title: 'Vocal Processing Chain',
    entries: [
      { id: 'gate', icon: '⚡', name: 'Noise Gate', desc: 'Mutes low room floor and breathing between spoken phrases.' },
      { id: 'speech_gate', icon: '🗣️', name: 'Speech Gate (VAD)', desc: 'Neural voice activity detection: opens only for speech, mutes keyboard, fans and background noise. Publishes speaking on/off for push-to-talk.' },
      { id: 'denoise', icon: '🧠', name: 'AI Denoise', desc: 'AI noise removal on your processor, graphics card or NPU.' },
      { id: 'hpf', icon: '〰️', name: 'High-Pass Filter', desc: 'Removes desk bumps, AC sub-bass rumble, and mic boom.' },
      { id: 'comp', icon: '🎙️', name: 'Vocal Compressor', desc: 'Normalizes vocal volume: boosts whispers and caps screams.' },
      { id: 'eq', icon: '📊', name: 'Graphic EQ', desc: `Draw a tone curve with ${MIN_BANDS} to ${MAX_BANDS} bands, or remove a band completely.` },
      { id: 'limiter', icon: '🛡️', name: 'Peak Limiter', desc: 'Zero-overshoot brickwall ceiling to prevent clipping and screaming distortion.' },
    ],
  },
];
const UNAVAILABLE_TITLE = 'Not available';

/** The sections of the menu. blockedReason gives the text for a node that cannot be added, or null. */
export function addNodeSections(blockedReason: (id: NodeId) => string | null): AddNodeSection[] {
  const blocked: AddNodeEntry[] = [];
  const sections = SECTIONS.map(({ title, entries }) => ({
    title,
    entries: entries.filter((entry) => {
      const reason = blockedReason(entry.id);
      if (reason !== null) blocked.push({ ...entry, desc: reason });
      return reason === null;
    }),
  }));
  return [...sections, { title: UNAVAILABLE_TITLE, entries: blocked }].filter((section) => section.entries.length > 0);
}
