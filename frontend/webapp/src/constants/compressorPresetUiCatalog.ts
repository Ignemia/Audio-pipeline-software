import { CompressorUiConstants } from './compressorUiConstants.ts';
import type { PresetOption } from './presetOption.ts';

// 1:1 mirror of CompressorPresetCatalog.PRESETS (backend order preserved).
export class CompressorPresetUiCatalog {
  static PRESETS: Record<string, PresetOption> = {
    balanced: {
      label: 'Balanced Streamer · Natural Speaking Dynamics',
      values: {
        thresh: -20.0, ratio: 3.5, knee: 6.0, attack: 12.0, release: 100.0, lookahead: 0.0,
        makeup: 2.5, whisperBoost: 4.5, yellTame: 45.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    uniform: {
      label: 'Uniform Vocal · Boost Whispers & Cap Yells',
      values: {
        thresh: -24.0, ratio: 4.5, knee: 8.0, attack: 8.0, release: 90.0, lookahead: 0.0,
        makeup: 4.0, whisperBoost: 7.0, yellTame: 70.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    whispers: {
      label: 'Boost Whispers · Late Night & Quiet Speech',
      values: {
        thresh: -26.0, ratio: 3.5, knee: 10.0, attack: 12.0, release: 110.0, lookahead: 0.0,
        makeup: 4.5, whisperBoost: 9.0, yellTame: 35.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 12.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    yells: {
      label: 'Limit Yells · Rage Screams & Laugh Tamer',
      values: {
        thresh: -16.0, ratio: 7.0, knee: 4.0, attack: 4.0, release: 65.0, lookahead: 0.0,
        makeup: 1.5, whisperBoost: 1.5, yellTame: 90.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 5.0, sidechainHpfHz: 120.0, autoRelease: true
      }
    },
    broadcast: {
      label: 'Pro Broadcast Radio · Tight FM Presence',
      values: {
        thresh: -21.0, ratio: 4.0, knee: 8.0, attack: 10.0, release: 110.0, lookahead: 0.0,
        makeup: 3.5, whisperBoost: 4.0, yellTame: 60.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 90.0, autoRelease: true
      }
    },
    gentle: {
      label: 'Gentle Natural Voice · Minimal Leveling',
      values: {
        thresh: -15.0, ratio: 2.2, knee: 6.0, attack: 18.0, release: 130.0, lookahead: 0.0,
        makeup: 1.0, whisperBoost: 0.0, yellTame: 15.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 15.0, sidechainHpfHz: 80.0, autoRelease: true
      }
    }
  };
}
