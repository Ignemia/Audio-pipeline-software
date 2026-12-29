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
    title: 'Noise Removal with a Second Mic',
    entries: [
      { id: 'anc_input', icon: '📡', name: 'ANC Mic Input', tag: { cls: 'ra-tag-anc', text: 'SECOND MIC' }, desc: 'A second microphone that faces away from you and picks up the noise of the room.' },
      { id: 'anc_filter', icon: '🛡️', name: 'ANC Filter', tag: { cls: 'ra-tag-two-in', text: 'NEEDS 2 INPUTS' }, desc: 'Removes from your voice the noise that the second microphone hears.' },
    ],
  },
  {
    title: 'Echo and Room Sound',
    entries: [
      { id: 'aec', icon: '🔁', name: 'Echo Cancellation', tag: { cls: 'ra-tag-two-in', text: 'LISTENS TO YOUR SPEAKERS' }, desc: 'Removes the sound of your speakers from the microphone and can reduce the echo of the room.' },
    ],
  },
  {
    title: 'Vocal Processing Chain',
    entries: [
      { id: 'gate', icon: '⚡', name: 'Noise Gate', desc: 'Mutes quiet room noise and breathing between sentences.' },
      { id: 'speech_gate', icon: '🗣️', name: 'Speech Gate (VAD)', desc: 'Opens only when you speak and mutes keyboard, fans and other noise. Also tells push-to-talk when you speak.' },
      { id: 'denoise', icon: '🧠', name: 'AI Denoise', desc: 'AI noise removal on your processor, graphics card or NPU.' },
      { id: 'hpf', icon: '〰️', name: 'High-Pass Filter', desc: 'Removes desk bumps, deep rumble and boomy bass.' },
      { id: 'comp', icon: '🎙️', name: 'Vocal Compressor', desc: 'Evens out your loudness: lifts whispers and holds back shouts.' },
      { id: 'eq', icon: '📊', name: 'Graphic EQ', desc: `Draw a tone curve with ${MIN_BANDS} to ${MAX_BANDS} bands, or remove a band completely.` },
      { id: 'limiter', icon: '🛡️', name: 'Peak Limiter', desc: 'Keeps the loudest moments from distorting.' },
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
