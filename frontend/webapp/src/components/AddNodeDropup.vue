<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { MAX_BANDS, MIN_BANDS } from '../constants/eqLimits';
import type { NodeId } from '../types/pipeline';
import { autoArrangeNodes, resetDefaultWiring, toggleNode } from '../workstation/wsGraph';
import { isNodeActive, isNodeLocked, ui } from '../workstation/wsState';

interface DropupEntry {
  id: NodeId;
  icon: string;
  color: string;
  name: string;
  tag?: { cls: string; text: string };
  desc: string;
}

const ANC_INPUT: DropupEntry = {
  id: 'anc_input', icon: '📡', color: '#f59e0b', name: 'ANC Mic Input',
  tag: { cls: 'ra-tag-anc', text: 'AUX SOURCE' },
  desc: 'Secondary room mic facing away from you to capture ambient noise reference.',
};
const AEC: DropupEntry = {
  id: 'aec', icon: '🔁', color: '#14b8a6', name: 'Echo Cancellation',
  tag: { cls: 'ra-tag-two-in', text: '1-IN · 1-OUT · LOOPBACK' },
  desc: 'Cancels desktop speaker feedback via Windows WASAPI loopback and optionally suppresses untreated room reverb.',
};
const CHAIN: DropupEntry[] = [
  { id: 'gate', icon: '⚡', color: '#a78bfa', name: 'Noise Gate', desc: 'Mutes low room floor and breathing between spoken phrases.' },
  { id: 'speech_gate', icon: '🗣️', color: '#4ade80', name: 'Speech Gate (VAD)', desc: 'Neural voice activity detection: opens only for speech, mutes keyboard, fans and background noise. Publishes speaking on/off for push-to-talk.' },
  { id: 'denoise', icon: '🧠', color: '#4ade80', name: 'AI Denoise', desc: 'AI noise removal on your processor, graphics card or NPU.' },
  { id: 'hpf', icon: '〰️', color: '#38bdf8', name: 'High-Pass Filter', desc: 'Removes desk bumps, AC sub-bass rumble, and mic boom.' },
  { id: 'comp', icon: '🎙️', color: '#fb923c', name: 'Vocal Compressor', desc: 'Normalizes vocal volume: boosts whispers and caps screams.' },
  { id: 'eq', icon: '📊', color: '#818cf8', name: 'Graphic EQ', desc: `Draw a tone curve with ${MIN_BANDS} to ${MAX_BANDS} bands, or remove a band completely.` },
  { id: 'limiter', icon: '🛡️', color: '#f87171', name: 'Peak Limiter', desc: 'Zero-overshoot brickwall ceiling to prevent clipping and screaming distortion.' },
];

const wrapperRef = ref<HTMLElement | null>(null);

const hasAncIn = (): boolean => isNodeActive('anc_input') && !isNodeLocked('anc_input');
const hasAncFilter = (): boolean => isNodeActive('anc_filter') && !isNodeLocked('anc_filter');
const ancFilterDisabled = (): boolean => isNodeLocked('anc_filter') || !hasAncIn();

function inCanvas(id: NodeId): boolean {
  if (id === 'anc_input') return hasAncIn();
  if (id === 'aec') return isNodeActive('aec') && !isNodeLocked('aec');
  return isNodeActive(id);
}

function badge(id: NodeId, extraDisabled = false): { cls: string; text: string; disabled: boolean } {
  if (isNodeLocked(id) || extraDisabled) return { cls: 'ra-btn-locked', text: '🔒 Locked', disabled: true };
  return isNodeActive(id)
    ? { cls: 'ra-btn-remove', text: '✓ Active', disabled: false }
    : { cls: 'ra-btn-add', text: '+ Add', disabled: false };
}

function toggleDropup(ev: MouseEvent): void {
  ev.stopPropagation();
  ui.dropupOpen = !ui.dropupOpen;
}

function onDocPointerDown(ev: PointerEvent): void {
  if (wrapperRef.value && !wrapperRef.value.contains(ev.target as Node)) ui.dropupOpen = false;
}

function onKey(ev: KeyboardEvent): void {
  if (ev.key === 'Escape') ui.dropupOpen = false;
}

onMounted(() => {
  document.addEventListener('pointerdown', onDocPointerDown);
  document.addEventListener('keydown', onKey);
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onDocPointerDown);
  document.removeEventListener('keydown', onKey);
});
</script>

<template>
  <div id="add-node-wrapper" ref="wrapperRef" class="ra-add-node-wrapper">
    <button id="btn-add-node" type="button" class="ra-btn-add-node" :class="{ 'is-open': ui.dropupOpen }" title="Add Audio Filter / Processing Node" @click="toggleDropup">
      <span class="ra-plus-icon">+</span>
    </button>
    <div id="node-dropup-menu" class="ra-node-dropup-menu" :class="{ 'is-open': ui.dropupOpen }">
      <div class="ra-dropup-header">
        <div class="ra-dropup-title">Audio Processing Nodes</div>
        <div class="ra-dropup-sub">Click to add or toggle pipeline filters</div>
      </div>

      <div class="ra-dropup-section-label">Acoustic Noise Cancellation (Dual-Mic)</div>
      <template v-for="entry in [ANC_INPUT]" :key="entry.id">
        <div class="ra-dropup-item" :class="{ 'ra-locked-item': isNodeLocked(entry.id), 'ra-in-canvas': inCanvas(entry.id) }" @click="toggleNode(entry.id)">
          <div class="ra-dropup-item-left">
            <span class="ra-dropup-icon" :style="{ color: entry.color }">{{ entry.icon }}</span>
            <div class="ra-dropup-item-info">
              <div class="ra-dropup-item-name"><span>{{ entry.name }}</span><span class="ra-dropup-tag" :class="entry.tag?.cls">{{ entry.tag?.text }}</span></div>
              <div class="ra-dropup-item-desc">{{ entry.desc }}</div>
            </div>
          </div>
          <button type="button" class="ra-dropup-action-btn" :class="badge(entry.id).cls" :disabled="badge(entry.id).disabled">{{ badge(entry.id).text }}</button>
        </div>
      </template>

      <div
        class="ra-dropup-item"
        :class="{ 'ra-locked-item': isNodeLocked('anc_filter'), 'ra-disabled': ancFilterDisabled(), 'ra-in-canvas': hasAncFilter() }"
        @click="toggleNode('anc_filter')"
      >
        <div class="ra-dropup-item-left">
          <span class="ra-dropup-icon" style="color:#38bdf8;">🛡️</span>
          <div class="ra-dropup-item-info">
            <div class="ra-dropup-item-name"><span>ANC Filter</span><span class="ra-dropup-tag ra-tag-two-in">2-IN · 1-OUT</span></div>
            <div class="ra-dropup-item-desc">
              <template v-if="isNodeLocked('anc_filter')">🔒 <em>Not yet implemented (locked in Test Env).</em></template>
              <template v-else-if="hasAncIn()">Subtracts ambient room noise from main vocal stream using adaptive phase alignment.</template>
              <template v-else>🔒 <em>Locked: Requires ANC Mic Input first as reference stream.</em></template>
            </div>
          </div>
        </div>
        <button type="button" class="ra-dropup-action-btn" :class="badge('anc_filter', !hasAncIn()).cls" :disabled="badge('anc_filter', !hasAncIn()).disabled">{{ badge('anc_filter', !hasAncIn()).text }}</button>
      </div>

      <div class="ra-dropup-section-label">Echo &amp; Room Cancellation (WASAPI Loopback)</div>
      <div v-for="entry in [AEC]" :key="entry.id" class="ra-dropup-item" :class="{ 'ra-locked-item': isNodeLocked(entry.id), 'ra-in-canvas': inCanvas(entry.id) }" @click="toggleNode(entry.id)">
        <div class="ra-dropup-item-left">
          <span class="ra-dropup-icon" :style="{ color: entry.color }">{{ entry.icon }}</span>
          <div class="ra-dropup-item-info">
            <div class="ra-dropup-item-name"><span>{{ entry.name }}</span><span class="ra-dropup-tag" :class="entry.tag?.cls">{{ entry.tag?.text }}</span></div>
            <div class="ra-dropup-item-desc">{{ entry.desc }}</div>
          </div>
        </div>
        <button type="button" class="ra-dropup-action-btn" :class="badge(entry.id).cls" :disabled="badge(entry.id).disabled">{{ badge(entry.id).text }}</button>
      </div>

      <div class="ra-dropup-section-label">Vocal Processing Chain</div>
      <div v-for="entry in CHAIN" :key="entry.id" class="ra-dropup-item" :class="{ 'ra-locked-item': isNodeLocked(entry.id), 'ra-in-canvas': inCanvas(entry.id) }" @click="toggleNode(entry.id)">
        <div class="ra-dropup-item-left">
          <span class="ra-dropup-icon" :style="{ color: entry.color }">{{ entry.icon }}</span>
          <div class="ra-dropup-item-info">
            <div class="ra-dropup-item-name">{{ entry.name }}</div>
            <div class="ra-dropup-item-desc">{{ entry.desc }}</div>
          </div>
        </div>
        <button type="button" class="ra-dropup-action-btn" :class="badge(entry.id).cls" :disabled="badge(entry.id).disabled">{{ badge(entry.id).text }}</button>
      </div>

      <div class="ra-dropup-section-label" style="margin-top:10px;">Canvas &amp; Graph Tools</div>
      <div style="display:flex; gap:8px; margin-top:4px;">
        <button type="button" class="ra-dropup-tool-btn" @click="autoArrangeNodes()">📐 Auto-Arrange</button>
        <button type="button" class="ra-dropup-tool-btn" @click="resetDefaultWiring()">🔄 Reset Wires</button>
      </div>
    </div>
  </div>
</template>
