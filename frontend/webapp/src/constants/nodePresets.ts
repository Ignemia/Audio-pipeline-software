// The preset library of each node: the label and the values each preset sets.
import type { NodeId } from '../types/pipeline';
import { denoisePresetValues } from './denoiseConstants';
import { CompressorPresetUiCatalog } from './compressorPresetUiCatalog.ts';
import { HpfUiConstants } from './hpfUiConstants.ts';
import { LimiterPresetUiCatalog } from './limiterPresetUiCatalog.ts';
import { type PresetOption } from './presetOption.ts';

export const NODE_PRESETS: Partial<Record<NodeId, Record<string, PresetOption>>> = {
  anc_input: {
    rear_desk: { label: 'Rear Desk Mic (Facing Fans & Keyboard)', values: { dev: 'Realtek Audio (Rear Ambient Mic)', trim: 0.0, delayComp: 2.5, phaseInvert: false } },
    headset_back: { label: 'Headset Rear Capsule (Ambient Ear-Cup)', values: { dev: 'Headset Ambient Capsule', trim: -2.0, delayComp: 0.8, phaseInvert: false } },
    webcam_room: { label: 'Webcam Mic (Room Ambient Sensor)', values: { dev: 'HD Webcam Mic (Room Sensor)', trim: 3.0, delayComp: 4.2, phaseInvert: false } }
  },
  anc_filter: {
    fans_ac: { label: 'PC Fans & Air Conditioner Hum', values: { strength: 90, depthDb: -22.0, phaseAlign: 0.2, leakProtect: 40, filterBand: 'Low-Mid (Fans/AC: 40 Hz - 2 kHz)' } },
    keyboard_clatter: { label: 'Mechanical Keyboard & Mouse Clatter', values: { strength: 75, depthDb: -16.0, phaseAlign: -0.5, leakProtect: 55, filterBand: 'Mid-High (Keyboard/Clicks: 500 Hz - 6 kHz)' } },
    street_traffic: { label: 'Window Traffic & Street Rumble', values: { strength: 85, depthDb: -20.0, phaseAlign: 1.0, leakProtect: 35, filterBand: 'Low Rumble (Traffic & Sub-bass: 30 Hz - 800 Hz)' } },
    balanced_office: { label: 'Balanced Room Subtraction', values: { strength: 80, depthDb: -18.0, phaseAlign: 0.0, leakProtect: 50, filterBand: 'Full Band (40 Hz - 8 kHz)' } }
  },
  gate: {
    close_quiet: { label: 'Mic Closer to Face · Quiet Room', values: { thresh: -42, closeThresh: -48, attack: 2.0, hold: 60, release: 140, floor: -18, sidechainEnabled: true, sidechainHpfHz: 120.0, sidechainLpfHz: 6000.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    close_noisy: { label: 'Mic Closer to Face · Mechanical Keyboard & Fans', values: { thresh: -36, closeThresh: -44, attack: 1.5, hold: 40, release: 110, floor: -40, sidechainEnabled: true, sidechainHpfHz: 280.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    close_construction: { label: 'Mic Closer to Face · Construction Behind Window', values: { thresh: -32, closeThresh: -40, attack: 1.5, hold: 35, release: 90, floor: -80, sidechainEnabled: true, sidechainHpfHz: 300.0, sidechainLpfHz: 4200.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    far_quiet: { label: 'Mic Further from Face (30–50 cm) · Quiet Room', values: { thresh: -44, closeThresh: -50, attack: 2.0, hold: 80, release: 160, floor: -18, sidechainEnabled: true, sidechainHpfHz: 250.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    far_noisy: { label: 'Mic Further from Face (30–50 cm) · Noisy Room', values: { thresh: -38, closeThresh: -46, attack: 1.8, hold: 60, release: 120, floor: -40, sidechainEnabled: true, sidechainHpfHz: 280.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } }
  },
  denoise: {
    quiet: { label: 'Quiet Room · Subtle Ambient Floor', values: denoisePresetValues('natural') },
    fans_keyboard: { label: 'Mechanical Keyboard & PC Fan Hum', values: denoisePresetValues('balanced') },
    construction: { label: 'Construction Behind Closed Window', values: denoisePresetValues('strong') },
    traffic: { label: 'City Traffic Outside Window', values: { limit: 48, preset: 'custom' } },
    maximum: { label: 'Very Loud Room (Remove All You Can)', values: denoisePresetValues('maximum') }
  },
  // 1:1 mirror of SpeechGatePresetCatalog.PRESETS (src/dsp_nodes/speech_gate/speech_gate_preset_catalog)
  speech_gate: {
    conversation: { label: 'Conversation · Balanced Speech Detection', values: { preset: 'conversation', sensitivity: 50, onThresh: 0.5, offThresh: 0.35, hangoverMs: 300, minHoldMs: 150, lookaheadMs: 120, releaseMs: 40 } },
    noisy_desk: { label: 'Noisy Desk · Keyboard & Fans Rejected', values: { preset: 'noisy_desk', sensitivity: 25, onThresh: 0.65, offThresh: 0.45, hangoverMs: 350, minHoldMs: 200, lookaheadMs: 120, releaseMs: 40 } },
    whisper_sensitive: { label: 'Whisper Sensitive · Quiet Late-Night Speech', values: { preset: 'whisper_sensitive', sensitivity: 75, onThresh: 0.35, offThresh: 0.22, hangoverMs: 450, minHoldMs: 200, lookaheadMs: 200, releaseMs: 60, minLevelDb: -50 } },
    fast_ptt: { label: 'Fast Push-to-Talk · Low Latency Callouts', values: { preset: 'fast_ptt', sensitivity: 50, onThresh: 0.5, offThresh: 0.35, hangoverMs: 150, minHoldMs: 100, lookaheadMs: 60, releaseMs: 25 } }
  },
  hpf: {
    close: { label: 'Mic Closer to Face · Rumble & Pop Cleanup (85 Hz, 18 dB/oct)', values: { cutoff: 85, slope: '18 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q } },
    far: { label: 'Mic Further from Face · Natural Body, Singing-Safe (65 Hz, 12 dB/oct)', values: { cutoff: 65, slope: '12 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q } },
    heavy_desk: { label: 'Heavy Desk Vibrations / AC Rumble (110 Hz, 24 dB/oct)', values: { cutoff: 110, slope: '24 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q } }
  },
  // 1:1 mirror of CompressorPresetCatalog.PRESETS (src/dsp_nodes/compressor/compressor_preset_catalog)
  comp: CompressorPresetUiCatalog.PRESETS,
  // 1:1 mirror of LimiterPresetCatalog.PRESETS (src/dsp_nodes/limiter/limiter_preset_catalog)
  limiter: LimiterPresetUiCatalog.PRESETS,
  input: {
    close: { label: 'Mic Closer (0.0 dB Normal Trim)', values: { trim: 0.0, dcBlock: true, phaseInvert: false } },
    far: { label: 'Mic Further (+5.0 dB Digital Boost)', values: { trim: 5.0, dcBlock: true, phaseInvert: false } }
  },
  output: {
    standard: { label: 'Standard Master (0.0 dB)', values: { gain: 0.0, outputCap: 0.0 } },
    boost: { label: 'Stream Master Boost (+2.0 dB)', values: { gain: 2.0, outputCap: -0.5 } }
  },
  aec: {
    desk_speakers: {
      label: 'Desk Speakers (Balanced 128 ms AEC)',
      values: {
        cancelSpeakerLoop: true,
        aecStrength: 75,
        tailMs: 128,
        delayMode: 'auto',
        dereverbEnabled: false,
        dereverbStrength: 40
      }
    },
    living_room: {
      label: 'Living Room Speakers + Room Echo Reduction',
      values: {
        cancelSpeakerLoop: true,
        aecStrength: 88,
        tailMs: 200,
        delayMode: 'auto',
        dereverbEnabled: true,
        dereverbStrength: 65,
        roomRt60Ms: 650
      }
    },
    headphone_leak: {
      label: 'Open-Back Headphone Bleed Guard (64 ms)',
      values: {
        cancelSpeakerLoop: true,
        aecStrength: 55,
        tailMs: 64,
        delayMode: 'auto',
        dereverbEnabled: false,
        resDepthDb: 12
      }
    },
    dereverb_only: {
      label: 'Headphones + Room Dereverb Only',
      values: {
        cancelSpeakerLoop: false,
        aecStrength: 0,
        dereverbEnabled: true,
        dereverbStrength: 55,
        roomRt60Ms: 500
      }
    }
  }
};
