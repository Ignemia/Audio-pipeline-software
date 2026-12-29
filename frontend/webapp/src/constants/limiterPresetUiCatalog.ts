import { LimiterUiConstants } from './limiterUiConstants.ts';
import type { PresetOption } from './presetOption.ts';

// 1:1 mirror of LimiterPresetCatalog.PRESETS (backend order preserved).
export class LimiterPresetUiCatalog {
  static PRESETS: Record<string, PresetOption> = {
    gamer_scream: {
      label: 'Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)',
      values: {
        ceiling: -1.0, lookahead: 1.5, holdMs: 0.5, release: 35.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    opus_discord_safe: {
      label: 'Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)',
      values: {
        ceiling: -1.5, lookahead: 1.5, holdMs: 0.75, release: 40.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    headphone_safe: {
      label: 'Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)',
      values: {
        ceiling: -3.0, lookahead: 2.0, holdMs: 1.0, release: 50.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    broadcast_master: {
      label: 'Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)',
      values: {
        ceiling: -1.0, lookahead: 3.0, holdMs: 1.0, release: 75.0,
        reactionMode: LimiterUiConstants.REACTION_SMOOTH, truePeak: true, autoRelease: true
      }
    },
    loud_max: {
      label: 'Maximum Digital Loudness (-0.3 dBTP · True Peak)',
      values: {
        ceiling: -0.3, lookahead: 1.0, holdMs: 0.5, release: 40.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    }
  };

  // Distinct ceilings of LimiterPresetCatalog.PRESETS, deepest first.
  static CEILING_CHIPS: Array<{ value: number; label: string }> = [
    { value: -3.0, label: 'Headphones (-3.0 dBFS)' },
    { value: -1.5, label: 'Opus / Discord (-1.5 dBFS)' },
    { value: -1.0, label: 'Gamer / Broadcast (-1.0 dBFS)' },
    { value: -0.3, label: 'Loud Max (-0.3 dBFS)' }
  ];
}
