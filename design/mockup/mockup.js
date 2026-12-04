// ResonantAudio Clean Mockup Controller
// Centered popups with backdrop blur, state snapshotting, OK/Cancel rollback,
// Basic & Advanced modes, User clarifications, and Overarching + Per-Node Presets.

let currentNodeType = null;
let currentConfigMode = 'basic'; // 'basic' | 'adv'
let activeSnapshot = null;       // Snapshot of state when popup opens
let tempState = null;            // Live working copy while popup is open

/* =========================================================================
 * Backend-Aligned DSP Constants (GUI mirrors of the authoritative Python source)
 *
 * Every number below is a 1:1 mirror of the Python implementation and must never
 * be tuned in the mockup. Sources:
 *   Compressor : src/dsp_nodes/compressor/constants.py (CompressorConstants),
 *                keys.py (CompressorParamKeys / CompressorTelemetryKeys),
 *                modes.py (CompressorDetectMode / CompressorPresetId),
 *                presets.py (CompressorPresetCatalog),
 *                macro_mapper.py (CompressorMacroMapper.resolve_basic),
 *                gain_computer.py (SoftKneeGainComputer.compute_nominal_gr_db)
 *   Limiter    : src/dsp_nodes/limiter/constants.py (LimiterConstants),
 *                src/dsp_output_controls/constants.py (LevelStageConstants),
 *                keys.py (LimiterParamKeys / LimiterTelemetryKeys),
 *                modes.py (LimiterReactionMode / LimiterPresetId),
 *                presets.py (LimiterPresetCatalog)
 *   Defaults   : src/config/schema.py DefaultSettingsFactory.DEFAULT_NODE_PARAMS
 *   DSP health : src/audio/engine.py AudioEngineService.get_dsp_health(),
 *                src/dsp_core/node_fault_state.py NodeFaultState.to_dict()
 * ========================================================================= */
class CompressorUiConstants {
  // Parameter ranges (CompressorConstants MIN_*/MAX_*)
  static MIN_THRESH_DB = -60.0;
  static MAX_THRESH_DB = 0.0;
  static MIN_RATIO = 1.0;
  static MAX_RATIO = 20.0;
  static MIN_KNEE_DB = 0.0;
  static MAX_KNEE_DB = 20.0;
  static MIN_ATTACK_MS = 0.5;
  static MAX_ATTACK_MS = 100.0;
  static MIN_RELEASE_MS = 10.0;
  static MAX_RELEASE_MS = 1000.0;
  static MIN_LOOKAHEAD_MS = 0.0;
  static MAX_LOOKAHEAD_MS = 5.0;
  static MIN_MAKEUP_DB = -12.0;
  static MAX_MAKEUP_DB = 24.0;
  static MIN_WHISPER_BOOST_DB = 0.0;
  static MAX_WHISPER_BOOST_DB = 12.0;
  static MIN_YELL_TAME_PCT = 0.0;
  static MAX_YELL_TAME_PCT = 100.0;
  static MIN_TARGET_VOL_DB = -12.0;
  static MAX_TARGET_VOL_DB = 12.0;
  static MIN_RMS_WINDOW_MS = 2.0;
  static MAX_RMS_WINDOW_MS = 30.0;
  static MIN_SIDECHAIN_HPF_HZ = 0.0;
  static MAX_SIDECHAIN_HPF_HZ = 250.0;

  // Calibrated factory defaults ("balanced" streamer preset)
  static DEFAULT_THRESH_DB = -20.0;
  static DEFAULT_RATIO = 3.5;
  static DEFAULT_KNEE_DB = 6.0;
  static DEFAULT_ATTACK_MS = 12.0;
  static DEFAULT_RELEASE_MS = 100.0;
  static DEFAULT_LOOKAHEAD_MS = 0.0;
  static DEFAULT_MAKEUP_DB = 2.5;
  static DEFAULT_WHISPER_BOOST_DB = 4.5;
  static DEFAULT_YELL_TAME_PCT = 45.0;
  static DEFAULT_TARGET_VOL_DB = 0.0;
  static DEFAULT_RMS_WINDOW_MS = 10.0;
  static DEFAULT_SIDECHAIN_HPF_HZ = 100.0;
  static DEFAULT_AUTO_RELEASE = true;

  // CompressorDetectMode members
  static DETECT_MODE_RMS = 'RMS';
  static DETECT_MODE_PEAK = 'Peak';

  // CompressorTelemetryKeys consumed by the popup readouts
  static TELEM_INPUT_DBFS = 'input_dbfs';
  static TELEM_OUTPUT_DBFS = 'output_dbfs';
  static TELEM_GAIN_REDUCTION_DB = 'gain_reduction_db';
  static TELEM_MOMENTARY_LUFS = 'momentary_lufs';
  static TELEM_IS_COMPRESSING = 'is_compressing';
  static TELEM_IS_BOOSTING_WHISPERS = 'is_boosting_whispers';
  static TELEM_EFFECTIVE_THRESH_DB = 'effective_thresh_db';
  static TELEM_EFFECTIVE_RATIO = 'effective_ratio';

  // KWeightingLoudnessMeter absolute gate (DspBaseConstants.SILENCE_DBFS floor)
  static LUFS_SILENCE_GATE = -70.0;
  static LUFS_NO_READING_TEXT = '-- LUFS';
}

class LimiterUiConstants {
  // Parameter ranges (LevelStageConstants LIMITER_*)
  static MIN_CEILING_DB = -12.0;
  static MAX_CEILING_DB = 0.0;
  static MIN_RELEASE_MS = 10.0;
  static MAX_RELEASE_MS = 500.0;
  static MIN_LOOKAHEAD_MS = 0.5;
  static MAX_LOOKAHEAD_MS = 5.0;
  static MIN_HOLD_MS = 0.0;
  static MAX_HOLD_MS = 5.0;

  // Calibrated factory defaults
  static DEFAULT_CEILING_DB = -1.0;
  static DEFAULT_RELEASE_MS = 35.0;
  static DEFAULT_LOOKAHEAD_MS = 1.5;
  static DEFAULT_HOLD_MS = 0.5;
  static DEFAULT_TRUE_PEAK = true;
  static DEFAULT_AUTO_RELEASE = true;

  // LimiterReactionMode macro timing profiles (LimiterConstants FAST_*/SMOOTH_*)
  static REACTION_FAST = 'fast';
  static REACTION_SMOOTH = 'smooth';
  static FAST_RELEASE_MS = 35.0;
  static FAST_LOOKAHEAD_MS = 1.5;
  static FAST_HOLD_MS = 0.5;
  static SMOOTH_RELEASE_MS = 75.0;
  static SMOOTH_LOOKAHEAD_MS = 3.0;
  static SMOOTH_HOLD_MS = 1.0;

  // LimiterTelemetryKeys consumed by the popup readouts
  static TELEM_GAIN_REDUCTION_DB = 'gain_reduction_db';
  static TELEM_IS_LIMITING = 'is_limiting';
  static TELEM_INPUT_TRUE_PEAK_DBTP = 'input_true_peak_dbtp';
  static TELEM_OUTPUT_TRUE_PEAK_DBTP = 'output_true_peak_dbtp';
  static TELEM_HEADROOM_DB = 'headroom_db';

  // Scream-Guard meter lane scale (shared by the live bar and the ceiling marker
  // so the marker sits at the same dBFS position the bar is clipped to).
  static METER_MIN_DB = -24.0;
  static METER_MAX_DB = 0.0;
  static METER_MIN_PCT = 2.0;
  static METER_MAX_PCT = 99.0;
  static NO_READING_DBTP_TEXT = '-- dBTP';
  static NO_READING_DB_TEXT = '-- dB';

  static dbToMeterPct(db) {
    const span = LimiterUiConstants.METER_MAX_DB - LimiterUiConstants.METER_MIN_DB;
    const raw = ((db - LimiterUiConstants.METER_MIN_DB) / span) * 100.0;
    return Math.max(LimiterUiConstants.METER_MIN_PCT, Math.min(LimiterUiConstants.METER_MAX_PCT, raw));
  }

  static reactionTiming(mode) {
    if (mode === LimiterUiConstants.REACTION_SMOOTH) {
      return {
        release: LimiterUiConstants.SMOOTH_RELEASE_MS,
        lookahead: LimiterUiConstants.SMOOTH_LOOKAHEAD_MS,
        holdMs: LimiterUiConstants.SMOOTH_HOLD_MS
      };
    }
    return {
      release: LimiterUiConstants.FAST_RELEASE_MS,
      lookahead: LimiterUiConstants.FAST_LOOKAHEAD_MS,
      holdMs: LimiterUiConstants.FAST_HOLD_MS
    };
  }
}

class CompressorMacroUiMapper {
  // Decoupled Basic-mode macro mapping (CompressorConstants BASIC_*)
  static BASIC_PCT_DIVISOR = 100.0;
  static BASIC_THRESH_BASE_DB = -16.0;
  static BASIC_THRESH_SLOPE_DB = 0.06;
  static BASIC_RATIO_BASE = 2.0;
  static BASIC_RATIO_LIN = 2.0;
  static BASIC_RATIO_QUAD = 4.0;
  static BASIC_ATTACK_BASE_MS = 22.0;
  static BASIC_ATTACK_SPAN_MS = 18.0;
  static BASIC_MAKEUP_GR_WEIGHT = 0.75;
  static BASIC_MAKEUP_BIAS_DB = 1.5;
  static BASIC_MAKEUP_MIN_DB = 0.0;
  static BASIC_MAKEUP_MAX_DB = 18.0;
  static NOMINAL_SPEECH_REF_DBFS = -18.0;
  static DISPLAY_DECIMALS = 10.0;

  static clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  static round1(value) {
    return Math.round(value * CompressorMacroUiMapper.DISPLAY_DECIMALS) / CompressorMacroUiMapper.DISPLAY_DECIMALS;
  }

  // Mirror of SoftKneeGainComputer.compute_nominal_gr_db()
  static nominalGrDb(threshDb, ratio, kneeDb) {
    if (ratio <= 1.0) return 0.0;
    const invSlope = 1.0 - (1.0 / ratio);
    const delta = CompressorMacroUiMapper.NOMINAL_SPEECH_REF_DBFS - threshDb;
    if (kneeDb <= 0.0) {
      return delta > 0.0 ? Math.max(0.0, invSlope * delta) : 0.0;
    }
    const halfW = 0.5 * kneeDb;
    if (delta < -halfW) return 0.0;
    if (delta > halfW) return Math.max(0.0, invSlope * delta);
    return Math.max(0.0, (invSlope * Math.pow(delta + halfW, 2)) / (2.0 * kneeDb));
  }

  // Mirror of CompressorMacroMapper.resolve_basic()
  static resolveBasic(whisperBoostDb, yellTamePct, targetVolDb, kneeDb, releaseMs) {
    const yt = CompressorMacroUiMapper.clamp(
      yellTamePct,
      CompressorUiConstants.MIN_YELL_TAME_PCT,
      CompressorUiConstants.MAX_YELL_TAME_PCT
    );
    const ytNorm = yt / CompressorMacroUiMapper.BASIC_PCT_DIVISOR;
    const wb = CompressorMacroUiMapper.clamp(
      whisperBoostDb,
      CompressorUiConstants.MIN_WHISPER_BOOST_DB,
      CompressorUiConstants.MAX_WHISPER_BOOST_DB
    );
    const tv = CompressorMacroUiMapper.clamp(
      targetVolDb,
      CompressorUiConstants.MIN_TARGET_VOL_DB,
      CompressorUiConstants.MAX_TARGET_VOL_DB
    );
    const threshDb = CompressorMacroUiMapper.BASIC_THRESH_BASE_DB
      - (CompressorMacroUiMapper.BASIC_THRESH_SLOPE_DB * yt);
    const ratio = CompressorMacroUiMapper.BASIC_RATIO_BASE
      + (CompressorMacroUiMapper.BASIC_RATIO_LIN * ytNorm)
      + (CompressorMacroUiMapper.BASIC_RATIO_QUAD * ytNorm * ytNorm);
    const attackMs = CompressorMacroUiMapper.BASIC_ATTACK_BASE_MS
      - (CompressorMacroUiMapper.BASIC_ATTACK_SPAN_MS * ytNorm);
    const grRef = CompressorMacroUiMapper.nominalGrDb(threshDb, ratio, kneeDb);
    const rawMakeup = (CompressorMacroUiMapper.BASIC_MAKEUP_GR_WEIGHT * grRef)
      + CompressorMacroUiMapper.BASIC_MAKEUP_BIAS_DB + tv;
    return {
      thresh: CompressorMacroUiMapper.round1(threshDb),
      ratio: CompressorMacroUiMapper.round1(ratio),
      attack: CompressorMacroUiMapper.round1(attackMs),
      makeup: CompressorMacroUiMapper.round1(
        CompressorMacroUiMapper.clamp(
          rawMakeup,
          CompressorMacroUiMapper.BASIC_MAKEUP_MIN_DB,
          CompressorMacroUiMapper.BASIC_MAKEUP_MAX_DB
        )
      ),
      knee: kneeDb,
      release: releaseMs,
      whisperBoost: wb,
      yellTame: yt,
      targetVol: tv
    };
  }

  // Inverse of the quadratic ratio macro, used only for legacy states that carry
  // Advanced DSP params but no Basic macros.
  static yellTameFromRatio(ratio) {
    const discriminant = 1.0 + (4.0 * (ratio - CompressorMacroUiMapper.BASIC_RATIO_BASE));
    if (discriminant <= 0.0) return CompressorUiConstants.MIN_YELL_TAME_PCT;
    const ytNorm = (-1.0 + Math.sqrt(discriminant)) / 4.0;
    const raw = ytNorm * CompressorMacroUiMapper.BASIC_PCT_DIVISOR;
    return CompressorMacroUiMapper.clamp(Math.round(raw / 5.0) * 5.0,
      CompressorUiConstants.MIN_YELL_TAME_PCT, CompressorUiConstants.MAX_YELL_TAME_PCT);
  }
}

// 1:1 mirror of CompressorPresetCatalog.PRESETS (backend order preserved).
class CompressorPresetUiCatalog {
  static PRESETS = {
    balanced: {
      label: '⚖️ Balanced Streamer · Natural Speaking Dynamics',
      values: {
        thresh: -20.0, ratio: 3.5, knee: 6.0, attack: 12.0, release: 100.0, lookahead: 0.0,
        makeup: 2.5, whisperBoost: 4.5, yellTame: 45.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    uniform: {
      label: '🎙️ Uniform Vocal · Boost Whispers & Cap Yells',
      values: {
        thresh: -24.0, ratio: 4.5, knee: 8.0, attack: 8.0, release: 90.0, lookahead: 0.0,
        makeup: 4.0, whisperBoost: 7.0, yellTame: 70.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    whispers: {
      label: '🌙 Boost Whispers · Late Night & Quiet Speech',
      values: {
        thresh: -26.0, ratio: 3.5, knee: 10.0, attack: 12.0, release: 110.0, lookahead: 0.0,
        makeup: 4.5, whisperBoost: 9.0, yellTame: 35.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 12.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    yells: {
      label: '🛡️ Limit Yells · Rage Screams & Laugh Tamer',
      values: {
        thresh: -16.0, ratio: 7.0, knee: 4.0, attack: 4.0, release: 65.0, lookahead: 0.0,
        makeup: 1.5, whisperBoost: 1.5, yellTame: 90.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 5.0, sidechainHpfHz: 120.0, autoRelease: true
      }
    },
    broadcast: {
      label: '📻 Pro Broadcast Radio · Tight FM Presence',
      values: {
        thresh: -21.0, ratio: 4.0, knee: 8.0, attack: 10.0, release: 110.0, lookahead: 0.0,
        makeup: 3.5, whisperBoost: 4.0, yellTame: 60.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 90.0, autoRelease: true
      }
    },
    gentle: {
      label: '🍃 Gentle Natural Voice · Minimal Leveling',
      values: {
        thresh: -15.0, ratio: 2.2, knee: 6.0, attack: 18.0, release: 130.0, lookahead: 0.0,
        makeup: 1.0, whisperBoost: 0.0, yellTame: 15.0, targetVol: 0.0,
        detectMode: 'RMS', rmsWindowMs: 15.0, sidechainHpfHz: 80.0, autoRelease: true
      }
    }
  };
}

// 1:1 mirror of LimiterPresetCatalog.PRESETS (backend order preserved).
class LimiterPresetUiCatalog {
  static PRESETS = {
    gamer_scream: {
      label: '🎮 Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)',
      values: {
        ceiling: -1.0, lookahead: 1.5, holdMs: 0.5, release: 35.0,
        reactionMode: 'fast', truePeak: true, autoRelease: true
      }
    },
    opus_discord_safe: {
      label: '💬 Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)',
      values: {
        ceiling: -1.5, lookahead: 1.5, holdMs: 0.75, release: 40.0,
        reactionMode: 'fast', truePeak: true, autoRelease: true
      }
    },
    headphone_safe: {
      label: '🎧 Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)',
      values: {
        ceiling: -3.0, lookahead: 2.0, holdMs: 1.0, release: 50.0,
        reactionMode: 'fast', truePeak: true, autoRelease: true
      }
    },
    broadcast_master: {
      label: '📻 Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)',
      values: {
        ceiling: -1.0, lookahead: 3.0, holdMs: 1.0, release: 75.0,
        reactionMode: 'smooth', truePeak: true, autoRelease: true
      }
    },
    loud_max: {
      label: '⚡ Maximum Digital Loudness (-0.3 dBTP · True Peak)',
      values: {
        ceiling: -0.3, lookahead: 1.0, holdMs: 0.5, release: 40.0,
        reactionMode: 'fast', truePeak: true, autoRelease: true
      }
    }
  };

  // Distinct ceilings of LimiterPresetCatalog.PRESETS, deepest first.
  static CEILING_CHIPS = [
    { db: -3.0, label: 'Headphones (-3.0)' },
    { db: -1.5, label: 'Opus / Discord (-1.5)' },
    { db: -1.0, label: 'Gamer / Broadcast (-1.0)' },
    { db: -0.3, label: 'Loud Max (-0.3)' }
  ];
}

// GET /api/state dsp_health + dsp_errors payload keys (AudioEngineService.get_dsp_health,
// AudioEngineConstants KEY_*, ApiResponseKeys, NodeFaultConstants KEY_*).
class DspHealthUiConstants {
  static HEALTH_KEY = 'dsp_health';
  static ERRORS_KEY = 'dsp_errors';
  static KEY_DEGRADED = 'degraded';
  static KEY_CONSECUTIVE = 'consecutive_errors';
  static KEY_BYPASSED_NODES = 'bypassed_nodes';
  static KEY_FAILING_NODES = 'failing_nodes';
  static KEY_FAULTED_NODES = 'faulted_nodes';
  static KEY_ERROR_COUNT = 'count';
  static KEY_LAST_ERROR = 'last_error';
  static KEY_NODE_ID = 'node_id';
  static KEY_TOTAL_FAILURES = 'total_failures';

  static PILL_ID = 'dsp-health-pill';
  static DOT_ID = 'dsp-health-dot';
  static LABEL_ID = 'dsp-health-label';
  static BADGE_CLASS = 'node-fault-badge';
  static NODE_FAULT_CLASS = 'node-faulted';
  static NODE_BYPASSED_CLASS = 'node-fault-bypassed';

  static LABEL_HEALTHY = 'DSP Healthy';
  static LABEL_DEGRADED = 'DSP Degraded';
  static LABEL_FAULTS = 'DSP Faults';
  static BADGE_AUTO_BYPASS = 'AUTO-BYPASS';
  static BADGE_FAULT = 'FAULT';
  static BADGE_RECOVERED = 'RECOVERED';
  static TOOLTIP_HEALTHY = 'All DSP nodes processed the last block without a contained failure.';
  static TOOLTIP_UNKNOWN = 'DSP health unavailable (backend did not report dsp_health).';
}

// Single source of truth for node parameter states
const nodeStates = {
  input: { dev: 'Shure MV7', trim: 0.0, bypassed: false, dcBlock: true, phaseInvert: false, gainSmoothMs: 5.0 },
  aec: {
    mode: 'basic',
    cancelSpeakerLoop: true,
    refDevice: 'default',
    aecStrength: 75,
    tailMs: 128,
    delayMode: 'auto',
    manualDelayMs: 0,
    stepSize: 0.45,
    dtdSensitivity: 0.55,
    resDepthDb: 18,
    gainFloorDb: -24,
    dereverbEnabled: false,
    dereverbStrength: 45,
    roomRt60Ms: 450,
    earlyReflectMs: 32,
    divergenceGuard: true,
    bypassed: false
  },
  anc_input: {
    mode: 'basic',
    dev: 'Realtek Audio (Rear Ambient Mic)',
    trim: 0.0,
    delayComp: 2.5,
    phaseInvert: false,
    bypassed: false
  },
  anc_filter: {
    mode: 'basic',
    strength: 85,
    depthDb: -18.0,
    phaseAlign: 0.0,
    leakProtect: 45,
    filterBand: 'Full Band (40 Hz - 8 kHz)',
    filterOrder: '128 Taps (NLMS)',
    muStep: 0.015,
    bypassed: false
  },
  gate: {
    mode: 'basic',
    thresh: -48.0, closeThresh: -54.0,
    attack: 2.0, hold: 150, release: 200, floor: -40,
    detectMode: 'RMS',
    rmsWindowMs: 15.0,
    sidechainEnabled: true,
    sidechainHpfHz: 250.0,
    sidechainLpfHz: 4500.0,
    autoFloorMargin: true,
    bypassed: false
  },
  denoise: {
    mode: 'basic',
    model: 'RNNoise',
    limit: 28,
    quality: 'float32',
    hopSize: '10 ms (480 spl)',
    sampleLength: '5 seconds',
    vadThresh: 0.50,
    bypassed: false
  },
  hpf: {
    mode: 'basic',
    cutoff: 85, slope: '18 dB/oct', qFactor: 0.707,
    bypassed: false
  },
  comp: {
    mode: 'basic',
    thresh: CompressorUiConstants.DEFAULT_THRESH_DB,
    ratio: CompressorUiConstants.DEFAULT_RATIO,
    knee: CompressorUiConstants.DEFAULT_KNEE_DB,
    attack: CompressorUiConstants.DEFAULT_ATTACK_MS,
    release: CompressorUiConstants.DEFAULT_RELEASE_MS,
    lookahead: CompressorUiConstants.DEFAULT_LOOKAHEAD_MS,
    makeup: CompressorUiConstants.DEFAULT_MAKEUP_DB,
    whisperBoost: CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB,
    yellTame: CompressorUiConstants.DEFAULT_YELL_TAME_PCT,
    targetVol: CompressorUiConstants.DEFAULT_TARGET_VOL_DB,
    detectMode: CompressorUiConstants.DETECT_MODE_RMS,
    rmsWindowMs: CompressorUiConstants.DEFAULT_RMS_WINDOW_MS,
    sidechainHpfHz: CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ,
    autoRelease: CompressorUiConstants.DEFAULT_AUTO_RELEASE,
    bypassed: false
  },
  eq: {
    mode: 'basic',
    bandCount: 10,
    frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
    gains: [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0],
    curveType: 'bezier',
    lockHorizontal: true,
    lockVertical: false,
    outGain: 0.0,
    bypassed: false
  },
  limiter: {
    mode: 'basic',
    ceiling: LimiterUiConstants.DEFAULT_CEILING_DB,
    release: LimiterUiConstants.DEFAULT_RELEASE_MS,
    lookahead: LimiterUiConstants.DEFAULT_LOOKAHEAD_MS,
    holdMs: LimiterUiConstants.DEFAULT_HOLD_MS,
    reactionMode: LimiterUiConstants.REACTION_FAST,
    truePeak: LimiterUiConstants.DEFAULT_TRUE_PEAK,
    autoRelease: LimiterUiConstants.DEFAULT_AUTO_RELEASE,
    bypassed: false
  },
  output: { dest: 'VB-Cable In', gain: 0.0, outputCap: 0.0, gainSmoothMs: 5.0, bypassed: false }
};

// Global Application Settings (Mode is Primary + Overarching Presets)
let globalState = {
  appMode: 'basic', // 'basic' | 'adv'
  activeOverarching: 'close_balanced',
  hardwareTier: 'high', // 'budget' | 'mid' | 'high'
  mic: 'Shure MV7 (USB Audio Device)',
  phones: 'Headphones (Sony INZONE H9)',
  buffer: '128'
};
let globalSnapshot = null;
let tempGlobalMode = 'basic';
let tempGlobalOverarching = 'close_balanced';
let overarchingPresetChanged = false;

/* =========================================================================
 * Presets Library (Per-Node and Overarching Pipeline)
 * ========================================================================= */
const nodePresets = {
  anc_input: {
    rear_desk: { label: 'Rear Desk Mic (Facing Fans & Keyboard)', values: { dev: 'Realtek Audio (Rear Ambient Mic)', trim: 0.0, delayComp: 2.5, phaseInvert: false } },
    headset_back: { label: 'Headset Rear Capsule (Ambient Ear-Cup)', values: { dev: 'Headset Ambient Capsule', trim: -2.0, delayComp: 0.8, phaseInvert: false } },
    webcam_room: { label: 'Webcam Mic (Room Ambient Sensor)', values: { dev: 'HD Webcam Mic (Room Sensor)', trim: 3.0, delayComp: 4.2, phaseInvert: false } }
  },
  anc_filter: {
    fans_ac: { label: '🌀 PC Fans & Air Conditioner Hum', values: { strength: 90, depthDb: -22.0, phaseAlign: 0.2, leakProtect: 40, filterBand: 'Low-Mid (Fans/AC: 40 Hz - 2 kHz)' } },
    keyboard_clatter: { label: '⌨️ Mechanical Keyboard & Mouse Clatter', values: { strength: 75, depthDb: -16.0, phaseAlign: -0.5, leakProtect: 55, filterBand: 'Mid-High (Keyboard/Clicks: 500 Hz - 6 kHz)' } },
    street_traffic: { label: '🚗 Window Traffic & Street Rumble', values: { strength: 85, depthDb: -20.0, phaseAlign: 1.0, leakProtect: 35, filterBand: 'Low Rumble (Traffic & Sub-bass: 30 Hz - 800 Hz)' } },
    balanced_office: { label: '🏢 Balanced Room Subtraction', values: { strength: 80, depthDb: -18.0, phaseAlign: 0.0, leakProtect: 50, filterBand: 'Full Band (40 Hz - 8 kHz)' } }
  },
  gate: {
    close_quiet: { label: 'Mic Closer to Face · Quiet Room', values: { thresh: -42, closeThresh: -48, attack: 2.0, hold: 60, release: 140, floor: -18, sidechainEnabled: true, sidechainHpfHz: 120.0, sidechainLpfHz: 6000.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    close_noisy: { label: 'Mic Closer to Face · Mechanical Keyboard & Fans', values: { thresh: -36, closeThresh: -44, attack: 1.5, hold: 40, release: 110, floor: -40, sidechainEnabled: true, sidechainHpfHz: 280.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    close_construction: { label: 'Mic Closer to Face · Construction Behind Window', values: { thresh: -32, closeThresh: -40, attack: 1.5, hold: 35, release: 90, floor: -80, sidechainEnabled: true, sidechainHpfHz: 300.0, sidechainLpfHz: 4200.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    far_quiet: { label: 'Mic Further from Face (30–50 cm) · Quiet Room', values: { thresh: -44, closeThresh: -50, attack: 2.0, hold: 80, release: 160, floor: -18, sidechainEnabled: true, sidechainHpfHz: 250.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } },
    far_noisy: { label: 'Mic Further from Face (30–50 cm) · Noisy Room', values: { thresh: -38, closeThresh: -46, attack: 1.8, hold: 60, release: 120, floor: -40, sidechainEnabled: true, sidechainHpfHz: 280.0, sidechainLpfHz: 4500.0, rmsWindowMs: 15.0, autoFloorMargin: true } }
  },
  denoise: {
    quiet: { label: 'Quiet Room · Subtle Ambient Floor', values: { model: 'RNNoise', limit: 18 } },
    fans_keyboard: { label: 'Mechanical Keyboard & PC Fan Hum', values: { model: 'RNNoise', limit: 30 } },
    construction: { label: 'Construction Behind Closed Window', values: { model: 'DeepFilterNet', limit: 42 } },
    traffic: { label: 'City Traffic Outside Window', values: { model: 'DeepFilterNet', limit: 48 } },
    bypass: { label: 'Zero Noise Removal (Studio Treated / Raw)', values: { model: 'Off', limit: 0 } }
  },
  hpf: {
    close: { label: 'Mic Closer to Face · Proximity De-Boom (85 Hz, 18 dB/oct)', values: { cutoff: 85, slope: '18 dB/oct' } },
    far: { label: 'Mic Further from Face · Natural Body (65 Hz, 12 dB/oct)', values: { cutoff: 65, slope: '12 dB/oct' } },
    heavy_desk: { label: 'Heavy Desk Vibrations / AC Rumble (110 Hz, 24 dB/oct)', values: { cutoff: 110, slope: '24 dB/oct' } }
  },
  // 1:1 mirror of CompressorPresetCatalog.PRESETS (src/dsp_nodes/compressor/presets.py)
  comp: CompressorPresetUiCatalog.PRESETS,
  eq: {
    close: {
      label: 'Mic Closer to Face · De-Mud & Crisp Presence',
      values: { gains: [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0] }
    },
    far: {
      label: 'Mic Further Away (30–50 cm) · Body Restoration',
      values: { gains: [-6.0, 0.0, 5.5, 4.0, -5.0, -2.0, 3.0, 6.0, 2.0, -3.0] }
    },
    broadcast: {
      label: 'Pro Broadcast Radio · Chest Warmth & Sheen',
      values: { gains: [-12.0, -6.0, 4.5, -4.5, -2.5, 0.0, 3.5, 6.0, 3.0, -1.0] }
    },
    clarity: {
      label: 'Podcast Vocal Clarity · De-Ess & Anti-Boxiness',
      values: { gains: [-12.0, -6.0, -3.0, -5.0, -2.5, 1.5, 4.5, 6.0, -3.5, 2.0] }
    },
    bright: {
      label: 'Bright Speech · Intelligibility & Consonants',
      values: { gains: [-12.0, -6.0, -2.0, -4.0, -1.5, 2.0, 5.0, 6.5, 4.0, 1.0] }
    },
    warm: {
      label: 'Warm & Rich Vocal · Intimate Podcast Host',
      values: { gains: [-10.0, -3.0, 5.0, -2.0, -3.0, 0.0, 2.5, 4.0, 1.5, -2.0] }
    },
    flat: {
      label: 'Reset Flat (0.0 dB all bands)',
      values: { gains: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] }
    }
  },
  // 1:1 mirror of LimiterPresetCatalog.PRESETS (src/dsp_nodes/limiter/presets.py)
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

const overarchingPresets = {
  close_balanced: {
    label: 'Mic Close · Balanced',
    summary: 'Tuned for microphones 5–10 cm from mouth. Rolls off low proximity boom (85 Hz HPF & -6 dB @ 250 Hz mud scoop), sets Gate threshold to -40 dB, applies RNNoise (28 dB limit), gentle 3.2:1 compression, and +6.0 dB intelligibility boost at 4 kHz.',
    apply: () => {
      nodeStates.hpf.cutoff = 85; nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.gate.thresh = -40; nodeStates.gate.closeThresh = -46; nodeStates.gate.floor = -75;
      nodeStates.denoise.model = 'RNNoise'; nodeStates.denoise.limit = 28;
      nodeStates.comp.thresh = -18; nodeStates.comp.ratio = 3.2; nodeStates.comp.makeup = 3.5;
      nodeStates.comp.whisperBoost = 5.0; nodeStates.comp.yellTame = 50; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_noisy: {
    label: 'Mic Close · Noisy Room / Keyboard',
    summary: 'For close mic speech near mechanical keyboards, mouse clicks, or heavy fan noise. Fast-chatter Gate (-36 dB), RNNoise at 35 dB suppression limit, punchy 3.5:1 compression, and de-mudded EQ with keyboard click roll-off.',
    apply: () => {
      nodeStates.hpf.cutoff = 90; nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.gate.thresh = -36; nodeStates.gate.closeThresh = -44; nodeStates.gate.floor = -85;
      nodeStates.denoise.model = 'RNNoise'; nodeStates.denoise.limit = 35;
      nodeStates.comp.thresh = -20; nodeStates.comp.ratio = 3.5; nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 5.5; nodeStates.comp.yellTame = 60; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-14.0, -8.0, -5.5, -6.0, -3.0, 1.0, 4.5, 6.0, 1.5, -2.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_construction: {
    label: 'Mic Close · Construction Outside',
    summary: 'Heavy environmental disturbance. DeepFilterNet AI Studio denoiser (44 dB limit) removes drills and street rumbles, 100 Hz HPF brickwall roll-off, tight gate floor (-90 dB), and aggressive -15 dB sub-rumble EQ filtration.',
    apply: () => {
      nodeStates.hpf.cutoff = 100; nodeStates.hpf.slope = '24 dB/oct';
      nodeStates.gate.thresh = -34; nodeStates.gate.closeThresh = -42; nodeStates.gate.floor = -90;
      nodeStates.denoise.model = 'DeepFilterNet'; nodeStates.denoise.limit = 44;
      nodeStates.comp.thresh = -19; nodeStates.comp.ratio = 3.8; nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 6.0; nodeStates.comp.yellTame = 65; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-15.0, -10.0, -6.0, -5.5, -2.5, 0.5, 4.0, 6.0, 2.0, -3.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  far_quiet: {
    label: 'Mic Further (30–50cm) · Quiet Room',
    summary: 'For desk stand mics placed 30–50 cm away in a quiet room. Adds +5.0 dB digital preamp lift, sensitive -48 dB Gate, gentle 65 Hz HPF to preserve chest tone, makeup leveling (+6.5 dB), and restorative EQ (+5.5 dB chest warmth, -5.0 dB room boxiness scoop, +6.0 dB clarity).',
    apply: () => {
      nodeStates.input.trim = 5.0;
      nodeStates.hpf.cutoff = 65; nodeStates.hpf.slope = '12 dB/oct';
      nodeStates.gate.thresh = -48; nodeStates.gate.closeThresh = -54; nodeStates.gate.hold = 150; nodeStates.gate.release = 200; nodeStates.gate.floor = -40; nodeStates.gate.sidechainEnabled = true; nodeStates.gate.autoFloorMargin = true;
      nodeStates.denoise.model = 'RNNoise'; nodeStates.denoise.limit = 22;
      nodeStates.comp.thresh = -26; nodeStates.comp.ratio = 4.5; nodeStates.comp.makeup = 6.5;
      nodeStates.comp.whisperBoost = 8.0; nodeStates.comp.yellTame = 55; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-6.0, 0.0, 5.5, 4.0, -5.0, -2.0, 3.0, 6.0, 2.0, -3.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  far_noisy: {
    label: 'Mic Further (30–50cm) · Noisy / Traffic',
    summary: 'For desk mics further away in rooms with street traffic or air conditioning. Balances high digital lift (+4.5 dB) with DeepFilterNet noise removal (40 dB), tighter gate hysteresis, distance warmth compensation, and aggressive room echo cuts.',
    apply: () => {
      nodeStates.input.trim = 4.5;
      nodeStates.hpf.cutoff = 85; nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.gate.thresh = -42; nodeStates.gate.closeThresh = -50; nodeStates.gate.floor = -80;
      nodeStates.denoise.model = 'DeepFilterNet'; nodeStates.denoise.limit = 40;
      nodeStates.comp.thresh = -24; nodeStates.comp.ratio = 4.0; nodeStates.comp.makeup = 5.5;
      nodeStates.comp.whisperBoost = 7.5; nodeStates.comp.yellTame = 60; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-8.0, -2.0, 5.0, 3.5, -5.5, -2.5, 3.5, 6.0, 1.5, -4.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  broadcast_pro: {
    label: 'Pro Broadcast Studio',
    summary: 'Pristine broadcast radio tone. Gentle 75 Hz Butterworth HPF, transparent RNNoise floor, 4:1 soft-knee broadcast compression, screaming protection (-1.0 dBFS), and classic broadcast EQ (+4.5 dB chest warmth, -4.5 dB proximity scoop, +6.0 dB presence, +3.0 dB air sheen).',
    apply: () => {
      nodeStates.hpf.cutoff = 75; nodeStates.hpf.slope = '12 dB/oct';
      nodeStates.gate.thresh = -44; nodeStates.gate.closeThresh = -50; nodeStates.gate.floor = -70;
      nodeStates.denoise.model = 'RNNoise'; nodeStates.denoise.limit = 24;
      nodeStates.comp.thresh = -22; nodeStates.comp.ratio = 4.0; nodeStates.comp.makeup = 5.0; nodeStates.comp.knee = 8.0;
      nodeStates.comp.whisperBoost = 6.5; nodeStates.comp.yellTame = 55; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-12.0, -6.0, 4.5, -4.5, -2.5, 0.0, 3.5, 6.0, 3.0, -1.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  custom: {
    label: 'Custom',
    summary: 'Custom per-node tuning is active. Select any overarching preset above to replace node parameters across the chain.',
    apply: null
  }
};

// User Clarifications & Explanations Dictionary
const paramClarifications = {
  anc_input_dev: {
    title: 'ANC Reference Microphone',
    desc: 'Selects the auxiliary hardware microphone directed away from the speaker to sample ambient room noise.',
    higher: 'Pointing away from mouth prevents your voice from being cancelled by the subtraction engine.',
    lower: 'Must be on low-jitter audio drivers to prevent timing drift.',
    suggestions: 'Rear-facing mic capsule, webcam mic pointing into room, or desk room sensor.'
  },
  anc_input_trim: {
    title: 'Ambient Gain Trim',
    desc: 'Calibrates the input amplitude of the room noise reference to match room acoustic levels on the main mic.',
    higher: 'Amplifies weak room sensor microphones.',
    lower: 'Prevents clipping on loud background clatter.',
    suggestions: 'Calibrate so ambient noise matches main microphone room level.'
  },
  anc_input_delay: {
    title: 'Physical Distance Delay Compensation',
    desc: 'Compensates for the sound wave arrival time difference between the mouth mic and ambient noise mic.',
    higher: 'Sound travels at ~343 m/s (~1 ms per 34 cm). Match the physical distance between your two microphones.',
    lower: 'Accurate time alignment is mandatory for constructive destructive interference.',
    suggestions: 'Headset rear capsule: 0.5–1.0 ms | Desk mic to room mic: 2.0–5.0 ms'
  },
  anc_filter_strength: {
    title: 'ANC Cancellation Depth',
    desc: 'Controls how aggressively the ambient microphone signal is subtracted from the primary vocal stream.',
    higher: 'Higher depths eliminate louder background hums, but require accurate phase alignment to prevent hollow acoustic artifacts.',
    lower: 'Subtle depths preserve 100% natural vocal body while gently attenuating steady room drones.',
    suggestions: 'General streaming: 75–85% (-16 to -20 dB) | Heavy AC/Fans: 90–95%'
  },
  anc_filter_phase: {
    title: 'Fine Phase Alignment',
    desc: 'Fine-tunes phase offset to achieve exact 180° inverted destructive wave cancellation at the subtraction junction.',
    higher: 'Adjust until ambient noise nulls out completely on the audition monitor.',
    lower: 'Misalignment causes comb filtering or incomplete cancellation.',
    suggestions: 'Listen via Audition monitor while adjusting to find the acoustic null point.'
  },
  anc_filter_leak: {
    title: 'Voice Bleed Protection',
    desc: 'Prevents the ANC filter from subtracting speech if your voice faintly bleeds into the ambient reference mic.',
    higher: 'Protects voice warmth and fullness; pauses subtraction when voice energy is detected in the reference.',
    lower: 'Maximum noise cancellation, but may slightly thin voice if room mic is close to mouth.',
    suggestions: 'Recommended: 45–60% for desk mics, 35–45% for rear headset capsules.'
  },
  gate_thresh: {
    title: 'Open Threshold',
    desc: 'The volume level required to open the gate and let your voice through.',
    higher: 'Gate stays closed more aggressively; only loud speech opens it. May cut off quiet words.',
    lower: 'Gate opens easily for quiet whispers, but may leak background keyboard clicks or fan hum.',
    suggestions: 'Default: -42 dB | Quiet room: -48 dB | Loud keyboard: -36 dB'
  },
  gate_close_thresh: {
    title: 'Close Threshold (Hysteresis)',
    desc: 'The level below which the gate closes. Setting this lower than the Open Threshold prevents rapid stuttering on trailing words.',
    higher: 'Closes earlier, closer to opening level. Can cause chatter or fluttering on trailing syllables.',
    lower: 'Allows natural speech decay before shutting, ensuring smooth sentences.',
    suggestions: 'Keep 4 to 8 dB below Open Threshold (Default: -48 dB)'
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
    suggestions: 'Conversational speech: 40 – 80 ms (Default: 60 ms)'
  },
  gate_release: {
    title: 'Release Time',
    desc: 'How long the gate takes to smoothly fade to silence after the hold period expires.',
    higher: 'Smooth, natural decay. Prevents abrupt sentence cutoffs.',
    lower: 'Snaps shut quickly. Eliminates background room noise, but can sound unnatural.',
    suggestions: 'Conversational speech: 100 – 150 ms (Default: 120 ms)'
  },
  gate_floor: {
    title: 'Floor Attenuation',
    desc: 'How much the audio is muted when the gate is closed.',
    higher: 'Leaves subtle natural room tone (e.g. -40 dB) instead of total dead air.',
    lower: 'Total silence (-80 dB to -96 dB); completely silences room hum between words.',
    suggestions: 'Full silence: -80 dB | Broadcast natural room presence: -60 dB'
  },

  comp_thresh: {
    title: 'Compression Threshold',
    desc: 'The level above which volume taming begins. Peaks louder than this threshold get squashed.',
    higher: 'Only extreme shouts and sudden loud laughter get compressed; normal dialogue remains untouched.',
    lower: 'Compresses continuously on almost every word; creates a tight, highly squashed broadcast vocal consistency.',
    suggestions: 'Standard vocal: -18 dB to -22 dB (Default: -20 dB)'
  },
  comp_ratio: {
    title: 'Compression Ratio',
    desc: 'How aggressively loud peaks are turned down once they cross the threshold.',
    higher: 'Heavy leveling (e.g. 6:1 to 10:1); locks volume strictly in place like an FM radio host.',
    lower: 'Gentle, transparent leveling (e.g. 2:1 to 3:1); preserves natural voice dynamic expression.',
    suggestions: 'Streaming/Gaming vocal: 3:1 to 4:1 (Default: 3.5:1)'
  },
  comp_knee: {
    title: 'Soft Knee Width',
    desc: 'Curves the transition into compression around the threshold, making onset smoother and less noticeable.',
    higher: 'Gradual, silky transition; virtually inaudible compression even at higher ratios.',
    lower: 'Hard knee (0 dB); sudden abrupt clamp at exact threshold, punchy but more noticeable.',
    suggestions: 'Smooth vocals: 4 – 8 dB (Default: 6 dB)'
  },
  comp_attack: {
    title: 'Compressor Attack',
    desc: 'How quickly the compressor clamps down on sudden loud vocal peaks.',
    higher: 'Lets initial vocal transient punch slip through before clamping down, giving speech presence.',
    lower: 'Clamps down instantly on every syllable peak; smoother, but can sound slightly flat if set too fast.',
    suggestions: 'Spoken dialogue: 10 – 25 ms (Default: 15 ms)'
  },
  comp_release: {
    title: 'Compressor Release',
    desc: 'How fast volume returns to normal after a loud peak subsides.',
    higher: 'Smooth, sustained volume control; prevents audible "pumping" volume surges.',
    lower: 'Quick volume recovery; can make quiet details pop, but rapid volume breathing artifacts can occur.',
    suggestions: 'Vocal natural release: 80 – 140 ms (Default: 100 ms)'
  },
  comp_makeup: {
    title: 'Makeup Gain',
    desc: 'Output volume boost to compensate for gain lost during peak compression.',
    higher: 'Brings overall vocal loudness up significantly in Discord/OBS/stream without clipping.',
    lower: 'Maintains original vocal loudness levels.',
    suggestions: 'Typical compensation: +3.0 to +5.0 dB (Default: +4.0 dB)'
  },
  comp_whisper_boost: {
    title: 'Boost Whispers (Quiet Speech Lift)',
    desc: 'Amplifies soft whispers and quiet dialogue up into the clear target volume window.',
    higher: 'Lifts faint whispers, breathy syllables, and distant speech up to clear speaking volume.',
    lower: 'Leaves soft speech at its natural low volume.',
    suggestions: 'Conversational streaming: +5.0 to +7.0 dB | Late night whispers: +9.0 to +11.0 dB'
  },
  comp_yell_tame: {
    title: 'Limit Yells & Screams (Ear Saver)',
    desc: 'Clamps down heavily on sudden screams, loud laughter, and shout spikes so they never blast listeners.',
    higher: 'Aggressive clamp (6:1 to 10:1 ratio); yelling stays at conversational volume.',
    lower: 'Natural dynamics (2:1 to 3:1 ratio); preserves louder expressive bursts.',
    suggestions: 'Gamer screaming / rage laughs: 70% to 90% | Natural dialogue: 40% to 50%'
  },
  comp_target_vol: {
    title: 'Target Output Volume (Uniform Level)',
    desc: 'Sets the final listening volume of your leveled voice. All whispers and screams are normalized around this loudness.',
    higher: 'Louder overall stream volume (+3.0 to +6.0 dB) for noisy platforms or quiet microphones.',
    lower: 'Comfortable softer listening volume (-3.0 to -6.0 dB) for intimate late-night chat.',
    suggestions: 'Discord / Twitch standard: 0.0 dB | YouTube / Broadcast loud: +3.0 dB'
  },
  comp_detect_mode: {
    title: 'Sidechain Level Detector Mode',
    desc: 'Chooses how the compressor measures incoming loudness before deciding how much to turn down.',
    higher: 'Peak detection reacts to the single loudest sample; clamps fast transients and plosives hard.',
    lower: 'RMS averaging follows the perceived loudness of a whole syllable; smoother, more natural vocal leveling.',
    suggestions: 'Vocal streaming / podcasting: RMS (Default) | Percussive or plosive-heavy sources: Peak'
  },
  comp_rms_window: {
    title: 'RMS Integration Window',
    desc: 'Length of the averaging window the RMS detector integrates over (2 – 30 ms).',
    higher: 'Longer windows ignore short peaks; slower, calmer gain movement on sustained speech.',
    lower: 'Shorter windows track syllable onsets closely; faster response but more audible gain riding.',
    suggestions: 'Balanced speech: 10 ms (Default) | Fast scream capture: 5 ms | Very smooth: 12 – 15 ms'
  },
  comp_sc_hpf: {
    title: 'Sidechain High-Pass Filter',
    desc: '2nd-order Butterworth high-pass on the detector input only (the audio path is untouched).',
    higher: 'Removes desk rumble and plosive energy from the detector so low bass no longer triggers compression.',
    lower: '0 Hz (off) lets the full band drive the detector; bass-heavy sources will pump the vocal gain.',
    suggestions: 'Vocal default: 100 Hz (Default) | Rumble-heavy desks: 120 Hz | Natural body: 80 – 90 Hz'
  },
  comp_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Dual-stage charge-form release that shortens on fast peaks and lengthens on sustained loud speech.',
    higher: 'On: recovery adapts to program material, reducing both distortion and audible pumping.',
    lower: 'Off: the manual release slider value is used verbatim for a fixed, predictable recovery.',
    suggestions: 'Leave On for live vocals (Default); turn Off only when replicating a fixed hardware behaviour'
  },

  hpf_cutoff: {
    title: 'Cutoff Frequency',
    desc: 'Eliminates sub-audible low rumble, mechanical desk bumps, and plosive wind ("P", "B" pops) below this frequency.',
    higher: 'Thins out the low-end; helps boomy microphones, but values above 120 Hz will make male voices sound tinny.',
    lower: 'Preserves full chest resonance and warm bass, but allows desk vibrations and AC hum through.',
    suggestions: 'Male voices: 70 – 85 Hz | Female voices: 80 – 100 Hz | Desk boom: 90 Hz'
  },
  hpf_slope: {
    title: 'Filter Slope Order',
    desc: 'How steep the low-cut frequency roll-off curve is.',
    higher: '24 dB/oct (4th order); brickwall steep attenuation for heavy desk vibrations or cheap boom arms.',
    lower: '12 dB/oct (2nd order); smooth, musical, natural low-end taper.',
    suggestions: 'Standard broadcast voice: 12 dB/oct (Default)'
  },
  hpf_q: {
    title: 'Resonance / Q-Factor',
    desc: 'Damping behavior at the cutoff point. Butterworth response is Q=0.707 (maximally flat passband).',
    higher: 'Adds a resonant bass bump right above the cutoff frequency, giving an artificial bass punch.',
    lower: 'Gentler, more gradual roll-off without any resonance peak.',
    suggestions: 'Butterworth neutral: 0.707 (Default)'
  },

  denoise_model: {
    title: 'AI Suppression Engine',
    desc: 'Selects the deep neural network architecture responsible for filtering speech from background noise.',
    higher: 'DeepFilterNet: Studio full-band 48 kHz model; removes complex, irregular sounds, but uses moderate CPU.',
    lower: 'RNNoise: Lightweight hybrid GRU network; negligible CPU impact (<1%), rock-solid for competitive gaming.',
    suggestions: 'Competitive gaming: RNNoise | Studio / Podcasting: DeepFilterNet'
  },
  denoise_limit: {
    title: 'Suppression Limit',
    desc: 'The maximum amount of noise attenuation the AI is allowed to apply in decibels.',
    higher: 'Aggressive background elimination; cuts out loud vacuum cleaners or lawnmowers, but can introduce subtle robotic timbre.',
    lower: 'Gentle, transparent noise reduction; preserves 100% natural vocal timbre without artifacts.',
    suggestions: 'Normal room: 20 – 30 dB | Noisy environment: 35 – 45 dB (Default: 30 dB)'
  },
  denoise_quality: {
    title: 'Inference Precision',
    desc: 'Mathematical precision of neural model weights (Float32 vs Int8 quantized).',
    higher: 'Float32: Maximum acoustic fidelity and timbre preservation, standard CPU usage.',
    lower: 'Int8 Quantized: Cuts CPU usage by ~40% via SIMD vectorization, with negligible loss in speech quality.',
    suggestions: 'Float32 on modern CPUs; Int8 for ultra-low latency or laptops'
  },
  denoise_hop: {
    title: 'Inference Frame Hop Size',
    desc: 'The audio chunk size processed per neural inference step.',
    higher: '20 ms (960 samples): Lower CPU overhead, but adds 20ms of audio latency.',
    lower: '10 ms (480 samples): Ultra-low processing latency (~10ms), standard for real-time gaming.',
    suggestions: 'Real-time gaming & streaming: 10 ms (Default)'
  },
  denoise_sample_len: {
    title: 'Noise Calibration Buffer',
    desc: 'Duration of ambient room room silence gathered when pressing "Sample Room Noise".',
    higher: 'Longer sample (10s) builds a highly detailed steady-state noise profile of air conditioners and fans.',
    lower: 'Short sample (2s) quick calibration.',
    suggestions: 'Standard room profile: 5 seconds'
  },
  denoise_vad: {
    title: 'VAD Speech Probability',
    desc: 'Voice Activity Detection confidence threshold required before unmuting voice bands.',
    higher: 'Requires high speech confidence; keeps background noise completely locked out.',
    lower: 'Sensitive to very quiet speech, but soft coughs or throat clears might be classified as speech.',
    suggestions: 'Balanced: 0.50 (Default)'
  },

  lim_ceiling: {
    title: 'Brickwall Ceiling',
    desc: 'The absolute maximum digital volume peak that will ever be output to the virtual device.',
    higher: '0.0 dBFS; maximum digital loudness, but risks inter-sample distortion in lossy encoders like Discord Opus.',
    lower: 'Leaves safety headroom (-1.0 dBFS) so unexpected screams or laugh bursts never clip downstream.',
    suggestions: 'Broadcast safety standard: -0.5 dBFS to -1.0 dBFS'
  },
  lim_release: {
    title: 'Limiter Release Time',
    desc: 'How quickly the limiter releases attenuation after an extreme peak occurs.',
    higher: 'Smooth recovery, prevents distortion on prolonged loud yells.',
    lower: 'Returns to normal conversation volume rapidly after a sudden clap or bump.',
    suggestions: 'Safe voice limit: 40 – 70 ms (Default: 50 ms)'
  },
  lim_reaction: {
    title: 'Scream Clamp Reaction Speed',
    desc: 'How quickly the brickwall limiter releases attenuation after clamping an extreme screaming spike.',
    higher: 'Smooth voice decay (75 ms); broadcast standard, avoids abrupt volume dips.',
    lower: 'Fast instantaneous recovery (35 ms); ideal for high-intensity gaming with rapid shout bursts.',
    suggestions: 'Gaming / Screaming: Fast | Podcast / Dialogue: Smooth'
  },
  lim_lookahead: {
    title: 'Lookahead Buffer',
    desc: 'Pre-analyzes audio a few milliseconds ahead so the limiter can start clamping before a sharp peak strikes.',
    higher: 'Guarantees zero transient clip distortion, but introduces an extra 2–3 ms of headphone monitoring latency.',
    lower: 'Minimum possible latency (1.0 ms), but ultra-fast transients might graze the ceiling.',
    suggestions: 'Balanced: 1.5 ms (Default)'
  },
  lim_hold: {
    title: 'Peak Hold Time',
    desc: 'Minimum time the limiter keeps its maximum attenuation before it is allowed to recover.',
    higher: 'Longer hold (1.0 ms) keeps sustained screams firmly pinned under the ceiling with no ripple.',
    lower: 'Short hold (0.5 ms) recovers immediately after the peak, keeping quiet words loud and natural.',
    suggestions: 'Gaming / screams: 0.5 ms | Opus-Discord: 0.75 ms | Broadcast: 1.0 ms'
  },
  lim_true_peak: {
    title: 'True-Peak (4× Inter-Sample) Guard',
    desc: 'Measures the reconstructed analogue waveform via 4× oversampling instead of only the stored samples.',
    higher: 'On: catches inter-sample peaks so lossy encoders (Opus/AAC) and DACs never overload.',
    lower: 'Off: sample-peak only; slightly less attenuation but inter-sample overshoot can clip downstream.',
    suggestions: 'Always leave On for streaming/Discord (Default: True-Peak On)'
  },
  lim_auto_release: {
    title: 'Adaptive (Program-Dependent) Release',
    desc: 'Charge-form release that slows down on sustained loud passages and speeds up on isolated peaks.',
    higher: 'On: prevents both low-frequency distortion on long yells and slow recovery after single claps.',
    lower: 'Off: uses the manual release slider value verbatim for a fixed, predictable recovery curve.',
    suggestions: 'Leave On for live vocals (Default); turn Off only to replicate a fixed hardware limiter'
  },

  eq_faders: {
    title: 'Graphic EQ Peaking Bands',
    desc: 'Adjusts tonal balance across the frequency spectrum. Boosts enhance presence or warmth; cuts remove muddiness or harshness.',
    higher: 'Boost (+dB); adds energy at that frequency (e.g. +3 dB at 4 kHz adds crisp vocal presence).',
    lower: 'Cut (-dB); attenuates boxiness (e.g. -2 dB at 250–500 Hz cleans up muddy room reflections).',
    suggestions: 'Rule of thumb: Cut narrow boxy mud first, boost broad presence gently (+1 to +3 dB).'
  },

  io_gain: {
    title: 'Signal Trim / Master Gain',
    desc: 'Digital volume adjustment applied at the start or end of the processing chain.',
    higher: 'Lifts a naturally quiet microphone before processing.',
    lower: 'Reduces digital level if the hardware microphone preamp is coming in too hot.',
    suggestions: 'Aim for raw microphone dialogue to sit around -18 to -12 dBFS (Default: 0.0 dB)'
  },
  io_smooth: {
    title: 'Parameter Zipper-Noise Smoothing',
    desc: 'Exponential ramp duration applied when changing gain or ceiling so live slider drags never click or pop.',
    higher: 'Ultra-smooth transitions (10–25 ms) during live automation.',
    lower: 'Instantaneous step response (0–5 ms) with minimal lag (Default: 5.0 ms).',
    suggestions: 'Real-time dialogue: 5.0 ms (Default) | Instant step tests: 0.0 ms'
  },
  aec_loop: {
    title: 'Cancel Speakers Feedback Loop',
    desc: 'Uses Windows WASAPI speaker loopback audio as a real-time far-end reference to subtract speaker playback before it loops back through your mic.',
    higher: 'ON: Adapts a PBFDAF linear echo model + residual post-filter against the active playback speakers.',
    lower: 'OFF: Disables speaker loopback subtraction (useful if wearing closed headphones and only using Room Dereverb).',
    suggestions: 'Enable whenever using desk speakers, soundbars, or open-back headphones.'
  },
  aec_ref_device: {
    title: 'Speaker Loopback Reference Endpoint',
    desc: 'Selects which Windows audio playback endpoint feeds the AEC reference path (zero-latency WASAPI loopback).',
    higher: 'Choose your exact active speaker output if multiple audio devices exist.',
    lower: 'Default follows your current Windows Default Playback Speakers.',
    suggestions: 'Recommended: Windows Default Playback Speakers (Auto)'
  },
  aec_strength: {
    title: 'AEC Cancellation Strength',
    desc: 'Controls overall aggressiveness of both the adaptive PBFDAF filter step rate and residual spectral echo suppression.',
    higher: 'Maximum speaker suppression (80–100%), cutting stubborn room speaker tail at slightly higher residual gating risk.',
    lower: 'Gentle cancellation (30–60%) preserving full natural ambient bloom during double-talk.',
    suggestions: 'Desk speakers: 75% (Default) | Loud far speakers: 85–95%'
  },
  aec_dereverb: {
    title: 'Room Echo / Dereverb',
    desc: 'Suppresses late room reflections ("boxy hall echo") caused by hard walls in untreated rooms, sharing the 512-pt STFT pass.',
    higher: 'Stronger dereverb (55–80%) makes untreated rooms sound closer and drier.',
    lower: 'Subtle (25–45%) reduces hollow tails without thinning vocal warmth.',
    suggestions: 'Untreated room / distant mic: On at 45–65%'
  },
  aec_tail: {
    title: 'Adaptive Filter Tail Length',
    desc: 'Duration of acoustic impulse response memory modeled by the partitioned FFT adaptive filter.',
    higher: '200–256 ms handles large, reverberant rooms where speaker reflections bounce multiple times.',
    lower: '64–128 ms uses less CPU and converges faster in dry desk setups.',
    suggestions: 'Near-field desk monitors: 128 ms | Large reverberant room: 200 ms'
  },
  aec_delay: {
    title: 'Bulk Acoustic & USB Buffering Delay',
    desc: 'Aligns Windows loopback audio against mic arrival timing before the adaptive filter.',
    higher: 'Manual Delay lets you lock a measured ms offset.',
    lower: 'Auto (GCC-PHAT) continuously locks onto speaker-to-mic propagation delay (0–250 ms).',
    suggestions: 'Recommended: Auto (GCC-PHAT)'
  },
  aec_step: {
    title: 'PBFDAF Adaptation Step Size',
    desc: 'Controls how quickly the partitioned frequency-domain NLMS weights adapt to speaker movement or room changes.',
    higher: '0.60–0.85 adapts rapidly after moving your mic or chair, slightly noisier steady state.',
    lower: '0.20–0.45 gives deep steady-state cancellation and strong robustness to vocal bursts.',
    suggestions: 'Balanced: 0.45 (Default)'
  },
  aec_dtd: {
    title: 'Double-Talk Detector Sensitivity',
    desc: 'Detects when you speak at the same time your speakers play, freezing adaptive weights to prevent canceling your own voice.',
    higher: 'More eager voice protection (0.70–0.85) — slower echo adaptation during speech.',
    lower: 'Balanced (0.45–0.55) allows rapid echo convergence while protecting vocal timbre.',
    suggestions: 'Default: 0.55'
  },
  aec_res: {
    title: 'Residual Echo Suppression Depth',
    desc: 'Post-filter spectral suppression applied to leftover non-linear speaker harmonics after PBFDAF subtraction.',
    higher: '24–36 dB crushes faint speaker bleed.',
    lower: '12–18 dB keeps speech transparent when speakers and voice overlap.',
    suggestions: 'Balanced: 18 dB (Default)'
  },
  aec_floor: {
    title: 'Spectral Post-Filter Gain Floor',
    desc: 'Minimum linear attenuation cap applied in the spectral post-filter so background tone never chops to harsh digital zeros.',
    higher: '-12 to -18 dBFS leaves soft natural room ambience.',
    lower: '-30 to -45 dBFS produces near-silent speaker muting between phrases.',
    suggestions: 'Default: -24 dBFS'
  },
  aec_rt60: {
    title: 'Estimated Room RT60 Decay',
    desc: 'Target room reverberation decay constant used by the exponential spectral decay estimator.',
    higher: '700–1200 ms models concrete, glass, or tiled halls with long echoes.',
    lower: '200–450 ms fits carpeted bedrooms or desk nooks.',
    suggestions: 'Typical untreated bedroom/office: 450 ms (Default)'
  },
  aec_early: {
    title: 'Early Reflections Protection Boundary',
    desc: 'Time offset dividing beneficial early chest reflections from smeared late room reverb tails.',
    higher: '45–60 ms preserves natural room warmth longer before suppressing late decay.',
    lower: '20–32 ms starts dereverb earlier for a very dry studio close-mic tone.',
    suggestions: 'Default: 32 ms'
  }
};

document.addEventListener('DOMContentLoaded', () => {
  initWindowResizer();
  initNodePositions();
  initNodeDragging();
  initPinWiring();
  drawWires();
  window.addEventListener('resize', drawWires);
  document.getElementById('canvas-bg').addEventListener('scroll', drawWires);

  updateTopBarModeDisplay();
  updateTopBarPresetDisplay();
  setHardwareTier(globalState.hardwareTier || 'high');
  renderDropupMenu();

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      cancelClickConnect();
      closeAddNodeDropup();
      if (activeHelpPopover) closeHelp();
      else {
        cancelNodePopup();
        cancelGlobalPopup();
      }
    }
  });

  document.addEventListener('pointerdown', (e) => {
    if (activeHelpPopover && !activeHelpPopover.contains(e.target) && !e.target.classList.contains('help-btn')) {
      closeHelp();
    }
    const dropupWrapper = document.getElementById('add-node-wrapper');
    if (dropupWrapper && !dropupWrapper.contains(e.target)) {
      closeAddNodeDropup();
    }
    if (activeConnectingPin && !e.target.closest('.pin')) {
      cancelClickConnect();
    }
  });
});

/* =========================================================================
 * 0. Desktop Window Resizing Controller (Edges & Corners)
 * Starting: 1200x800 | Min: 720x480 | Max: 1600x900
 * ========================================================================= */
const WIN_BOUNDS = {
  MIN_W: 720,
  MAX_W: 1600,
  MIN_H: 480,
  MAX_H: 900,
  DEFAULT_W: 1200,
  DEFAULT_H: 800
};

let currentWinWidth = WIN_BOUNDS.DEFAULT_W;
let currentWinHeight = WIN_BOUNDS.DEFAULT_H;

function initWindowResizer() {
  const appWindow = document.getElementById('app-window');
  if (!appWindow) return;

  const handles = document.querySelectorAll('.resize-handle');
  handles.forEach((handle) => {
    handle.addEventListener('mousedown', (e) => {
      e.preventDefault();
      e.stopPropagation();

      const dir = handle.dataset.dir;
      const startX = e.clientX;
      const startY = e.clientY;
      const startW = appWindow.offsetWidth;
      const startH = appWindow.offsetHeight;

      appWindow.classList.add('is-resizing');
      document.body.style.userSelect = 'none';

      const cursorMap = {
        t: 'ns-resize',
        b: 'ns-resize',
        l: 'ew-resize',
        r: 'ew-resize',
        tl: 'nwse-resize',
        br: 'nwse-resize',
        tr: 'nesw-resize',
        bl: 'nesw-resize'
      };
      document.body.style.cursor = cursorMap[dir] || 'default';

      function onMouseMove(moveEvent) {
        const deltaX = moveEvent.clientX - startX;
        const deltaY = moveEvent.clientY - startY;

        let newW = startW;
        let newH = startH;

        if (dir.includes('r')) newW = startW + deltaX;
        if (dir.includes('l')) newW = startW - deltaX;
        if (dir.includes('b')) newH = startH + deltaY;
        if (dir.includes('t')) newH = startH - deltaY;

        newW = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(newW)));
        newH = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(newH)));

        currentWinWidth = newW;
        currentWinHeight = newH;

        appWindow.style.width = `${newW}px`;
        appWindow.style.height = `${newH}px`;

        updateDimensionDisplays(newW, newH);
        appWindow.classList.toggle('is-compact', newW < 960 || newH < 580);
        drawWires();
      }

      function onMouseUp() {
        appWindow.classList.remove('is-resizing');
        document.body.style.userSelect = '';
        document.body.style.cursor = '';
        window.removeEventListener('mousemove', onMouseMove);
        window.removeEventListener('mouseup', onMouseUp);
        drawWires();
        if (window.phase2Bridge && !window.phase2Bridge.isHydrating) {
          window.phase2Bridge.syncLayout({
            ui: { width: currentWinWidth, height: currentWinHeight }
          });
        }
      }

      window.addEventListener('mousemove', onMouseMove);
      window.addEventListener('mouseup', onMouseUp);
    });
  });

  if (window.ResizeObserver) {
    const ro = new ResizeObserver(() => {
      drawWires();
    });
    ro.observe(appWindow);
    const canvas = document.getElementById('canvas-bg');
    if (canvas) ro.observe(canvas);
  }

  updateDimensionDisplays(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
}

function setWindowSize(w, h, skipSync = false) {
  const appWindow = document.getElementById('app-window');
  if (!appWindow) return;

  const clampedW = Math.max(WIN_BOUNDS.MIN_W, Math.min(WIN_BOUNDS.MAX_W, Math.round(w)));
  const clampedH = Math.max(WIN_BOUNDS.MIN_H, Math.min(WIN_BOUNDS.MAX_H, Math.round(h)));

  currentWinWidth = clampedW;
  currentWinHeight = clampedH;

  appWindow.style.width = `${clampedW}px`;
  appWindow.style.height = `${clampedH}px`;

  updateDimensionDisplays(clampedW, clampedH);
  appWindow.classList.toggle('is-compact', clampedW < 960 || clampedH < 580);

  setTimeout(drawWires, 30);
  if (!skipSync && window.phase2Bridge && !window.phase2Bridge.isHydrating) {
    window.phase2Bridge.syncLayout({
      ui: { width: clampedW, height: clampedH }
    });
  }
}

function toggleMaxWindow() {
  if (currentWinWidth === WIN_BOUNDS.MAX_W && currentWinHeight === WIN_BOUNDS.MAX_H) {
    setWindowSize(WIN_BOUNDS.DEFAULT_W, WIN_BOUNDS.DEFAULT_H);
  } else {
    setWindowSize(WIN_BOUNDS.MAX_W, WIN_BOUNDS.MAX_H);
  }
}

function updateDimensionDisplays(w, h) {
  const ribbonBadge = document.getElementById('ribbon-dim-badge');
  const winPill = document.getElementById('win-dim-pill');

  let suffix = '';
  if (w === WIN_BOUNDS.MIN_W && h === WIN_BOUNDS.MIN_H) suffix = ' (Min)';
  else if (w === WIN_BOUNDS.MAX_W && h === WIN_BOUNDS.MAX_H) suffix = ' (Max)';

  if (ribbonBadge) {
    ribbonBadge.textContent = `${w} × ${h} px${suffix}`;
  }
  if (winPill) {
    winPill.textContent = `${w} × ${h}`;
  }

  const b720 = document.getElementById('btn-size-720');
  const b1200 = document.getElementById('btn-size-1200');
  const b1600 = document.getElementById('btn-size-1600');

  if (b720) b720.classList.toggle('active', w === 720 && h === 480);
  if (b1200) b1200.classList.toggle('active', w === 1200 && h === 800);
  if (b1600) b1600.classList.toggle('active', w === 1600 && h === 900);
}

/* =========================================================================
 * 1. Node Graph Topology, Free 2D Drag-and-Drop & Custom Rewiring
 * ========================================================================= */
const defaultNodePositions = {
  'node-input': { x: 40, y: 70 },
  'node-aec': { x: 260, y: 70 },
  'node-gate': { x: 480, y: 70 },
  'node-denoise': { x: 700, y: 70 },
  'node-hpf': { x: 920, y: 70 },
  'node-anc-input': { x: 40, y: 225 },
  'node-anc-filter': { x: 260, y: 225 },
  'node-comp': { x: 40, y: 380 },
  'node-eq': { x: 260, y: 380 },
  'node-limiter': { x: 480, y: 380 },
  'node-output': { x: 700, y: 380 }
};

let nodePositions = {};

function initNodePositions() {
  for (const [id, pos] of Object.entries(defaultNodePositions)) {
    if (!nodePositions[id]) {
      nodePositions[id] = { ...pos };
    }
    const el = document.getElementById(id);
    if (el) {
      el.style.left = nodePositions[id].x + 'px';
      el.style.top = nodePositions[id].y + 'px';
    }
  }
}

let justDraggedNode = false;

function initNodeDragging() {
  const container = document.getElementById('nodes-container');
  if (!container) return;

  container.addEventListener('pointerdown', (e) => {
    // Ignore clicks on pins, buttons, sliders, inputs
    if (e.target.closest('.pin') || e.target.closest('button') || e.target.closest('input')) return;

    const node = e.target.closest('.audio-node');
    if (!node) return;

    const nodeId = node.id;
    if (!nodePositions[nodeId]) {
      nodePositions[nodeId] = {
        x: node.offsetLeft || 50,
        y: node.offsetTop || 50
      };
    }

    const startMouseX = e.clientX;
    const startMouseY = e.clientY;
    const initialX = nodePositions[nodeId].x;
    const initialY = nodePositions[nodeId].y;
    let hasMoved = false;

    const onPointerMove = (ev) => {
      const dx = ev.clientX - startMouseX;
      const dy = ev.clientY - startMouseY;
      if (!hasMoved && Math.hypot(dx, dy) > 4) {
        hasMoved = true;
        node.classList.add('is-dragging');
      }

      if (hasMoved) {
        const newX = Math.max(10, initialX + dx);
        const newY = Math.max(10, initialY + dy);
        nodePositions[nodeId].x = newX;
        nodePositions[nodeId].y = newY;
        node.style.left = newX + 'px';
        node.style.top = newY + 'px';
        drawWires();
      }
    };

    const onPointerUp = () => {
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerup', onPointerUp);

      if (hasMoved) {
        node.classList.remove('is-dragging');
        justDraggedNode = true;
        setTimeout(() => { justDraggedNode = false; }, 80);
        drawWires();
        if (window.phase2Bridge && !window.phase2Bridge.isHydrating) {
          window.phase2Bridge.syncLayout({ node_positions: nodePositions });
        }
      }
    };

    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);
  });
}

const activeNodes = new Set([
  'input',
  'gate',
  'aec',
  'denoise',
  'hpf',
  'comp',
  'eq',
  'limiter',
  'output'
]);

function isNodeActive(type) {
  return activeNodes.has(type);
}

function updateContainerLayout() {
  const container = document.getElementById('nodes-container');
  if (!container) return;
  const hasAnc = isNodeActive('anc_input') || isNodeActive('anc_filter');
  container.classList.toggle('has-anc', hasAnc);
}

let graphEdges = [
  { id: 'e1', fromNode: 'node-input', fromPin: 'pin-out', toNode: 'node-aec', toPin: 'pin-in' },
  { id: 'e2', fromNode: 'node-aec', fromPin: 'pin-out', toNode: 'node-gate', toPin: 'pin-in' },
  { id: 'e3', fromNode: 'node-gate', fromPin: 'pin-out', toNode: 'node-denoise', toPin: 'pin-in' },
  { id: 'e4', fromNode: 'node-denoise', fromPin: 'pin-out', toNode: 'node-hpf', toPin: 'pin-in' },
  { id: 'e5', fromNode: 'node-hpf', fromPin: 'pin-out', toNode: 'node-comp', toPin: 'pin-in' },
  { id: 'e6', fromNode: 'node-comp', fromPin: 'pin-out', toNode: 'node-eq', toPin: 'pin-in' },
  { id: 'e7', fromNode: 'node-eq', fromPin: 'pin-out', toNode: 'node-limiter', toPin: 'pin-in' },
  { id: 'e8', fromNode: 'node-limiter', fromPin: 'pin-out', toNode: 'node-output', toPin: 'pin-in' }
];

function connectNodes(fromNode, fromPin, toNode, toPin) {
  if (fromNode === toNode) return false;
  if (window.phase2Bridge) {
    const srcId = window.phase2Bridge._fromDomNodeId(fromNode);
    const dstId = window.phase2Bridge._fromDomNodeId(toNode);
    if (window.phase2Bridge.isNodeLocked(srcId) || window.phase2Bridge.isNodeLocked(dstId)) {
      window.phase2Bridge.showToast('Cannot wire locked node in Implemented-Only Test Env.', 'error');
      return false;
    }
  }
  const previousEdges = graphEdges.map(e => ({ ...e }));
  // An input pin can only receive one connection
  graphEdges = graphEdges.filter(e => !(e.toNode === toNode && e.toPin === toPin));
  // Disallow duplicate exact edge
  graphEdges = graphEdges.filter(e => !(e.fromNode === fromNode && e.fromPin === fromPin && e.toNode === toNode && e.toPin === toPin));

  const isAnc = (toPin === 'pin-in-anc' || fromNode === 'node-anc-input');
  const edgeId = `edge_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`;

  graphEdges.push({
    id: edgeId,
    fromNode,
    fromPin,
    toNode,
    toPin,
    isAnc
  });

  drawWires();
  if (window.phase2Bridge) window.phase2Bridge.syncGraphEdges(graphEdges, previousEdges);
  return true;
}

function removeEdge(edgeId) {
  const previousEdges = graphEdges.map(e => ({ ...e }));
  graphEdges = graphEdges.filter(e => e.id !== edgeId);
  drawWires();
  if (window.phase2Bridge) window.phase2Bridge.syncGraphEdges(graphEdges, previousEdges);
}

function autoArrangeNodes() {
  for (const [id, pos] of Object.entries(defaultNodePositions)) {
    nodePositions[id] = { ...pos };
    const el = document.getElementById(id);
    if (el) {
      el.style.left = pos.x + 'px';
      el.style.top = pos.y + 'px';
    }
  }
  drawWires();
  if (window.phase2Bridge && !window.phase2Bridge.isHydrating) {
    window.phase2Bridge.syncLayout({ node_positions: nodePositions });
  }
}

function resetDefaultWiring() {
  const implOnly = Boolean(
    window.phase2Bridge &&
    window.phase2Bridge.environment &&
    window.phase2Bridge.environment.implemented_only
  );
  const toDomId = (nid) => (
    window.phase2Bridge
      ? window.phase2Bridge._toDomNodeId(nid)
      : (nid === 'anc_input' ? 'node-anc-input' : (nid === 'anc_filter' ? 'node-anc-filter' : `node-${nid}`))
  );
  const isAvailable = (nid) => isNodeActive(nid) && (!implOnly || !window.phase2Bridge.isNodeLocked(nid));

  const chain = Phase2WorkstationBridge.CANONICAL_MAIN_CHAIN.filter(isAvailable);
  const rebuilt = [];
  for (let i = 0; i < chain.length - 1; i++) {
    const cur = chain[i];
    const nxt = chain[i + 1];
    rebuilt.push({
      id: `e_${i + 1}`,
      fromNode: toDomId(cur),
      fromPin: 'pin-out',
      toNode: toDomId(nxt),
      toPin: nxt === 'anc_filter' ? 'pin-in-main' : 'pin-in'
    });
  }
  if (isAvailable('anc_input') && isAvailable('anc_filter')) {
    rebuilt.push({
      id: 'e-anc-ref',
      fromNode: 'node-anc-input',
      fromPin: 'pin-out',
      toNode: 'node-anc-filter',
      toPin: 'pin-in-anc',
      isAnc: true
    });
  }

  graphEdges = rebuilt;
  drawWires();
  if (window.phase2Bridge) window.phase2Bridge.syncGraphEdges(graphEdges, null);
}

function addNode(type) {
  if (window.phase2Bridge && window.phase2Bridge.isNodeLocked(type)) {
    window.phase2Bridge.showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
    return;
  }
  if (type === 'anc_filter' && !isNodeActive('anc_input')) {
    alert('ANC Filter requires an ANC Mic Input node first to provide the room noise reference stream.');
    return;
  }
  activeNodes.add(type);
  const toDomId = (nid) => (
    window.phase2Bridge
      ? window.phase2Bridge._toDomNodeId(nid)
      : (nid === 'anc_input' ? 'node-anc-input' : (nid === 'anc_filter' ? 'node-anc-filter' : `node-${nid}`))
  );
  const domId = toDomId(type);
  const el = document.getElementById(domId);
  if (el) el.classList.remove('is-hidden');

  // If adding anc_filter, auto-connect default wires if not present
  if (type === 'anc_filter') {
    const firstDownstream = isNodeActive('aec') ? 'node-aec' : (isNodeActive('gate') ? 'node-gate' : 'node-output');
    if (!graphEdges.some(e => e.toNode === 'node-anc-filter' && e.toPin === 'pin-in-main')) {
      graphEdges = graphEdges.filter(e => !(e.fromNode === 'node-input' && e.toNode === firstDownstream));
      graphEdges.push({ id: `e_${Date.now()}_1`, fromNode: 'node-input', fromPin: 'pin-out', toNode: 'node-anc-filter', toPin: 'pin-in-main' });
    }
    if (isNodeActive('anc_input') && !graphEdges.some(e => e.toNode === 'node-anc-filter' && e.toPin === 'pin-in-anc')) {
      graphEdges.push({ id: `e_${Date.now()}_2`, fromNode: 'node-anc-input', fromPin: 'pin-out', toNode: 'node-anc-filter', toPin: 'pin-in-anc', isAnc: true });
    }
    if (!graphEdges.some(e => e.fromNode === 'node-anc-filter')) {
      graphEdges.push({ id: `e_${Date.now()}_3`, fromNode: 'node-anc-filter', fromPin: 'pin-out', toNode: firstDownstream, toPin: 'pin-in' });
    }
  } else if (type !== 'anc_input') {
    const chain = Phase2WorkstationBridge.CANONICAL_MAIN_CHAIN;
    const idx = chain.indexOf(type);
    const isUnlocked = (nid) => !window.phase2Bridge || !window.phase2Bridge.isNodeLocked(nid);

    let pred = null;
    for (let i = idx - 1; i >= 0; i--) {
      if (isNodeActive(chain[i]) && isUnlocked(chain[i])) {
        pred = chain[i];
        break;
      }
    }
    let succ = null;
    for (let i = idx + 1; i < chain.length; i++) {
      if (isNodeActive(chain[i]) && isUnlocked(chain[i])) {
        succ = chain[i];
        break;
      }
    }

    if (pred) {
      const predDom = toDomId(pred);
      const outEdge = graphEdges.find(e => e.fromNode === predDom && e.toNode !== domId);
      if (outEdge) {
        graphEdges = graphEdges.filter(e => e.id !== outEdge.id);
        if (!graphEdges.some(e => e.fromNode === predDom && e.toNode === domId)) {
          graphEdges.push({ id: `e_${Date.now()}_${type}_in`, fromNode: predDom, fromPin: 'pin-out', toNode: domId, toPin: 'pin-in' });
        }
        if (!graphEdges.some(e => e.fromNode === domId && e.toNode === outEdge.toNode)) {
          graphEdges.push({ id: `e_${Date.now()}_${type}_out`, fromNode: domId, fromPin: 'pin-out', toNode: outEdge.toNode, toPin: outEdge.toPin });
        }
      } else {
        if (!graphEdges.some(e => e.fromNode === predDom && e.toNode === domId)) {
          graphEdges.push({ id: `e_${Date.now()}_${type}_in`, fromNode: predDom, fromPin: 'pin-out', toNode: domId, toPin: 'pin-in' });
        }
        if (succ) {
          const succDom = toDomId(succ);
          if (!graphEdges.some(e => e.fromNode === domId && e.toNode === succDom)) {
            graphEdges.push({
              id: `e_${Date.now()}_${type}_out`,
              fromNode: domId,
              fromPin: 'pin-out',
              toNode: succDom,
              toPin: succ === 'anc_filter' ? 'pin-in-main' : 'pin-in'
            });
          }
        }
      }
    }
    updateNodeCardStats(type, nodeStates[type]);
  }

  updateContainerLayout();
  renderDropupMenu();
  setTimeout(drawWires, 20);
  if (window.phase2Bridge) window.phase2Bridge.syncGraphEdges(graphEdges, null);
}

function removeNode(type) {
  if (type === 'input' || type === 'output') return;
  activeNodes.delete(type);
  const domId = type === 'anc_input' ? 'node-anc-input' : (type === 'anc_filter' ? 'node-anc-filter' : `node-${type}`);
  const el = document.getElementById(domId);
  if (el) el.classList.add('is-hidden');

  let bridgeFrom = null;
  let bridgeTo = null;
  if (type !== 'anc_input' && type !== 'anc_filter') {
    const incoming = graphEdges.filter(e => e.toNode === domId);
    const outgoing = graphEdges.filter(e => e.fromNode === domId);
    if (incoming.length === 1 && outgoing.length === 1) {
      bridgeFrom = incoming[0];
      bridgeTo = outgoing[0];
    }
  }

  // Remove edges connected to this node
  graphEdges = graphEdges.filter(e => e.fromNode !== domId && e.toNode !== domId);

  if (bridgeFrom && bridgeTo) {
    const fromType = window.phase2Bridge ? window.phase2Bridge._fromDomNodeId(bridgeFrom.fromNode) : bridgeFrom.fromNode.replace(/^node-/, '');
    const toType = window.phase2Bridge ? window.phase2Bridge._fromDomNodeId(bridgeTo.toNode) : bridgeTo.toNode.replace(/^node-/, '');
    if (
      isNodeActive(fromType) &&
      isNodeActive(toType) &&
      !graphEdges.some(e => e.fromNode === bridgeFrom.fromNode && e.toNode === bridgeTo.toNode)
    ) {
      graphEdges.push({
        id: `e_${Date.now()}_${type}_br`,
        fromNode: bridgeFrom.fromNode,
        fromPin: bridgeFrom.fromPin || 'pin-out',
        toNode: bridgeTo.toNode,
        toPin: bridgeTo.toPin || 'pin-in'
      });
    }
  }

  // If anc_input is removed, anc_filter must also be removed
  if (type === 'anc_input' && isNodeActive('anc_filter')) {
    activeNodes.delete('anc_filter');
    const filterEl = document.getElementById('node-anc-filter');
    if (filterEl) filterEl.classList.add('is-hidden');
    graphEdges = graphEdges.filter(e => e.fromNode !== 'node-anc-filter' && e.toNode !== 'node-anc-filter');
    // Bridge input directly to first downstream node
    const bridgeTarget = isNodeActive('aec') ? 'node-aec' : (isNodeActive('gate') ? 'node-gate' : 'node-output');
    if (isNodeActive('input') && !graphEdges.some(e => e.fromNode === 'node-input')) {
      graphEdges.push({ id: `e_${Date.now()}_br`, fromNode: 'node-input', fromPin: 'pin-out', toNode: bridgeTarget, toPin: 'pin-in' });
    }
  }

  updateContainerLayout();
  renderDropupMenu();
  setTimeout(drawWires, 20);
  if (window.phase2Bridge) window.phase2Bridge.syncGraphEdges(graphEdges, null);
}

function toggleNode(type) {
  if (window.phase2Bridge && window.phase2Bridge.isNodeLocked(type)) {
    window.phase2Bridge.showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
    return;
  }
  if (isNodeActive(type)) {
    removeNode(type);
  } else {
    addNode(type);
  }
}

function toggleAddNodeDropup(event) {
  if (event) event.stopPropagation();
  const dropup = document.getElementById('node-dropup-menu');
  const btn = document.getElementById('btn-add-node');
  if (!dropup) return;

  const isOpen = dropup.classList.contains('open');
  if (isOpen) {
    dropup.classList.remove('open');
    if (btn) btn.classList.remove('open');
  } else {
    renderDropupMenu();
    dropup.classList.add('open');
    if (btn) btn.classList.add('open');
  }
}

function closeAddNodeDropup() {
  const dropup = document.getElementById('node-dropup-menu');
  const btn = document.getElementById('btn-add-node');
  if (dropup) dropup.classList.remove('open');
  if (btn) btn.classList.remove('open');
}

function isInputPin(pin) {
  return pin.classList.contains('pin-in') || pin.classList.contains('pin-in-main') || pin.classList.contains('pin-in-anc');
}

function getPinClass(pin) {
  if (pin.classList.contains('pin-in-main')) return 'pin-in-main';
  if (pin.classList.contains('pin-in-anc')) return 'pin-in-anc';
  return 'pin-in';
}

function clearPinTargetHighlights() {
  document.querySelectorAll('.pin-target-hover').forEach(p => p.classList.remove('pin-target-hover'));
}

let activeWireDrag = null;
let activeConnectingPin = null;
let tempWireCoord = null;

function enterClickConnect(fromNode, fromPin, pinEl, startX, startY, isAnc) {
  cancelClickConnect();
  activeConnectingPin = { fromNode, fromPin, pinEl, startX, startY, isAnc };
  pinEl.classList.add('pin-active');
  window.addEventListener('pointermove', onClickConnectMove);
}

function onClickConnectMove(e) {
  if (!activeConnectingPin) return;
  const svg = document.getElementById('wires-svg');
  if (!svg) return;
  const svgRect = svg.getBoundingClientRect();
  const curX = e.clientX - svgRect.left;
  const curY = e.clientY - svgRect.top;

  const pEl = activeConnectingPin.pinEl;
  const fromSide = pEl.classList.contains('pin-dock-bottom') ? DockSide.BOTTOM :
    (pEl.classList.contains('pin-dock-top') ? DockSide.TOP :
      (pEl.classList.contains('pin-dock-left') ? DockSide.LEFT : DockSide.RIGHT));
  const pRect = pEl.getBoundingClientRect();

  tempWireCoord = {
    x1: pRect.left + pRect.width / 2 - svgRect.left,
    y1: pRect.top + pRect.height / 2 - svgRect.top,
    x2: curX,
    y2: curY,
    fromSide,
    isAnc: activeConnectingPin.isAnc
  };
  drawWires();

  clearPinTargetHighlights();
  const hoveredEl = document.elementFromPoint(e.clientX, e.clientY);
  if (hoveredEl) {
    const targetPin = hoveredEl.closest('.pin');
    if (targetPin && isInputPin(targetPin)) {
      const targetNode = targetPin.closest('.audio-node');
      if (targetNode && targetNode.id !== activeConnectingPin.fromNode) {
        targetPin.classList.add('pin-target-hover');
      }
    }
  }
}

function cancelClickConnect() {
  if (activeConnectingPin && activeConnectingPin.pinEl) {
    activeConnectingPin.pinEl.classList.remove('pin-active');
  }
  clearPinTargetHighlights();
  activeConnectingPin = null;
  tempWireCoord = null;
  window.removeEventListener('pointermove', onClickConnectMove);
  drawWires();
}

function initPinWiring() {
  const container = document.getElementById('nodes-container');
  if (!container) return;

  container.addEventListener('pointerdown', (e) => {
    const pin = e.target.closest('.pin');
    if (!pin) return;
    e.stopPropagation();

    const nodeEl = pin.closest('.audio-node');
    if (!nodeEl) return;
    const nodeId = nodeEl.id;
    if (window.phase2Bridge && window.phase2Bridge.isNodeLocked(window.phase2Bridge._fromDomNodeId(nodeId))) {
      window.phase2Bridge.showToast('Cannot wire locked node in Implemented-Only Test Env.', 'error');
      return;
    }

    if (pin.classList.contains('pin-out')) {
      const isAnc = (nodeId === 'node-anc-input');
      const svg = document.getElementById('wires-svg');
      if (!svg) return;
      const svgRect = svg.getBoundingClientRect();
      const pRect = pin.getBoundingClientRect();

      const startX = pRect.left + pRect.width / 2 - svgRect.left;
      const startY = pRect.top + pRect.height / 2 - svgRect.top;

      activeWireDrag = {
        fromNode: nodeId,
        fromPin: 'pin-out',
        pinEl: pin,
        startX,
        startY,
        isAnc,
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        hasMoved: false
      };

      pin.classList.add('pin-active');

      const onPointerMove = (ev) => {
        if (!activeWireDrag) return;
        const dx = ev.clientX - activeWireDrag.startMouseX;
        const dy = ev.clientY - activeWireDrag.startMouseY;
        if (!activeWireDrag.hasMoved && Math.hypot(dx, dy) > 4) {
          activeWireDrag.hasMoved = true;
        }

        const curX = ev.clientX - svgRect.left;
        const curY = ev.clientY - svgRect.top;

        const pEl = activeWireDrag.pinEl;
        const fromSide = pEl.classList.contains('pin-dock-bottom') ? DockSide.BOTTOM :
          (pEl.classList.contains('pin-dock-top') ? DockSide.TOP :
            (pEl.classList.contains('pin-dock-left') ? DockSide.LEFT : DockSide.RIGHT));
        const pRect = pEl.getBoundingClientRect();

        tempWireCoord = {
          x1: pRect.left + pRect.width / 2 - svgRect.left,
          y1: pRect.top + pRect.height / 2 - svgRect.top,
          x2: curX,
          y2: curY,
          fromSide,
          isAnc: activeWireDrag.isAnc
        };
        drawWires();

        clearPinTargetHighlights();
        const hoveredEl = document.elementFromPoint(ev.clientX, ev.clientY);
        if (hoveredEl) {
          const targetPin = hoveredEl.closest('.pin');
          if (targetPin && isInputPin(targetPin)) {
            const targetNode = targetPin.closest('.audio-node');
            if (targetNode && targetNode.id !== activeWireDrag.fromNode) {
              targetPin.classList.add('pin-target-hover');
            }
          }
        }
      };

      const onPointerUp = (ev) => {
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerup', onPointerUp);
        clearPinTargetHighlights();

        if (!activeWireDrag) return;

        if (activeWireDrag.hasMoved) {
          const droppedEl = document.elementFromPoint(ev.clientX, ev.clientY);
          if (droppedEl) {
            const targetPin = droppedEl.closest('.pin');
            if (targetPin && isInputPin(targetPin)) {
              const targetNode = targetPin.closest('.audio-node');
              if (targetNode && targetNode.id !== activeWireDrag.fromNode) {
                const toPinClass = getPinClass(targetPin);
                connectNodes(activeWireDrag.fromNode, activeWireDrag.fromPin, targetNode.id, toPinClass);
              }
            }
          }
          activeWireDrag.pinEl.classList.remove('pin-active');
          activeWireDrag = null;
          tempWireCoord = null;
          drawWires();
        } else {
          if (activeConnectingPin && activeConnectingPin.pinEl === pin) {
            cancelClickConnect();
          } else {
            enterClickConnect(nodeId, 'pin-out', pin, startX, startY, isAnc);
          }
          activeWireDrag = null;
        }
      };

      window.addEventListener('pointermove', onPointerMove);
      window.addEventListener('pointerup', onPointerUp);
    } else if (isInputPin(pin)) {
      if (activeConnectingPin) {
        const toPinClass = getPinClass(pin);
        if (nodeId !== activeConnectingPin.fromNode) {
          connectNodes(activeConnectingPin.fromNode, activeConnectingPin.fromPin, nodeId, toPinClass);
        }
        cancelClickConnect();
      } else {
        const toPinClass = getPinClass(pin);
        const existing = graphEdges.find(e => e.toNode === nodeId && e.toPin === toPinClass);
        if (existing) {
          removeEdge(existing.id);
        }
      }
    }
  });
}

function renderDropupMenu() {
  const dropup = document.getElementById('node-dropup-menu');
  if (!dropup) return;

  const isLockedFn = (nid) => Boolean(window.phase2Bridge && window.phase2Bridge.isNodeLocked(nid));
  const badgeBtn = (nid, extraDisabled = false) => {
    if (isLockedFn(nid)) {
      return '<button class="dropup-action-btn btn-locked" disabled>🔒 Locked</button>';
    }
    if (extraDisabled) {
      return '<button class="dropup-action-btn btn-locked" disabled>🔒 Locked</button>';
    }
    return `<button class="dropup-action-btn ${isNodeActive(nid) ? 'btn-remove' : 'btn-add'}">${isNodeActive(nid) ? '✓ Active' : '+ Add'}</button>`;
  };
  const lockClass = (nid) => (isLockedFn(nid) ? 'locked-item' : '');

  const hasAncIn = isNodeActive('anc_input') && !isLockedFn('anc_input');
  const hasAncFilter = isNodeActive('anc_filter') && !isLockedFn('anc_filter');
  const ancFilterDisabled = isLockedFn('anc_filter') || !hasAncIn;

  dropup.innerHTML = `
    <div class="dropup-header">
      <div class="dropup-title">Audio Processing Nodes</div>
      <div class="dropup-sub">Click to add or toggle pipeline filters</div>
    </div>

    <!-- Acoustic Noise Cancellation Section -->
    <div class="dropup-section-label">Acoustic Noise Cancellation (Dual-Mic)</div>

    <div class="dropup-item ${lockClass('anc_input')} ${hasAncIn ? 'in-canvas' : ''}" onclick="toggleNode('anc_input')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#f59e0b;">📡</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">
            <span>ANC Mic Input</span>
            <span class="dropup-tag tag-anc">AUX SOURCE</span>
          </div>
          <div class="dropup-item-desc">Secondary room mic facing away from you to capture ambient noise reference.</div>
        </div>
      </div>
      ${badgeBtn('anc_input')}
    </div>

    <div class="dropup-item ${lockClass('anc_filter')} ${ancFilterDisabled ? 'disabled' : ''} ${hasAncFilter ? 'in-canvas' : ''}"
      onclick="${ancFilterDisabled ? "toggleNode('anc_filter')" : "toggleNode('anc_filter')"}">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#38bdf8;">🛡️</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">
            <span>ANC Filter</span>
            <span class="dropup-tag tag-two-in">2-IN · 1-OUT</span>
          </div>
          <div class="dropup-item-desc">
            ${isLockedFn('anc_filter')
      ? '🔒 <em>Not yet implemented (locked in Test Env).</em>'
      : (hasAncIn
        ? 'Subtracts ambient room noise from main vocal stream using adaptive phase alignment.'
        : '🔒 <em>Locked: Requires ANC Mic Input first as reference stream.</em>')}
          </div>
        </div>
      </div>
      ${badgeBtn('anc_filter', !hasAncIn)}
    </div>

    <!-- Echo & Room Cancellation Section -->
    <div class="dropup-section-label">Echo &amp; Room Cancellation (WASAPI Loopback)</div>

    <div class="dropup-item ${lockClass('aec')} ${isNodeActive('aec') && !isLockedFn('aec') ? 'in-canvas' : ''}" onclick="toggleNode('aec')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#14b8a6;">🔁</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">
            <span>Echo Cancellation</span>
            <span class="dropup-tag tag-two-in">1-IN · 1-OUT · LOOPBACK</span>
          </div>
          <div class="dropup-item-desc">Cancels desktop speaker feedback via Windows WASAPI loopback and optionally suppresses untreated room reverb.</div>
        </div>
      </div>
      ${badgeBtn('aec')}
    </div>

    <!-- Standard Vocal Chain Section -->
    <div class="dropup-section-label">Vocal Processing Chain</div>

    <div class="dropup-item ${lockClass('gate')} ${isNodeActive('gate') ? 'in-canvas' : ''}" onclick="toggleNode('gate')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#a78bfa;">⚡</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">Noise Gate</div>
          <div class="dropup-item-desc">Mutes low room floor and breathing between spoken phrases.</div>
        </div>
      </div>
      ${badgeBtn('gate')}
    </div>

    <div class="dropup-item ${lockClass('denoise')} ${isNodeActive('denoise') ? 'in-canvas' : ''}" onclick="toggleNode('denoise')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#4ade80;">🧠</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">AI Denoise</div>
          <div class="dropup-item-desc">DeepFilterNet / RNNoise deep learning noise suppression.</div>
        </div>
      </div>
      ${badgeBtn('denoise')}
    </div>

    <div class="dropup-item ${lockClass('hpf')} ${isNodeActive('hpf') ? 'in-canvas' : ''}" onclick="toggleNode('hpf')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#38bdf8;">〰️</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">High-Pass Filter</div>
          <div class="dropup-item-desc">Removes desk bumps, AC sub-bass rumble, and mic boom.</div>
        </div>
      </div>
      ${badgeBtn('hpf')}
    </div>

    <div class="dropup-item ${lockClass('comp')} ${isNodeActive('comp') ? 'in-canvas' : ''}" onclick="toggleNode('comp')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#fb923c;">🎙️</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">Vocal Compressor</div>
          <div class="dropup-item-desc">Normalizes vocal volume: boosts whispers and caps screams.</div>
        </div>
      </div>
      ${badgeBtn('comp')}
    </div>

    <div class="dropup-item ${lockClass('eq')} ${isNodeActive('eq') ? 'in-canvas' : ''}" onclick="toggleNode('eq')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#818cf8;">📊</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">Graphic EQ & RTA</div>
          <div class="dropup-item-desc">Custom band parametric equalizer with live spectrum analyzer.</div>
        </div>
      </div>
      ${badgeBtn('eq')}
    </div>

    <div class="dropup-item ${lockClass('limiter')} ${isNodeActive('limiter') ? 'in-canvas' : ''}" onclick="toggleNode('limiter')">
      <div class="dropup-item-left">
        <span class="dropup-icon" style="color:#f87171;">🛡️</span>
        <div class="dropup-item-info">
          <div class="dropup-item-name">Peak Limiter</div>
          <div class="dropup-item-desc">Zero-overshoot brickwall ceiling to prevent clipping and screaming distortion.</div>
        </div>
      </div>
      ${badgeBtn('limiter')}
    </div>

    <!-- Canvas Tools Section -->
    <div class="dropup-section-label" style="margin-top:10px;">Canvas & Graph Tools</div>
    <div style="display:flex; gap:8px; margin-top:4px;">
      <button class="dropup-tool-btn" onclick="autoArrangeNodes()">📐 Auto-Arrange</button>
      <button class="dropup-tool-btn" onclick="resetDefaultWiring()">🔄 Reset Wires</button>
    </div>
  `;
}

/* =========================================================================
 * Adaptive Multi-Edge Pin Docking & Cable Routing System
 * ========================================================================= */
const DockSide = Object.freeze({
  LEFT: 'left',
  RIGHT: 'right',
  TOP: 'top',
  BOTTOM: 'bottom'
});

const PinShape = Object.freeze({
  SQUARE: 'square', // Input pins
  CIRCLE: 'circle'  // Output pins
});

const PIN_SIZE_CIRCLE = 12;
const PIN_SIZE_SQUARE = 10;
const VERTICAL_DISPLACEMENT_THRESHOLD = 90;
const VERTICAL_RATIO_WEIGHT = 0.38;
const MIN_CABLE_TENSION = 15;
const MAX_CABLE_TENSION = 120;
const TENSION_DISTANCE_FACTOR = 0.40;

/**
 * Determines dynamic docking sides for a connected edge between two nodes.
 * - Largely vertically displaced nodes (|dy| >= 90 and |dy| >= |dx| * 0.38)
 *   dock to the closer vertical edge (BOTTOM -> TOP or TOP -> BOTTOM).
 * - Forward horizontal nodes dock RIGHT -> LEFT.
 * - Reverse horizontal nodes swap sides cleanly: LEFT -> RIGHT.
 */
function resolveEdgeDockSides(fromNodeEl, toNodeEl) {
  if (!fromNodeEl || !toNodeEl) return { fromSide: DockSide.RIGHT, toSide: DockSide.LEFT };

  const r1 = fromNodeEl.getBoundingClientRect();
  const r2 = toNodeEl.getBoundingClientRect();

  const cx1 = r1.left + r1.width / 2;
  const cy1 = r1.top + r1.height / 2;
  const cx2 = r2.left + r2.width / 2;
  const cy2 = r2.top + r2.height / 2;

  const dx = cx2 - cx1;
  const dy = cy2 - cy1;

  const isVertical = (Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD) && (Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT);

  if (isVertical) {
    if (dy > 0) {
      return { fromSide: DockSide.BOTTOM, toSide: DockSide.TOP };
    } else {
      return { fromSide: DockSide.TOP, toSide: DockSide.BOTTOM };
    }
  } else {
    if (dx >= 0) {
      return { fromSide: DockSide.RIGHT, toSide: DockSide.LEFT };
    } else {
      // Swapped reverse horizontal
      return { fromSide: DockSide.LEFT, toSide: DockSide.RIGHT };
    }
  }
}

/**
 * Updates DOM docking classes (pin-dock-left/right/top/bottom) and shape classes
 * (pin-shape-square for inputs, pin-shape-circle for outputs) for all node pins.
 * When multiple pins dock to the same card edge, distributes them cleanly into
 * separated slots (e.g. 28% and 72%) to prevent overlap and stacking.
 */
function updateAdaptivePinDocks() {
  const container = document.getElementById('nodes-container');
  if (!container) return;

  const allPins = container.querySelectorAll('.pin');
  allPins.forEach(pin => {
    if (isInputPin(pin)) {
      pin.classList.add('pin-shape-square');
      pin.classList.remove('pin-shape-circle');
    } else {
      pin.classList.add('pin-shape-circle');
      pin.classList.remove('pin-shape-square');
    }
  });

  const pinDockMap = new Map();

  for (const edge of graphEdges) {
    const fromNode = document.getElementById(edge.fromNode);
    const toNode = document.getElementById(edge.toNode);
    if (!fromNode || !toNode) continue;
    if (fromNode.classList.contains('is-hidden') || toNode.classList.contains('is-hidden')) continue;

    const fromPin = fromNode.querySelector(`.${edge.fromPin}`);
    const toPin = toNode.querySelector(`.${edge.toPin}`);
    if (!fromPin || !toPin) continue;

    const { fromSide, toSide } = resolveEdgeDockSides(fromNode, toNode);
    pinDockMap.set(fromPin, fromSide);
    pinDockMap.set(toPin, toSide);
  }

  // Iterate over each audio node and cleanly distribute co-edge pins
  const allNodes = container.querySelectorAll('.audio-node');
  allNodes.forEach(nodeEl => {
    const nodePins = Array.from(nodeEl.querySelectorAll('.pin'));
    if (nodePins.length === 0) return;

    const sideGroups = {
      [DockSide.LEFT]: [],
      [DockSide.RIGHT]: [],
      [DockSide.TOP]: [],
      [DockSide.BOTTOM]: []
    };

    nodePins.forEach(pin => {
      const dockSide = pinDockMap.get(pin) || (isInputPin(pin) ? DockSide.LEFT : DockSide.RIGHT);
      sideGroups[dockSide].push(pin);
    });

    for (const [side, pins] of Object.entries(sideGroups)) {
      if (pins.length === 0) continue;

      // Deterministic priority order: main in (0), anc in (1), general in (0), output (2)
      pins.sort((a, b) => {
        const pA = a.classList.contains('pin-in-main') ? 0 : (a.classList.contains('pin-in-anc') ? 1 : (isInputPin(a) ? 0 : 2));
        const pB = b.classList.contains('pin-in-main') ? 0 : (b.classList.contains('pin-in-anc') ? 1 : (isInputPin(b) ? 0 : 2));
        return pA - pB;
      });

      let slots = [50];
      if (pins.length === 2) {
        slots = [28, 72];
      } else if (pins.length === 3) {
        slots = [22, 50, 78];
      } else if (pins.length > 3) {
        slots = pins.map((_, i) => Math.round(((i + 1) / (pins.length + 1)) * 100));
      }

      pins.forEach((pin, idx) => {
        pin.classList.remove('pin-dock-left', 'pin-dock-right', 'pin-dock-top', 'pin-dock-bottom');
        pin.classList.add(`pin-dock-${side}`);

        const pct = slots[idx];
        pin.style.left = '';
        pin.style.right = '';
        pin.style.top = '';
        pin.style.bottom = '';
        pin.style.transform = '';

        if (side === DockSide.LEFT) {
          pin.style.left = '-6px';
          pin.style.top = `${pct}%`;
          pin.style.transform = 'translateY(-50%)';
        } else if (side === DockSide.RIGHT) {
          pin.style.right = '-6px';
          pin.style.top = `${pct}%`;
          pin.style.transform = 'translateY(-50%)';
        } else if (side === DockSide.TOP) {
          pin.style.top = '-6px';
          pin.style.left = `${pct}%`;
          pin.style.transform = 'translateX(-50%)';
        } else if (side === DockSide.BOTTOM) {
          pin.style.bottom = '-6px';
          pin.style.left = `${pct}%`;
          pin.style.transform = 'translateX(-50%)';
        }
      });
    }
  });
}

/**
 * Computes a smooth, natural cubic Bezier path between two pin sockets given their docking sides.
 */
function computeAdaptiveWireBezier(x1, y1, side1, x2, y2, side2) {
  const dist = Math.hypot(x2 - x1, y2 - y1);
  let tension = Math.min(Math.max(dist * TENSION_DISTANCE_FACTOR, MIN_CABLE_TENSION), MAX_CABLE_TENSION);

  // For horizontal adjacent connections, scale tension to gap so control points never overshoot
  if (side1 === DockSide.RIGHT && side2 === DockSide.LEFT && x2 >= x1) {
    tension = Math.min(tension, (x2 - x1) * 0.45);
  } else if (side1 === DockSide.LEFT && side2 === DockSide.RIGHT && x1 >= x2) {
    tension = Math.min(tension, (x1 - x2) * 0.45);
  } else if (side1 === DockSide.BOTTOM && side2 === DockSide.TOP && y2 >= y1) {
    tension = Math.min(tension, (y2 - y1) * 0.45);
  } else if (side1 === DockSide.TOP && side2 === DockSide.BOTTOM && y1 >= y2) {
    tension = Math.min(tension, (y1 - y2) * 0.45);
  }

  let cp1x = x1, cp1y = y1;
  let cp2x = x2, cp2y = y2;

  // Tangents according to exit side
  if (side1 === DockSide.RIGHT) cp1x += tension;
  else if (side1 === DockSide.LEFT) cp1x -= tension;
  else if (side1 === DockSide.BOTTOM) cp1y += tension;
  else if (side1 === DockSide.TOP) cp1y -= tension;

  // Tangents according to entry side
  if (side2 === DockSide.LEFT) cp2x -= tension;
  else if (side2 === DockSide.RIGHT) cp2x += tension;
  else if (side2 === DockSide.TOP) cp2y -= tension;
  else if (side2 === DockSide.BOTTOM) cp2y += tension;

  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

function drawWires() {
  const svg = document.getElementById('wires-svg');
  if (!svg) return;
  svg.innerHTML = '';
  const svgRect = svg.getBoundingClientRect();

  // 1. Update dynamic pin dock locations (Square inputs, Circle outputs, edge-adaptive sides)
  updateAdaptivePinDocks();

  // 2. Draw confirmed edges
  for (const edge of graphEdges) {
    const fromNode = document.getElementById(edge.fromNode);
    const toNode = document.getElementById(edge.toNode);
    if (!fromNode || !toNode) continue;
    if (fromNode.classList.contains('is-hidden') || toNode.classList.contains('is-hidden')) continue;

    const fromPin = fromNode.querySelector(`.${edge.fromPin}`);
    const toPin = toNode.querySelector(`.${edge.toPin}`);
    if (!fromPin || !toPin) continue;

    const fromRect = fromPin.getBoundingClientRect();
    const toRect = toPin.getBoundingClientRect();

    const x1 = fromRect.left + fromRect.width / 2 - svgRect.left;
    const y1 = fromRect.top + fromRect.height / 2 - svgRect.top;
    const x2 = toRect.left + toRect.width / 2 - svgRect.left;
    const y2 = toRect.top + toRect.height / 2 - svgRect.top;

    const { fromSide, toSide } = resolveEdgeDockSides(fromNode, toNode);
    const pathData = computeAdaptiveWireBezier(x1, y1, fromSide, x2, y2, toSide);

    const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    g.setAttribute('class', 'wire-group');
    g.setAttribute('title', 'Click wire to disconnect');

    const hitbox = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    hitbox.setAttribute('d', pathData);
    hitbox.setAttribute('class', 'wire-hitbox');
    hitbox.addEventListener('click', (e) => {
      e.stopPropagation();
      removeEdge(edge.id);
    });

    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('d', pathData);
    path.setAttribute('class', edge.isAnc ? 'wire-path wire-anc' : 'wire-path');
    path.addEventListener('click', (e) => {
      e.stopPropagation();
      removeEdge(edge.id);
    });

    g.appendChild(hitbox);
    g.appendChild(path);
    svg.appendChild(g);
  }

  // 3. Draw active temporary connecting wire
  if (tempWireCoord) {
    const { x1, y1, x2, y2, fromSide, isAnc } = tempWireCoord;
    const dx = x2 - x1;
    const dy = y2 - y1;
    let targetSide = DockSide.LEFT;
    if (Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD && Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT) {
      targetSide = dy > 0 ? DockSide.TOP : DockSide.BOTTOM;
    } else {
      targetSide = dx >= 0 ? DockSide.LEFT : DockSide.RIGHT;
    }
    const pathData = computeAdaptiveWireBezier(x1, y1, fromSide || DockSide.RIGHT, x2, y2, targetSide);
    const tempPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    tempPath.setAttribute('d', pathData);
    tempPath.setAttribute('class', isAnc ? 'wire-temp wire-temp-anc' : 'wire-temp');
    svg.appendChild(tempPath);
  }
}

/* =========================================================================
 * 2. User Clarification Popovers (?)
 * ========================================================================= */
let activeHelpPopover = null;

function showHelp(event, key) {
  event.stopPropagation();
  closeHelp();

  const data = paramClarifications[key];
  if (!data) return;

  const btn = event.currentTarget;
  const rect = btn.getBoundingClientRect();

  const popover = document.createElement('div');
  popover.className = 'help-popover';
  popover.innerHTML = `
    <div class="help-popover-header">
      <div class="help-popover-title">💡 ${data.title}</div>
      <button class="help-popover-close" onclick="closeHelp()">✕</button>
    </div>
    <div class="help-popover-desc">${data.desc}</div>
    <div class="help-impact-box">
      <div class="impact-row">
        <span class="impact-tag tag-high">▲ Higher:</span>
        <span>${data.higher}</span>
      </div>
      <div class="impact-row">
        <span class="impact-tag tag-low">▼ Lower:</span>
        <span>${data.lower}</span>
      </div>
    </div>
    <div class="help-suggestions">
      <b>Suggestions:</b> <span class="suggest-val">${data.suggestions}</span>
    </div>
  `;

  document.body.appendChild(popover);
  activeHelpPopover = popover;

  const pWidth = 290;
  let top = rect.bottom + 8;
  let left = rect.left - 20;

  if (left + pWidth > window.innerWidth - 16) {
    left = window.innerWidth - pWidth - 16;
  }
  if (top + 220 > window.innerHeight) {
    top = Math.max(10, rect.top - 220);
  }

  popover.style.top = `${top}px`;
  popover.style.left = `${Math.max(12, left)}px`;
}

function closeHelp() {
  if (activeHelpPopover) {
    activeHelpPopover.remove();
    activeHelpPopover = null;
  }
}

function renderHelpBtn(key) {
  return `<span class="help-btn" onclick="showHelp(event, '${key}')" title="Click for explanation & value suggestions">?</span>`;
}

/* =========================================================================
 * 3. Mode Toggle: Basic vs Advanced inside Node Popup
 * ========================================================================= */
function setNodeConfigMode(mode) {
  closeHelp();
  currentConfigMode = mode;
  if (tempState) tempState.mode = mode;

  const btnBasic = document.getElementById('btn-mode-basic');
  const btnAdv = document.getElementById('btn-mode-adv');
  if (mode === 'adv') {
    btnAdv.classList.add('active');
    btnBasic.classList.remove('active');
  } else {
    btnBasic.classList.add('active');
    btnAdv.classList.remove('active');
  }

  if (currentNodeType && tempState) {
    document.getElementById('popup-node-body').innerHTML = buildControlsHtml(currentNodeType, tempState, mode);
    if (currentNodeType === 'eq') {
      setTimeout(() => {
        initEqCanvasInteraction();
        drawEqCurve(tempState.gains);
      }, 10);
    }
    if (currentNodeType === 'hpf') setTimeout(() => drawHpfCurve(tempState.cutoff), 10);
    if (currentNodeType === 'comp') {
      if (mode === 'basic') setTimeout(() => startCompAnimation(), 10);
      else stopCompAnimation();
    }
    if (currentNodeType === 'limiter') {
      if (mode === 'basic') setTimeout(() => startLimiterAnimation(), 10);
      else stopLimiterAnimation();
    }
    const modalOpen = document.getElementById('node-modal')?.classList.contains('open');
    if (modalOpen && window.phase2Bridge) {
      window.phase2Bridge.scheduleNodePreview(currentNodeType, tempState);
    }
  }
}

function applyAecBasicMacros(stateObj) {
  if (!stateObj || typeof stateObj !== 'object') return false;
  const pct = Math.max(0, Math.min(100, Number(stateObj.aecStrength ?? 75)));
  stateObj.aecStrength = pct;
  if (pct <= 0) {
    stateObj.stepSize = 0.10;
    stateObj.resDepthDb = 0;
    stateObj.dtdSensitivity = 0.45;
  } else {
    const frac = pct / 100.0;
    stateObj.stepSize = Math.round((0.10 + 0.45 * frac) * 10000) / 10000;
    stateObj.resDepthDb = Math.round((22.0 * frac) * 100) / 100;
    stateObj.dtdSensitivity = Math.round((0.45 + 0.30 * frac) * 10000) / 10000;
  }
  return true;
}

function handleAecStrengthInput(rawVal) {
  if (!tempState) return false;
  const pct = Math.max(0, Math.min(100, parseFloat(rawVal) || 0));
  tempState.aecStrength = pct;
  if (currentConfigMode !== 'adv') {
    applyAecBasicMacros(tempState);
  }
  const lbl = document.getElementById('val-aec-strength');
  if (lbl) lbl.innerText = `${pct}%`;
  return true;
}

function applyPopupToggle(key, value, nextMode = null) {
  if (!tempState) return false;
  tempState[key] = value;
  setNodeConfigMode(nextMode || currentConfigMode);
  if (window.phase2Bridge && currentNodeType) {
    window.phase2Bridge.cancelNodePreview();
    window.phase2Bridge.syncNodeParams(currentNodeType, tempState, true);
    if (currentNodeType === 'aec' && key === 'cancelSpeakerLoop') {
      const effectiveOn = Boolean(value) && !(currentConfigMode !== 'adv' && Number(tempState.aecStrength ?? 75) <= 0);
      window.phase2Bridge.syncLoopbackDevice(tempState.refDevice || 'default', effectiveOn);
    }
  }
  return true;
}

/* =========================================================================
 * 4. Node Presets Application
 * ========================================================================= */
function applyNodePreset(presetKey) {
  if (!currentNodeType || !nodePresets[currentNodeType]) return;
  const p = nodePresets[currentNodeType][presetKey];
  if (!p) return;

  tempState._activePreset = presetKey;

  if (currentNodeType === 'eq' && p.values.gains) {
    const curCount = tempState.bandCount || 10;
    if (curCount === 10) {
      tempState.gains = JSON.parse(JSON.stringify(p.values.gains));
      tempState.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
    } else {
      const refFreqs = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      const curFreqs = tempState.frequencies || generateLogFrequencies(curCount);
      const newGains = [];
      for (let i = 0; i < curCount; i++) {
        const f = curFreqs[i];
        let g = 0;
        if (f <= refFreqs[0]) g = p.values.gains[0];
        else if (f >= refFreqs[refFreqs.length - 1]) g = p.values.gains[refFreqs.length - 1];
        else {
          for (let j = 0; j < refFreqs.length - 1; j++) {
            if (f >= refFreqs[j] && f <= refFreqs[j + 1]) {
              const t = (Math.log10(f) - Math.log10(refFreqs[j])) / (Math.log10(refFreqs[j + 1]) - Math.log10(refFreqs[j]));
              g = p.values.gains[j] + t * (p.values.gains[j + 1] - p.values.gains[j]);
              break;
            }
          }
        }
        newGains.push(Math.round(g * 10) / 10);
      }
      tempState.gains = newGains;
    }
  } else {
    // Merge preset values into active temporary working state
    Object.assign(tempState, JSON.parse(JSON.stringify(p.values)));
  }

  // Re-render controls live
  document.getElementById('popup-node-body').innerHTML = buildControlsHtml(currentNodeType, tempState, currentConfigMode);
  if (currentNodeType === 'eq') setTimeout(() => drawEqCurve(tempState.gains), 10);
  if (currentNodeType === 'hpf') setTimeout(() => drawHpfCurve(tempState.cutoff), 10);
  if (currentNodeType === 'comp' && currentConfigMode === 'basic') setTimeout(() => startCompAnimation(), 10);
  if (currentNodeType === 'limiter' && currentConfigMode === 'basic') setTimeout(() => startLimiterAnimation(), 10);
  if (window.phase2Bridge && currentNodeType && tempState) {
    window.phase2Bridge.scheduleNodePreview(currentNodeType, tempState);
  }
}

function renderNodePresetBar(type) {
  const dict = nodePresets[type];
  if (!dict) return '';

  const activePreset = tempState && tempState._activePreset;
  const options = Object.keys(dict).map(k => `
    <option value="${k}" ${activePreset === k ? 'selected' : ''}>${dict[k].label}</option>
  `).join('');

  return `
    <div class="node-preset-bar">
      <span class="preset-bar-label">📋 Preset:</span>
      <select class="preset-select" onchange="applyNodePreset(this.value)">
        <option value="" disabled ${!activePreset ? 'selected' : ''}>Select preset (e.g. Mic Distance / Room Acoustics)...</option>
        ${options}
      </select>
    </div>`;
}

/* =========================================================================
 * 5. Centered Node Settings Popup (Snapshot, Apply, Cancel)
 * ========================================================================= */
function openNodePopup(type) {
  if (justDraggedNode) return;
  if (activeConnectingPin) return;
  if (window.phase2Bridge && window.phase2Bridge.isNodeLocked(type)) {
    window.phase2Bridge.showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
    return;
  }

  // Shift-Click on ANY unlocked node toggles general monitor selection without opening modal
  if (window.event && window.event.shiftKey && window.phase2Bridge) {
    window.phase2Bridge.toggleGeneralMonitorNode(type);
    return;
  }

  closeHelp();
  currentNodeType = type;
  activeSnapshot = JSON.parse(JSON.stringify(nodeStates[type]));
  tempState = JSON.parse(JSON.stringify(nodeStates[type]));

  // Specific node remembers its own mode; falls back to global setting
  currentConfigMode = nodeStates[type].mode || globalState.appMode;
  tempState.mode = currentConfigMode;

  document.querySelectorAll('.audio-node').forEach(n => n.classList.remove('selected'));
  const domId = type === 'anc_input' ? 'node-anc-input' : (type === 'anc_filter' ? 'node-anc-filter' : `node-${type}`);
  const nodeEl = document.getElementById(domId);
  if (nodeEl) nodeEl.classList.add('selected');

  const nodeName = nodeEl ? nodeEl.getAttribute('data-name') : type;
  if (window.phase2Bridge) {
    window.phase2Bridge.enterPopupAudition(type);
  } else {
    const auditionPill = document.getElementById('audition-status');
    if (auditionPill) {
      if (type === 'output') auditionPill.innerHTML = 'Monitoring: <span>Master Output</span>';
      else if (type === 'input') auditionPill.innerHTML = 'Monitoring: <span>Mic Input</span>';
      else auditionPill.innerHTML = `Monitoring: <span>Solo (Mic Input → ${nodeName})</span>`;
    }
  }

  document.getElementById('popup-node-title').textContent = `${nodeName} Settings`;
  updateBypassBtn(tempState.bypassed);

  setNodeConfigMode(currentConfigMode);

  const win = document.getElementById('node-modal-window');
  if (type === 'eq') {
    win.classList.add('modal-window-wide');
    setTimeout(() => {
      startEqRtaAnimation();
      initEqCanvasInteraction();
    }, 30);
  } else {
    win.classList.remove('modal-window-wide');
    stopEqRtaAnimation();
    if (type === 'comp' && currentConfigMode === 'basic') setTimeout(() => startCompAnimation(), 30);
    if (type === 'limiter' && currentConfigMode === 'basic') setTimeout(() => startLimiterAnimation(), 30);
  }

  document.getElementById('node-modal').classList.add('open');
}

function updateBypassBtn(isBypassed) {
  const btn = document.getElementById('popup-bypass-btn');
  if (isBypassed) {
    btn.textContent = 'Bypassed (Off)';
    btn.classList.add('bypassed');
  } else {
    btn.textContent = 'Active (In)';
    btn.classList.remove('bypassed');
  }
}

function togglePopupBypass() {
  if (!tempState) return;
  tempState.bypassed = !tempState.bypassed;
  updateBypassBtn(tempState.bypassed);
  if (window.phase2Bridge && currentNodeType) {
    window.phase2Bridge.scheduleNodePreview(currentNodeType, tempState);
  }
}

function applyNodePopup() {
  closeHelp();
  if (!currentNodeType || !tempState) return;
  if (window.phase2Bridge) window.phase2Bridge.cancelNodePreview();

  nodeStates[currentNodeType] = JSON.parse(JSON.stringify(tempState));

  const domId = currentNodeType === 'anc_input' ? 'node-anc-input' : (currentNodeType === 'anc_filter' ? 'node-anc-filter' : `node-${currentNodeType}`);
  const nodeEl = document.getElementById(domId);
  if (nodeEl) {
    if (tempState.bypassed) nodeEl.classList.add('bypassed');
    else nodeEl.classList.remove('bypassed');
    updateNodeCardStats(currentNodeType, tempState);
  }

  globalState.activeOverarching = 'custom';
  updateTopBarPresetDisplay();

  if (window.phase2Bridge) {
    window.phase2Bridge.syncNodeParams(currentNodeType, tempState, false);
    if (currentNodeType === 'input' && typeof tempState.dev === 'string' && tempState.dev) {
      globalState.mic = tempState.dev;
      const micEl = document.getElementById('cfg-mic');
      let devIdx = null;
      if (micEl) {
        for (let i = 0; i < micEl.options.length; i++) {
          if (micEl.options[i].value === tempState.dev) {
            micEl.selectedIndex = i;
            const rawIdx = micEl.options[i].getAttribute('data-device-index');
            if (rawIdx !== null && !Number.isNaN(parseInt(rawIdx, 10))) {
              devIdx = parseInt(rawIdx, 10);
            }
            break;
          }
        }
      }
      window.phase2Bridge.syncGlobalSettings({
        active_overarching: 'custom',
        mic: tempState.dev,
        input_device_index: devIdx,
        silent: true
      });
    } else {
      window.phase2Bridge.syncGlobalSettings({ active_overarching: 'custom', silent: true });
    }
  }
  closeNodeModal();
}

function cancelNodePopup() {
  closeHelp();
  if (window.phase2Bridge) {
    window.phase2Bridge.cancelNodePreview();
    if (currentNodeType && activeSnapshot) {
      window.phase2Bridge.syncNodeParams(currentNodeType, activeSnapshot, true);
      if (currentNodeType === 'input' && tempState && activeSnapshot.dev && activeSnapshot.dev !== tempState.dev) {
        globalState.mic = activeSnapshot.dev;
        const micEl = document.getElementById('cfg-mic');
        let devIdx = null;
        if (micEl) {
          for (let i = 0; i < micEl.options.length; i++) {
            if (micEl.options[i].value === activeSnapshot.dev) {
              micEl.selectedIndex = i;
              const rawIdx = micEl.options[i].getAttribute('data-device-index');
              if (rawIdx !== null && !Number.isNaN(parseInt(rawIdx, 10))) {
                devIdx = parseInt(rawIdx, 10);
              }
              break;
            }
          }
        }
        updateNodeCardStats('input', activeSnapshot);
        window.phase2Bridge.syncGlobalSettings({
          mic: activeSnapshot.dev,
          input_device_index: devIdx,
          silent: true
        });
      }
    }
  }
  tempState = null;
  activeSnapshot = null;
  closeNodeModal();
}

function closeNodeModal() {
  stopEqRtaAnimation();
  stopCompAnimation();
  stopLimiterAnimation();
  if (window.aecBurstPlayer && window.aecBurstPlayer.isPlaying()) {
    window.aecBurstPlayer.stop();
  }
  document.getElementById('node-modal').classList.remove('open');
  document.querySelectorAll('.audio-node').forEach(n => n.classList.remove('selected'));
  currentNodeType = null;
  if (window.phase2Bridge) {
    window.phase2Bridge.restoreGeneralMonitor();
  } else {
    const auditionPill = document.getElementById('audition-status');
    if (auditionPill) auditionPill.innerHTML = 'Monitoring: <span>Master Output</span>';
  }
}

/* =========================================================================
 * 6. Update Node Face Stats on Canvas when OK is Clicked
 * ========================================================================= */
function updateNodeCardStats(type, s) {
  if (!s && typeof nodeStates !== 'undefined') s = nodeStates[type];
  if (!s) return;
  if (type === 'input') {
    document.getElementById('stat-input-trim').textContent = `${s.trim > 0 ? '+' : ''}${s.trim.toFixed(1)} dB`;
    const devLabel = document.getElementById('stat-input-dev');
    if (devLabel && typeof s.dev === 'string' && s.dev.trim()) {
      const parts = s.dev.trim().split(' ');
      devLabel.textContent = parts.slice(0, 2).join(' ');
    }
  } else if (type === 'aec') {
    const badgeEl = document.getElementById('stat-aec-badge');
    const modeEl = document.getElementById('stat-aec-mode');
    const loopOn = s.cancelSpeakerLoop !== false;
    const revOn = Boolean(s.dereverbEnabled);
    if (badgeEl) {
      if (loopOn && revOn) badgeEl.textContent = 'AEC+REV';
      else if (loopOn) badgeEl.textContent = 'AEC';
      else if (revOn) badgeEl.textContent = 'DEREV';
      else badgeEl.textContent = 'IDLE';
    }
    if (modeEl) {
      if (loopOn && revOn) modeEl.textContent = 'Loop + Room';
      else if (loopOn) modeEl.textContent = 'Speaker Loop';
      else if (revOn) modeEl.textContent = 'Dereverb Only';
      else modeEl.textContent = 'Standby';
    }
  } else if (type === 'anc_input') {
    const devEl = document.getElementById('stat-ancin-dev');
    const delayEl = document.getElementById('stat-ancin-delay');
    const trimEl = document.getElementById('stat-ancin-trim');
    if (devEl) devEl.textContent = s.dev.split(' ')[0] + ' ' + (s.dev.split(' ')[1] || '');
    if (delayEl) delayEl.textContent = `${s.delayComp.toFixed(1)} ms (~${Math.round(s.delayComp * 34.3)}cm)`;
    if (trimEl) trimEl.textContent = `${s.trim > 0 ? '+' : ''}${s.trim.toFixed(1)} dB`;
  } else if (type === 'anc_filter') {
    const depthEl = document.getElementById('stat-anc-depth');
    const matchEl = document.getElementById('stat-anc-match');
    if (depthEl) depthEl.textContent = `${s.depthDb.toFixed(1)} dB`;
    if (matchEl) matchEl.textContent = `${Math.round(s.strength * 0.95 + 4)}% Aligned`;
  } else if (type === 'gate') {
    document.getElementById('stat-gate-thresh').textContent = `${s.thresh.toFixed(1)} dB`;
    document.getElementById('stat-gate-rel').textContent = `${s.release} ms`;
    const gateBadgeEl = document.getElementById('stat-gate-badge');
    if (gateBadgeEl) {
      gateBadgeEl.textContent = s.bypassed ? 'BYPASS' : 'ACTIVE';
      gateBadgeEl.classList.toggle('badge-bypassed', Boolean(s.bypassed));
      gateBadgeEl.classList.toggle('badge-active', !s.bypassed);
    }
  } else if (type === 'denoise') {
    const modelEl = document.getElementById('stat-denoise-model');
    const limitEl = document.getElementById('stat-denoise-limit');
    const badgeEl = document.getElementById('stat-denoise-badge');
    const cpuEl = document.getElementById('stat-denoise-cpu');
    const hw = globalState.hardwareTier || 'high';

    if (modelEl) modelEl.textContent = s.model;
    if (limitEl) limitEl.textContent = `${s.limit} dB`;

    if (badgeEl) {
      badgeEl.textContent = s.model;
      badgeEl.className = 'node-badge';
      if (s.model === 'Off') {
        badgeEl.classList.add('badge-bypassed');
      } else if (s.model === 'DeepFilterNet' && hw === 'budget') {
        badgeEl.classList.add('badge-warning');
      } else {
        badgeEl.classList.add('badge-active');
      }
    }

    if (cpuEl) {
      if (s.model === 'Off') {
        cpuEl.textContent = '0% CPU';
        cpuEl.style.color = 'var(--text-dim)';
      } else if (s.model === 'RNNoise') {
        if (hw === 'budget') {
          cpuEl.textContent = '<1% CPU (Light)';
          cpuEl.style.color = '#4ade80';
        } else {
          cpuEl.textContent = '<0.5% CPU';
          cpuEl.style.color = '#4ade80';
        }
      } else if (s.model === 'DeepFilterNet') {
        if (hw === 'budget') {
          cpuEl.textContent = '⚠️ ~14% CPU (Heavy)';
          cpuEl.style.color = '#facc15';
        } else if (hw === 'mid') {
          cpuEl.textContent = '~4% CPU (Balanced)';
          cpuEl.style.color = '#38bdf8';
        } else {
          cpuEl.textContent = '~2% CPU (Optimal)';
          cpuEl.style.color = '#4ade80';
        }
      }
    }
  } else if (type === 'hpf') {
    document.getElementById('stat-hpf-cutoff').textContent = `${s.cutoff} Hz`;
    document.getElementById('stat-hpf-slope').textContent = s.slope;
    document.getElementById('stat-hpf-badge').textContent = `${s.cutoff} Hz`;
  } else if (type === 'comp') {
    document.getElementById('stat-comp-thresh').textContent = `${s.thresh.toFixed(1)} dB`;
    document.getElementById('stat-comp-makeup').textContent = `+${s.makeup.toFixed(1)} dB`;
    document.getElementById('stat-comp-badge').textContent = `${s.ratio.toFixed(1)}:1`;
  } else if (type === 'limiter') {
    document.getElementById('stat-lim-ceil').textContent = `${s.ceiling.toFixed(1)} dBFS`;
    document.getElementById('stat-lim-rel').textContent = `${s.release} ms`;
    const badgeEl = document.getElementById('stat-lim-badge');
    if (badgeEl) badgeEl.textContent = `${s.ceiling.toFixed(1)} dB`;
  } else if (type === 'output') {
    const outGain = typeof s.gain === 'number' ? s.gain : (typeof s.trim === 'number' ? s.trim : 0.0);
    const capTxt = (typeof s.outputCap === 'number' && s.outputCap < 0)
      ? ` · Cap ${s.outputCap.toFixed(1)}`
      : '';
    document.getElementById('stat-out-gain').textContent = `${outGain > 0 ? '+' : ''}${outGain.toFixed(1)} dB${capTxt}`;
  } else if (type === 'eq') {
    const count = s.bandCount || (s.gains ? s.gains.length : 10);
    const badge = document.getElementById('stat-eq-badge');
    const bandsVal = document.getElementById('stat-eq-bands');
    if (badge) badge.textContent = `${count}-BAND`;
    if (bandsVal) bandsVal.textContent = `${count} Bands`;
  }
}

/* =========================================================================
 * 6B. Hardware Tier Environment Simulation (Outside Canvas Testing Harness)
 * ========================================================================= */
function setHardwareTier(tier, skipSync = false) {
  if (!['budget', 'mid', 'high'].includes(tier)) return;
  globalState.hardwareTier = tier;

  // 1. Update Ribbon Buttons (.active)
  const btnBudget = document.getElementById('btn-hw-budget');
  const btnMid = document.getElementById('btn-hw-mid');
  const btnHigh = document.getElementById('btn-hw-high');
  if (btnBudget) btnBudget.classList.toggle('active', tier === 'budget');
  if (btnMid) btnMid.classList.toggle('active', tier === 'mid');
  if (btnHigh) btnHigh.classList.toggle('active', tier === 'high');

  // 2. Update Top Bar Pill
  const pillDot = document.getElementById('top-bar-hw-dot');
  const pillLabel = document.getElementById('top-bar-hw-label');
  if (pillDot) {
    pillDot.className = `hw-dot dot-${tier}`;
  }
  if (pillLabel) {
    if (tier === 'high') pillLabel.textContent = 'PC: High-Tier Rig';
    else if (tier === 'mid') pillLabel.textContent = 'PC: Mid-Tier PC';
    else if (tier === 'budget') pillLabel.textContent = 'PC: Budget PC';
  }

  // 3. Update Audio Node Face Card stats
  updateNodeCardStats('denoise', nodeStates.denoise);

  // 4. If AI Denoise Popup is currently open, re-render controls live
  if (currentNodeType === 'denoise') {
    const popupBody = document.getElementById('popup-node-body');
    if (popupBody) {
      popupBody.innerHTML = buildControlsHtml('denoise', tempState, currentConfigMode);
    }
  }

  if (!skipSync && window.phase2Bridge && !window.phase2Bridge.isHydrating) {
    window.phase2Bridge.syncGlobalSettings({ hardware_tier: tier, silent: true });
  }
}

function cycleHardwareTier() {
  const current = globalState.hardwareTier || 'high';
  const order = ['high', 'budget', 'mid'];
  const nextIdx = (order.indexOf(current) + 1) % order.length;
  setHardwareTier(order[nextIdx]);
}

function handleDenoiseModelChange(newModel) {
  if (!tempState) return;
  tempState.model = newModel;
  delete tempState._activePreset; // User manually customized selection

  // Re-render Denoise controls so engine guidance hint & dropdown reflect instantly
  const popupBody = document.getElementById('popup-node-body');
  if (popupBody) {
    popupBody.innerHTML = buildControlsHtml('denoise', tempState, currentConfigMode);
  }
}

function handleEqFaderInput(index, valStr) {
  if (!tempState || !tempState.gains) return;
  const numVal = parseFloat(valStr);
  tempState.gains[index] = numVal;

  const slider = document.getElementById(`eq-slider-${index}`);
  const badge = document.getElementById(`eq-badge-${index}`);
  const valDisp = document.getElementById(`eq-val-${index}`);
  const lbl = document.getElementById(`eq-lbl-${index}`);

  const isLow = numVal <= -15;
  const isHigh = numVal >= 15;
  const isExtreme = isLow || isHigh;

  if (slider) {
    slider.classList.toggle('is-extreme-low', isLow);
    slider.classList.toggle('is-extreme-high', isHigh);
  }

  if (badge) {
    if (isLow) {
      badge.textContent = 'LP';
      badge.className = 'fader-filter-badge badge-lp';
    } else if (isHigh) {
      badge.textContent = 'HP';
      badge.className = 'fader-filter-badge badge-hp';
    } else {
      badge.textContent = '';
      badge.className = 'fader-filter-badge';
    }
  }

  if (valDisp) {
    if (document.activeElement !== valDisp) {
      valDisp.value = `${numVal > 0 ? '+' : ''}${numVal.toFixed(1)}`;
    }
    valDisp.classList.toggle('val-extreme', isExtreme);
  }

  if (lbl) {
    lbl.classList.toggle('lbl-extreme', isExtreme);
  }

  drawEqCurve(tempState.gains);
}

function onEqValFocus(input) {
  setTimeout(() => input.select(), 10);
}

function onEqValKeydown(e, index, input) {
  if (e.key === 'Enter') {
    input.blur();
  } else if (e.key === 'Escape') {
    const g = tempState.gains[index];
    input.value = `${g > 0 ? '+' : ''}${g.toFixed(1)}`;
    input.blur();
  }
}

function onEqValBlur(index, input) {
  if (!tempState || !tempState.gains) return;
  let raw = input.value.trim().replace(/dB/i, '').replace(/,/g, '.');
  let numVal = parseFloat(raw);

  if (isNaN(numVal)) {
    numVal = tempState.gains[index] || 0;
  }

  // Clamp between -15.0 and +15.0, round to 1 decimal place
  numVal = Math.max(-15, Math.min(15, Math.round(numVal * 10) / 10));

  tempState.gains[index] = numVal;

  const slider = document.getElementById(`eq-slider-${index}`);
  if (slider) {
    slider.value = numVal;
  }

  handleEqFaderInput(index, numVal);
  input.value = `${numVal > 0 ? '+' : ''}${numVal.toFixed(1)}`;
}

// Generate N standard logarithmic frequencies from ~31 Hz to 16 kHz
function generateLogFrequencies(count) {
  const minF = 31.25;
  const maxF = 16000;
  const freqs = [];

  for (let i = 0; i < count; i++) {
    const ratio = count <= 1 ? 0 : i / (count - 1);
    const rawF = minF * Math.pow(maxF / minF, ratio);

    let rounded;
    if (rawF < 100) rounded = Math.round(rawF);
    else if (rawF < 1000) rounded = Math.round(rawF / 5) * 5;
    else if (rawF < 10000) rounded = Math.round(rawF / 50) * 50;
    else rounded = Math.round(rawF / 100) * 100;

    freqs.push(rounded);
  }
  return freqs;
}

// Format Hz nicely (e.g. 31 -> "31", 1000 -> "1k", 1500 -> "1.5k")
function formatHz(hz) {
  if (hz >= 1000) {
    const k = hz / 1000;
    return (k % 1 === 0 ? k.toFixed(0) : k.toFixed(1)) + 'k';
  }
  return Math.round(hz).toString();
}

// Parse string Hz input (e.g. "1.2k", "1200", "80Hz", "16kHz")
function parseHz(str) {
  if (typeof str === 'number') return Math.max(20, Math.min(20000, Math.round(str)));
  str = String(str).trim().toLowerCase();
  let mult = 1;
  if (str.includes('k')) mult = 1000;
  const cleaned = str.replace(/[^\d.]/g, '');
  let val = parseFloat(cleaned) * mult;
  if (isNaN(val) || val <= 0) val = 1000;
  return Math.max(20, Math.min(20000, Math.round(val)));
}

function changeEqBandCount(newCount) {
  if (!tempState) return;
  newCount = Math.max(3, Math.min(32, parseInt(newCount) || 10));

  const oldCount = tempState.gains ? tempState.gains.length : 10;
  const oldGains = tempState.gains || [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
  const oldFreqs = tempState.frequencies || generateLogFrequencies(oldCount);

  const newFreqs = generateLogFrequencies(newCount);
  const newGains = [];

  for (let i = 0; i < newCount; i++) {
    const f = newFreqs[i];
    let interpGain = 0;

    if (f <= oldFreqs[0]) {
      interpGain = oldGains[0];
    } else if (f >= oldFreqs[oldFreqs.length - 1]) {
      interpGain = oldGains[oldFreqs.length - 1];
    } else {
      for (let j = 0; j < oldFreqs.length - 1; j++) {
        if (f >= oldFreqs[j] && f <= oldFreqs[j + 1]) {
          const t = (Math.log10(f) - Math.log10(oldFreqs[j])) / (Math.log10(oldFreqs[j + 1]) - Math.log10(oldFreqs[j]));
          interpGain = oldGains[j] + t * (oldGains[j + 1] - oldGains[j]);
          break;
        }
      }
    }
    newGains.push(Math.round(interpGain * 10) / 10);
  }

  tempState.bandCount = newCount;
  tempState.frequencies = newFreqs;
  tempState.gains = newGains;

  document.getElementById('popup-node-body').innerHTML = buildControlsHtml('eq', tempState, currentConfigMode);
  initEqCanvasInteraction();
  drawEqCurve(tempState.gains);
}

function resetEqFrequenciesToLog() {
  if (!tempState) return;
  const count = tempState.bandCount || (tempState.gains ? tempState.gains.length : 10);
  tempState.frequencies = generateLogFrequencies(count);
  document.getElementById('popup-node-body').innerHTML = buildControlsHtml('eq', tempState, currentConfigMode);
  initEqCanvasInteraction();
  drawEqCurve(tempState.gains);
}

function setEqCurveType(type) {
  if (!tempState) return;
  tempState.curveType = type;
  drawEqCurve(tempState.gains);
}

function toggleEqHorizontalLock() {
  if (!tempState) return;
  tempState.lockHorizontal = (tempState.lockHorizontal === false) ? true : false;
  const isLocked = tempState.lockHorizontal;
  const btn = document.getElementById('btn-eq-lock-freq');
  if (btn) {
    btn.className = `eq-toggle-btn ${isLocked ? 'locked' : 'unlocked'}`;
    btn.innerHTML = isLocked ? '🔒 Lock Freq (↔)' : '🔓 Free Freq (↔)';
    btn.title = isLocked
      ? 'Horizontal frequency dragging is LOCKED (Hz positions protected). Click to unlock horizontal movement.'
      : 'Horizontal frequency dragging is UNLOCKED (free dragging between neighbors). Click to lock.';
  } else {
    document.getElementById('popup-node-body').innerHTML = buildControlsHtml('eq', tempState, currentConfigMode);
    initEqCanvasInteraction();
  }
  drawEqCurve(tempState.gains);
}

function toggleEqVerticalLock() {
  if (!tempState) return;
  tempState.lockVertical = !tempState.lockVertical;
  const isLocked = tempState.lockVertical;
  const btn = document.getElementById('btn-eq-lock-gain');
  if (btn) {
    btn.className = `eq-toggle-btn ${isLocked ? 'locked' : ''}`;
    btn.innerHTML = isLocked ? '🔒 Lock Gain (↕)' : '↕ Gain Free';
    btn.title = isLocked
      ? 'Vertical gain dragging is LOCKED. Click to unlock gain adjustment.'
      : 'Vertical gain dragging is ENABLED. Click to lock gain.';
  } else {
    document.getElementById('popup-node-body').innerHTML = buildControlsHtml('eq', tempState, currentConfigMode);
    initEqCanvasInteraction();
  }
  drawEqCurve(tempState.gains);
}

function onEqFreqFocus(input) {
  setTimeout(() => input.select(), 10);
}

function onEqFreqKeydown(e, index, input) {
  if (e.key === 'Enter') {
    input.blur();
  } else if (e.key === 'Escape') {
    const f = tempState.frequencies[index];
    input.value = formatHz(f);
    input.blur();
  }
}

function onEqFreqBlur(index, input) {
  if (!tempState || !tempState.frequencies) return;
  const parsed = parseHz(input.value);
  const N = tempState.frequencies.length;
  let fMin = index > 0 ? Math.round(tempState.frequencies[index - 1] * 1.05 + 1) : 20;
  let fMax = index < N - 1 ? Math.round(tempState.frequencies[index + 1] * 0.95 - 1) : 20000;
  if (fMin >= fMax) {
    fMin = index > 0 ? tempState.frequencies[index - 1] + 1 : 20;
    fMax = index < N - 1 ? tempState.frequencies[index + 1] - 1 : 20000;
    if (fMin >= fMax) fMin = fMax;
  }
  const clamped = Math.max(fMin, Math.min(fMax, parsed));
  tempState.frequencies[index] = clamped;
  input.value = formatHz(clamped);
  drawEqCurve(tempState.gains);
}

/* =========================================================================
 * Compressor & Limiter Helpers & Animation Routines
 * ========================================================================= */
let compAnimId = null;
let limiterAnimId = null;
let compAnimTime = 0;
let limAnimTime = 0;

function clearPresetDropdownSelection() {
  if (tempState) tempState._activePreset = null;
  const sel = document.querySelector('.preset-select');
  if (sel) sel.value = '';
}

function deriveCompSimpleFromDsp(s) {
  // Legacy states may only carry Advanced DSP params. whisperBoost is an independent
  // upward-compression macro in the backend (it no longer derives from thresh), so it
  // falls back to CompressorConstants.DEFAULT_WHISPER_BOOST_DB.
  if (s.whisperBoost === undefined) {
    s.whisperBoost = CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
  }
  if (s.yellTame === undefined) {
    const ratio = (s.ratio !== undefined) ? s.ratio : CompressorUiConstants.DEFAULT_RATIO;
    s.yellTame = CompressorMacroUiMapper.yellTameFromRatio(ratio);
  }
  if (s.targetVol === undefined) {
    s.targetVol = CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
  }
  return true;
}

function applyCompSimpleMacros(s) {
  // Exact mirror of CompressorMacroMapper.resolve_basic() (src/dsp_nodes/compressor/
  // macro_mapper.py): threshold/ratio/attack come from yellTame (quadratic ratio),
  // makeup from the nominal soft-knee GR at -18 dBFS plus targetVol. whisperBoost only
  // drives the upward-compression engine, never the downward threshold.
  const knee = (s.knee !== undefined) ? s.knee : CompressorUiConstants.DEFAULT_KNEE_DB;
  const release = (s.release !== undefined) ? s.release : CompressorUiConstants.DEFAULT_RELEASE_MS;
  const resolved = CompressorMacroUiMapper.resolveBasic(
    (s.whisperBoost !== undefined) ? s.whisperBoost : CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB,
    (s.yellTame !== undefined) ? s.yellTame : CompressorUiConstants.DEFAULT_YELL_TAME_PCT,
    (s.targetVol !== undefined) ? s.targetVol : CompressorUiConstants.DEFAULT_TARGET_VOL_DB,
    knee,
    release
  );
  s.thresh = resolved.thresh;
  s.ratio = resolved.ratio;
  s.attack = resolved.attack;
  s.makeup = resolved.makeup;
  return true;
}

function handleCompWhisperBoost(val) {
  if (!tempState) return;
  tempState.whisperBoost = parseFloat(val);
  applyCompSimpleMacros(tempState);

  const lbl = document.getElementById('val-comp-wb');
  if (lbl) {
    const tag = tempState.whisperBoost >= 8 ? 'Heavy' : tempState.whisperBoost >= 4 ? 'Moderate' : 'Gentle';
    lbl.textContent = `+${tempState.whisperBoost.toFixed(1)} dB (${tag})`;
  }
  const telemWhisper = document.getElementById('telem-whisper-val');
  if (telemWhisper) telemWhisper.textContent = `+${tempState.whisperBoost.toFixed(1)} dB`;

  clearPresetDropdownSelection();
}

function handleCompYellTame(val) {
  if (!tempState) return;
  tempState.yellTame = parseFloat(val);
  applyCompSimpleMacros(tempState);

  const lbl = document.getElementById('val-comp-yt');
  if (lbl) {
    const tag = tempState.yellTame >= 75 ? 'Iron Clamp' : tempState.yellTame >= 45 ? 'Heavy' : 'Balanced';
    lbl.textContent = `${tempState.ratio.toFixed(1)}:1 (${tag})`;
  }
  const telemScream = document.getElementById('telem-scream-val');
  if (telemScream) telemScream.textContent = `-${(tempState.yellTame * 0.12).toFixed(1)} dB`;

  clearPresetDropdownSelection();
}

function handleCompTargetVol(val) {
  if (!tempState) return;
  tempState.targetVol = parseFloat(val);
  applyCompSimpleMacros(tempState);

  const lbl = document.getElementById('val-comp-tv');
  if (lbl) lbl.textContent = `${tempState.targetVol > 0 ? '+' : ''}${tempState.targetVol.toFixed(1)} dB`;

  const telemTarget = document.getElementById('telem-target-val');
  if (telemTarget) telemTarget.textContent = `${tempState.targetVol > 0 ? '+' : ''}${tempState.targetVol.toFixed(1)} dB`;

  document.querySelectorAll('.target-vol-pill').forEach(btn => {
    btn.classList.toggle('active', parseFloat(btn.dataset.val) === tempState.targetVol);
  });

  clearPresetDropdownSelection();
}

function setCompTargetVolPreset(val) {
  const slider = document.getElementById('slider-comp-tv');
  if (slider) slider.value = val;
  handleCompTargetVol(val);
}

function handleLimiterCeiling(val) {
  if (!tempState) return false;
  tempState.ceiling = parseFloat(val);

  const lbl = document.getElementById('val-lim-ceil');
  if (lbl) lbl.textContent = `${tempState.ceiling.toFixed(1)} dBFS`;

  const telemCeil = document.getElementById('telem-lim-ceil');
  if (telemCeil) telemCeil.textContent = `${tempState.ceiling.toFixed(1)} dBFS`;

  const marker = document.getElementById('scream-ceiling-marker');
  if (marker) {
    marker.style.left = `${LimiterUiConstants.dbToMeterPct(tempState.ceiling).toFixed(1)}%`;
    const tag = marker.querySelector('.scream-ceiling-tag');
    if (tag) tag.textContent = `${tempState.ceiling.toFixed(1)} dBFS`;
  }

  document.querySelectorAll('.lim-chip-btn').forEach(btn => {
    btn.classList.toggle('active', parseFloat(btn.dataset.val) === tempState.ceiling);
  });

  clearPresetDropdownSelection();
  return true;
}

function setLimiterCeilingPreset(val) {
  const slider = document.getElementById('slider-lim-ceil');
  if (slider) slider.value = val;
  return handleLimiterCeiling(val);
}

function setLimiterReaction(mode) {
  if (!tempState) return false;
  // reactionMode owns the release/lookahead/holdMs timing triple on the backend
  // (LimiterParamKeys.TIMING_KEYS), so all three are set from the macro profile.
  const nextMode = (mode === LimiterUiConstants.REACTION_SMOOTH)
    ? LimiterUiConstants.REACTION_SMOOTH
    : LimiterUiConstants.REACTION_FAST;
  const timing = LimiterUiConstants.reactionTiming(nextMode);
  tempState.release = timing.release;
  tempState.lookahead = timing.lookahead;
  tempState.holdMs = timing.holdMs;
  // Re-renders the popup from tempState (labels, chips, meter marker) and previews it.
  return applyPopupToggle('reactionMode', nextMode, currentConfigMode);
}

function startCompAnimation() {
  stopCompAnimation();
  function animate() {
    compAnimTime += 0.05;
    const bar = document.getElementById('norm-live-bar');
    if (bar && tempState) {
      const bridge = window.phase2Bridge;
      if (bridge && bridge.online && bridge.latestTelemetry) {
        const telem = bridge.latestTelemetry;
        const metricsMap = telem.node_metrics || {};
        const compMetrics = metricsMap.comp && metricsMap.comp.custom_metrics ? metricsMap.comp.custom_metrics : null;
        const outDb = compMetrics && typeof compMetrics.output_dbfs === 'number'
          ? compMetrics.output_dbfs
          : (typeof telem.output_rms_dbfs === 'number' ? telem.output_rms_dbfs : -60.0);
        const pct = Math.max(4, Math.min(98, ((outDb + 60.0) / 60.0) * 100));
        bar.style.width = `${Math.round(pct)}%`;

        const wbEl = document.getElementById('telem-whisper-val');
        const scEl = document.getElementById('telem-scream-val');
        const pill = document.getElementById('norm-status-pill');
        if (compMetrics) {
          if (wbEl && typeof compMetrics.whisper_boost_db === 'number') {
            wbEl.textContent = `+${compMetrics.whisper_boost_db.toFixed(1)} dB`;
          }
          if (scEl && typeof compMetrics.gain_reduction_db === 'number') {
            scEl.textContent = `${compMetrics.gain_reduction_db.toFixed(1)} dB`;
          }
          if (pill && typeof compMetrics.gain_reduction_db === 'number') {
            pill.textContent = compMetrics.gain_reduction_db < -0.3 ? '● Compressing' : '● Live Signal';
          }
        }
      } else {
        // Offline standalone HTML preview demo curve
        const cycle = Math.sin(compAnimTime * 1.8);
        const subCycle = Math.sin(compAnimTime * 0.7);
        let rawVoiceLevel = 0.5 + 0.35 * cycle + 0.15 * subCycle;
        rawVoiceLevel = Math.max(0.08, Math.min(0.96, rawVoiceLevel));

        const wb = tempState.whisperBoost !== undefined ? tempState.whisperBoost : CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
        const yt = tempState.yellTame !== undefined ? tempState.yellTame : CompressorUiConstants.DEFAULT_YELL_TAME_PCT;

        let outputLevel = rawVoiceLevel;
        if (rawVoiceLevel < 0.35) {
          const lift = (wb / 12) * (0.42 - rawVoiceLevel);
          outputLevel += lift;
        } else if (rawVoiceLevel > 0.68) {
          const clamp = (yt / 100) * (rawVoiceLevel - 0.65);
          outputLevel -= clamp;
        }
        bar.style.width = `${Math.round(outputLevel * 100)}%`;
      }
    }
    compAnimId = requestAnimationFrame(animate);
  }
  compAnimId = requestAnimationFrame(animate);
}

function stopCompAnimation() {
  if (compAnimId) {
    cancelAnimationFrame(compAnimId);
    compAnimId = null;
  }
}

function startLimiterAnimation() {
  stopLimiterAnimation();
  function animate() {
    limAnimTime += 0.055;
    const bar = document.getElementById('scream-live-bar');
    const badge = document.getElementById('scream-blocked-badge');
    if (bar && tempState) {
      const ceil = tempState.ceiling !== undefined ? tempState.ceiling : LimiterUiConstants.DEFAULT_CEILING_DB;
      const ceilPct = LimiterUiConstants.dbToMeterPct(ceil);
      const bridge = window.phase2Bridge;
      let peakDb = LimiterUiConstants.METER_MIN_DB;
      let grDb = 0.0;
      let isLimiting = false;

      if (bridge && bridge.online && bridge.latestTelemetry) {
        const telem = bridge.latestTelemetry;
        const metricsMap = telem.node_metrics || {};
        const limMetrics = metricsMap.limiter && metricsMap.limiter.custom_metrics ? metricsMap.limiter.custom_metrics : null;
        if (limMetrics && typeof limMetrics[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP] === 'number') {
          peakDb = limMetrics[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP];
        } else if (typeof telem.output_peak_dbfs === 'number') {
          peakDb = telem.output_peak_dbfs;
        }
        isLimiting = Boolean(limMetrics && limMetrics[LimiterUiConstants.TELEM_IS_LIMITING]) || (peakDb >= ceil - 0.1);
        grDb = (limMetrics && typeof limMetrics[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB] === 'number')
          ? Math.abs(limMetrics[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB])
          : Math.max(0, peakDb - ceil);
      } else {
        // Offline standalone HTML preview demo curve (linear peak mapped onto the dB lane)
        const spike = Math.pow(Math.max(0, Math.sin(limAnimTime * 2.2)), 4);
        const base = 0.45 + 0.25 * Math.sin(limAnimTime * 1.1);
        const speechPeak = Math.min(1.0, base + spike * 0.45);
        peakDb = 20.0 * Math.log10(Math.max(0.0001, speechPeak));
        isLimiting = speechPeak >= Math.pow(10, ceil / 20.0);
        grDb = Math.max(0, peakDb - ceil);
      }

      bar.style.width = `${Math.min(ceilPct, LimiterUiConstants.dbToMeterPct(peakDb)).toFixed(1)}%`;

      if (badge) {
        badge.classList.toggle('active', isLimiting);
        const icon = document.getElementById('scream-blocked-icon');
        const txt = document.getElementById('scream-blocked-text');
        if (isLimiting) {
          if (icon) icon.textContent = '🛡️';
          if (txt) txt.textContent = `Scream Blocked (-${grDb.toFixed(1)} dB)`;
        } else {
          if (icon) icon.textContent = '●';
          if (txt) txt.textContent = 'Ceiling Protected';
        }
      }
    }
    limiterAnimId = requestAnimationFrame(animate);
  }
  limiterAnimId = requestAnimationFrame(animate);
}

function stopLimiterAnimation() {
  if (limiterAnimId) {
    cancelAnimationFrame(limiterAnimId);
    limiterAnimId = null;
  }
}

/* =========================================================================
 * 6C. Live Node Telemetry Readout Cards (fed by /api/telemetry/snapshot polling)
 * ========================================================================= */
class NodeLiveReadoutBuilder {
  static COMP_BASIC_LUFS_ID = 'telem-comp-lufs';
  static COMP_LUFS_ID = 'comp-live-lufs';
  static COMP_GR_ID = 'comp-live-gr';
  static COMP_INPUT_ID = 'comp-live-in';
  static COMP_OUTPUT_ID = 'comp-live-out';
  static COMP_EFFECTIVE_ID = 'comp-live-eff';
  static COMP_STATE_ID = 'comp-live-state';
  static LIM_INPUT_TP_ID = 'lim-live-in-tp';
  static LIM_OUTPUT_TP_ID = 'lim-live-out-tp';
  static LIM_HEADROOM_ID = 'lim-live-headroom';
  static LIM_GR_ID = 'lim-live-gr';
  static LIM_STATE_ID = 'lim-live-state';
  static IDLE_TEXT = '--';

  static _pill(valueId, label, initialText) {
    return `
      <div class="dsp-live-pill">
        <span class="dsp-live-pill-label"><span>${label}</span></span>
        <span class="dsp-live-pill-val" id="${valueId}">${initialText}</span>
      </div>`;
  }

  static compCard() {
    return `
      <div class="dsp-live-card">
        <div class="dsp-live-header">
          <span>📈 Live Compressor Telemetry</span>
          <span class="diag-led" id="${NodeLiveReadoutBuilder.COMP_STATE_ID}">STANDBY</span>
        </div>
        <div class="dsp-live-grid">
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.COMP_LUFS_ID, 'Momentary Loudness (M)', CompressorUiConstants.LUFS_NO_READING_TEXT)}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.COMP_GR_ID, 'Gain Reduction', NodeLiveReadoutBuilder.IDLE_TEXT + ' dB')}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.COMP_INPUT_ID, 'Detector Input', NodeLiveReadoutBuilder.IDLE_TEXT + ' dBFS')}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.COMP_OUTPUT_ID, 'Node Output', NodeLiveReadoutBuilder.IDLE_TEXT + ' dBFS')}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.COMP_EFFECTIVE_ID, 'Effective Curve', NodeLiveReadoutBuilder.IDLE_TEXT)}
        </div>
      </div>`;
  }

  static limiterCard() {
    return `
      <div class="dsp-live-card">
        <div class="dsp-live-header">
          <span>📈 Live Limiter Telemetry</span>
          <span class="diag-led" id="${NodeLiveReadoutBuilder.LIM_STATE_ID}">STANDBY</span>
        </div>
        <div class="dsp-live-grid">
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.LIM_INPUT_TP_ID, 'Input True Peak', LimiterUiConstants.NO_READING_DBTP_TEXT)}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.LIM_OUTPUT_TP_ID, 'Output True Peak', LimiterUiConstants.NO_READING_DBTP_TEXT)}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.LIM_HEADROOM_ID, 'Headroom to 0 dBFS', LimiterUiConstants.NO_READING_DB_TEXT)}
          ${NodeLiveReadoutBuilder._pill(NodeLiveReadoutBuilder.LIM_GR_ID, 'Gain Reduction', LimiterUiConstants.NO_READING_DB_TEXT)}
        </div>
      </div>`;
  }
}

// Pushes /api/telemetry/snapshot custom_metrics into the popup readout cards.
class NodeTelemetryReadoutPresenter {
  static setText(elementId, text) {
    const el = document.getElementById(elementId);
    if (!el) return false;
    el.textContent = text;
    return true;
  }

  static setLed(elementId, text, isActive, isWarn) {
    const el = document.getElementById(elementId);
    if (!el) return false;
    el.textContent = text;
    el.classList.toggle('is-active', Boolean(isActive));
    el.classList.toggle('is-warn', Boolean(isWarn));
    return true;
  }

  static dbText(value, suffix) {
    if (typeof value !== 'number' || !Number.isFinite(value)) {
      return `${NodeLiveReadoutBuilder.IDLE_TEXT} ${suffix}`;
    }
    return `${value.toFixed(1)} ${suffix}`;
  }

  static lufsText(value) {
    if (typeof value !== 'number' || !Number.isFinite(value)) {
      return CompressorUiConstants.LUFS_NO_READING_TEXT;
    }
    if (value <= CompressorUiConstants.LUFS_SILENCE_GATE) return 'Silence';
    return `${value.toFixed(1)} LUFS`;
  }

  // CompressorTelemetryKeys (src/dsp_nodes/compressor/keys.py)
  static updateComp(custom) {
    const metrics = custom || {};
    const lufs = NodeTelemetryReadoutPresenter.lufsText(metrics[CompressorUiConstants.TELEM_MOMENTARY_LUFS]);
    NodeTelemetryReadoutPresenter.setText(NodeLiveReadoutBuilder.COMP_BASIC_LUFS_ID, lufs);
    NodeTelemetryReadoutPresenter.setText(NodeLiveReadoutBuilder.COMP_LUFS_ID, lufs);
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.COMP_GR_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB')
    );
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.COMP_INPUT_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[CompressorUiConstants.TELEM_INPUT_DBFS], 'dBFS')
    );
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.COMP_OUTPUT_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[CompressorUiConstants.TELEM_OUTPUT_DBFS], 'dBFS')
    );
    const effThresh = metrics[CompressorUiConstants.TELEM_EFFECTIVE_THRESH_DB];
    const effRatio = metrics[CompressorUiConstants.TELEM_EFFECTIVE_RATIO];
    const effText = (typeof effThresh === 'number' && typeof effRatio === 'number')
      ? `${effThresh.toFixed(1)} dB · ${effRatio.toFixed(2)}:1`
      : NodeLiveReadoutBuilder.IDLE_TEXT;
    NodeTelemetryReadoutPresenter.setText(NodeLiveReadoutBuilder.COMP_EFFECTIVE_ID, effText);

    const isCompressing = Boolean(metrics[CompressorUiConstants.TELEM_IS_COMPRESSING]);
    const isLifting = Boolean(metrics[CompressorUiConstants.TELEM_IS_BOOSTING_WHISPERS]);
    if (isCompressing) {
      NodeTelemetryReadoutPresenter.setLed(NodeLiveReadoutBuilder.COMP_STATE_ID, 'COMPRESSING', true, false);
    } else if (isLifting) {
      NodeTelemetryReadoutPresenter.setLed(NodeLiveReadoutBuilder.COMP_STATE_ID, 'WHISPER LIFT', false, true);
    } else {
      NodeTelemetryReadoutPresenter.setLed(NodeLiveReadoutBuilder.COMP_STATE_ID, 'TRACKING', true, false);
    }
    return true;
  }

  // LimiterTelemetryKeys (src/dsp_nodes/limiter/keys.py)
  static updateLimiter(custom) {
    const metrics = custom || {};
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.LIM_INPUT_TP_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[LimiterUiConstants.TELEM_INPUT_TRUE_PEAK_DBTP], 'dBTP')
    );
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.LIM_OUTPUT_TP_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP], 'dBTP')
    );
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.LIM_HEADROOM_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[LimiterUiConstants.TELEM_HEADROOM_DB], 'dB')
    );
    NodeTelemetryReadoutPresenter.setText(
      NodeLiveReadoutBuilder.LIM_GR_ID,
      NodeTelemetryReadoutPresenter.dbText(metrics[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB')
    );
    const isLimiting = Boolean(metrics[LimiterUiConstants.TELEM_IS_LIMITING]);
    if (isLimiting) {
      NodeTelemetryReadoutPresenter.setLed(NodeLiveReadoutBuilder.LIM_STATE_ID, 'LIMITING', false, true);
    } else {
      NodeTelemetryReadoutPresenter.setLed(NodeLiveReadoutBuilder.LIM_STATE_ID, 'TRANSPARENT', true, false);
    }
    return true;
  }
}

/* =========================================================================
 * 6D. DSP Fault-Containment Health Presenter (GET /api/state dsp_health)
 *
 * Payload contract: AudioEngineService.get_dsp_health() ->
 *   { degraded, consecutive_errors, bypassed_nodes[], failing_nodes[],
 *     faulted_nodes[{node_id, bypassed, consecutive_failures, total_failures,
 *     last_error}] }
 * plus ApiResponseKeys.DSP_ERRORS -> { count, last_error }.
 * Everything is fail-safe: a missing or malformed payload hides the indicator
 * and clears every node fault badge instead of guessing.
 * ========================================================================= */
class DspHealthPresenter {
  static NODE_HEADER_SELECTOR = '.node-header';
  static FAULT_BADGE_SELECTOR = '.node-fault-badge';
  static STATE_OK = 'ok';
  static STATE_RECOVERED = 'recovered';
  static STATE_FAILING = 'failing';
  static STATE_BYPASSED = 'bypassed';

  static stringList(health, key) {
    const raw = health ? health[key] : null;
    if (!Array.isArray(raw)) return [];
    return raw.filter(entry => typeof entry === 'string' && entry.length > 0);
  }

  static summarize(health, errors) {
    if (!health || typeof health !== 'object') return null;
    const faultedRaw = Array.isArray(health[DspHealthUiConstants.KEY_FAULTED_NODES])
      ? health[DspHealthUiConstants.KEY_FAULTED_NODES]
      : [];
    const faulted = faultedRaw.filter(entry => entry && typeof entry === 'object');
    const errorCount = (errors && Number.isFinite(Number(errors[DspHealthUiConstants.KEY_ERROR_COUNT])))
      ? Number(errors[DspHealthUiConstants.KEY_ERROR_COUNT])
      : 0;
    const lastError = (errors && typeof errors[DspHealthUiConstants.KEY_LAST_ERROR] === 'string')
      ? errors[DspHealthUiConstants.KEY_LAST_ERROR]
      : '';
    return {
      degraded: Boolean(health[DspHealthUiConstants.KEY_DEGRADED]),
      consecutive: Number(health[DspHealthUiConstants.KEY_CONSECUTIVE]) || 0,
      bypassed: DspHealthPresenter.stringList(health, DspHealthUiConstants.KEY_BYPASSED_NODES),
      failing: DspHealthPresenter.stringList(health, DspHealthUiConstants.KEY_FAILING_NODES),
      faulted,
      errorCount,
      lastError
    };
  }

  static faultMap(summary) {
    const map = new Map();
    if (!summary) return map;
    for (const entry of summary.faulted) {
      const id = entry[DspHealthUiConstants.KEY_NODE_ID];
      if (typeof id === 'string' && id) map.set(id, entry);
    }
    for (const id of summary.bypassed) {
      if (!map.has(id)) map.set(id, {});
    }
    for (const id of summary.failing) {
      if (!map.has(id)) map.set(id, {});
    }
    return map;
  }

  static nodeState(summary, nodeId) {
    if (!summary) return DspHealthPresenter.STATE_OK;
    if (summary.bypassed.includes(nodeId)) return DspHealthPresenter.STATE_BYPASSED;
    if (summary.failing.includes(nodeId)) return DspHealthPresenter.STATE_FAILING;
    if (DspHealthPresenter.faultMap(summary).has(nodeId)) return DspHealthPresenter.STATE_RECOVERED;
    return DspHealthPresenter.STATE_OK;
  }

  static tooltipFor(summary, nodeId, entry) {
    const total = Number(entry ? entry[DspHealthUiConstants.KEY_TOTAL_FAILURES] : 0) || 0;
    const lastError = (entry && typeof entry[DspHealthUiConstants.KEY_LAST_ERROR] === 'string')
      ? entry[DspHealthUiConstants.KEY_LAST_ERROR]
      : (summary ? summary.lastError : '');
    const state = DspHealthPresenter.nodeState(summary, nodeId);
    const headline = {
      ok: 'No contained DSP failures reported for this node.',
      recovered: `Recovered — ${total} contained failure(s) since start.`,
      failing: `Failing now — ${total} contained failure(s), breaker not yet tripped.`,
      bypassed: `Circuit breaker OPEN — node auto-bypassed after ${total} contained failure(s).`
    }[state];
    return lastError ? `${headline}\nLast error: ${lastError}` : headline;
  }

  static applyTopBar(summary) {
    const pill = document.getElementById(DspHealthUiConstants.PILL_ID);
    const dot = document.getElementById(DspHealthUiConstants.DOT_ID);
    const label = document.getElementById(DspHealthUiConstants.LABEL_ID);
    if (!pill || !dot || !label) return false;

    if (!summary) {
      pill.style.display = 'none';
      pill.className = 'dsp-health-pill';
      pill.title = DspHealthUiConstants.TOOLTIP_UNKNOWN;
      label.textContent = DspHealthUiConstants.LABEL_HEALTHY;
      return true;
    }

    pill.style.display = 'inline-flex';
    const affected = new Set([...summary.bypassed, ...summary.failing]);
    if (summary.degraded) {
      pill.className = 'dsp-health-pill is-degraded';
      label.textContent = affected.size > 0
        ? `${DspHealthUiConstants.LABEL_DEGRADED} (${affected.size})`
        : DspHealthUiConstants.LABEL_DEGRADED;
      const lines = [
        'Audio is flowing with reduced processing.',
        summary.bypassed.length > 0 ? `Auto-bypassed: ${summary.bypassed.join(', ')}` : '',
        summary.failing.length > 0 ? `Failing now: ${summary.failing.join(', ')}` : '',
        `Consecutive worker errors: ${summary.consecutive}`,
        `Contained node failures: ${summary.errorCount}`,
        summary.lastError ? `Last error: ${summary.lastError}` : ''
      ];
      pill.title = lines.filter(line => line.length > 0).join('\n');
    } else if (summary.errorCount > 0) {
      pill.className = 'dsp-health-pill is-warn';
      label.textContent = `${DspHealthUiConstants.LABEL_FAULTS}: ${summary.errorCount}`;
      pill.title = summary.lastError
        ? `Contained ${summary.errorCount} node failure(s); all nodes recovered.\nLast error: ${summary.lastError}`
        : `Contained ${summary.errorCount} node failure(s); all nodes recovered.`;
    } else {
      pill.className = 'dsp-health-pill is-ok';
      label.textContent = DspHealthUiConstants.LABEL_HEALTHY;
      pill.title = DspHealthUiConstants.TOOLTIP_HEALTHY;
    }
    return true;
  }

  static applyNodeBadges(summary, nodeDomIds) {
    if (!Array.isArray(nodeDomIds)) return false;
    const map = DspHealthPresenter.faultMap(summary);
    for (const [nodeId, domId] of nodeDomIds) {
      const nodeEl = document.getElementById(domId);
      if (!nodeEl) continue;
      const state = DspHealthPresenter.nodeState(summary, nodeId);
      nodeEl.classList.toggle(DspHealthUiConstants.NODE_FAULT_CLASS, state !== DspHealthPresenter.STATE_OK);
      nodeEl.classList.toggle(
        DspHealthUiConstants.NODE_BYPASSED_CLASS,
        state === DspHealthPresenter.STATE_BYPASSED
      );
      const header = nodeEl.querySelector(DspHealthPresenter.NODE_HEADER_SELECTOR);
      if (!header) continue;
      let badge = header.querySelector(DspHealthPresenter.FAULT_BADGE_SELECTOR);
      if (state === DspHealthPresenter.STATE_OK) {
        if (badge) badge.remove();
        continue;
      }
      if (!badge) {
        badge = document.createElement('span');
        badge.className = DspHealthPresenter.FAULT_BADGE_SELECTOR.slice(1);
        header.appendChild(badge);
      }
      badge.className = `${DspHealthPresenter.FAULT_BADGE_SELECTOR.slice(1)} is-${state}`;
      badge.textContent = {
        recovered: DspHealthUiConstants.BADGE_RECOVERED,
        failing: DspHealthUiConstants.BADGE_FAULT,
        bypassed: DspHealthUiConstants.BADGE_AUTO_BYPASS
      }[state];
      badge.title = DspHealthPresenter.tooltipFor(summary, nodeId, map.get(nodeId));
    }
    return true;
  }

  static apply(summary, nodeDomIds) {
    const topOk = DspHealthPresenter.applyTopBar(summary);
    const badgesOk = DspHealthPresenter.applyNodeBadges(summary, nodeDomIds);
    return topOk && badgesOk;
  }
}

/* =========================================================================
 * 7. Popup Control HTML Templates (Basic vs Advanced + Preset Bar)
 * ========================================================================= */
function renderAecSoloGuardBanner() {
  const b = window.phase2Bridge;
  if (
    !b
    || !b.monitorEnabled
    || !activeNodes.has('aec')
    || !nodeStates.aec
    || nodeStates.aec.bypassed
    || nodeStates.aec.cancelSpeakerLoop === false
  ) {
    return '';
  }
  const checked = b.keepAecOnMonitor !== false ? 'checked' : '';
  return `
    <div class="aec-solo-guard-bar" id="aec-solo-guard-bar">
      <label for="chk-keep-aec-monitor">
        <input type="checkbox" id="chk-keep-aec-monitor" ${checked}
          onchange="window.phase2Bridge && window.phase2Bridge.toggleKeepAecOnMonitor(this.checked)">
        <span>Keep AEC active while previewing on speakers</span>
      </label>
      <span style="font-size:10px; opacity:0.85;">Prevents speaker loopback howl</span>
    </div>`;
}

function buildControlsHtml(type, s, mode) {
  const isAdv = mode === 'adv';
  const presetBar = renderNodePresetBar(type);

  switch (type) {
    case 'anc_input':
      if (!isAdv) {
        const distM = (s.delayComp * 0.343).toFixed(2);
        const distCm = Math.round(s.delayComp * 34.3);
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ambient Noise Reference Microphone</span>${renderHelpBtn('anc_input_dev')}</span>
              </div>
              <select class="form-select" onchange="tempState.dev=this.value; document.getElementById('stat-ancin-dev').textContent=this.value.split(' ')[0]+' '+(this.value.split(' ')[1]||'')">
                <option value="Realtek Audio (Rear Ambient Mic)" ${s.dev.includes('Realtek') ? 'selected' : ''}>Realtek Audio (Rear Desk Mic facing room)</option>
                <option value="HD Webcam Mic (Room Sensor)" ${s.dev.includes('Webcam') ? 'selected' : ''}>HD Webcam Mic (Directed away from user)</option>
                <option value="Headset Ambient Capsule" ${s.dev.includes('Headset') ? 'selected' : ''}>Headset Exterior Ambient Capsule (Ear-Cup)</option>
                <option value="Secondary USB Mic" ${s.dev.includes('Secondary') ? 'selected' : ''}>Secondary USB Condenser Mic (Room Reference)</option>
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ambient Gain Trim</span>${renderHelpBtn('anc_input_trim')}</span>
                <span class="param-val" id="val-ancin-trim">${s.trim > 0 ? '+' : ''}${s.trim.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" min="-24" max="18" step="0.5" value="${s.trim}"
                oninput="tempState.trim=parseFloat(this.value); document.getElementById('val-ancin-trim').innerText=(this.value>0?'+':'')+parseFloat(this.value).toFixed(1)+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Physical Delay Compensation</span>${renderHelpBtn('anc_input_delay')}</span>
                <span class="param-val" id="val-ancin-delay">${s.delayComp.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="0" max="15" step="0.1" value="${s.delayComp}"
                oninput="tempState.delayComp=parseFloat(this.value); document.getElementById('val-ancin-delay').innerText=parseFloat(this.value).toFixed(1)+' ms'; document.getElementById('val-ancin-dist').innerText=(parseFloat(this.value)*0.343).toFixed(2)+'m (~'+Math.round(parseFloat(this.value)*34.3)+'cm)'">
              <div style="font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                Est. Mic Spacing: <strong id="val-ancin-dist" style="color:#f59e0b;">${distM}m (~${distCm}cm)</strong>
              </div>
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Polarity Inversion</span></span>
                <span class="param-val">${s.phaseInvert ? '180° Inverted' : '0° Normal'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${!s.phaseInvert ? 'active' : ''}" onclick="applyPopupToggle('phaseInvert', false, 'basic')">0° In-Phase (Standard)</button>
                <button class="seg-opt-btn ${s.phaseInvert ? 'active' : ''}" onclick="applyPopupToggle('phaseInvert', true, 'basic')">180° Inverted (Hardware Reversal)</button>
              </div>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Hardware Sensor Device</span></span>
              </div>
              <select class="form-select" onchange="tempState.dev=this.value">
                <option value="Realtek Audio (Rear Ambient Mic)" ${s.dev.includes('Realtek') ? 'selected' : ''}>Realtek Audio (Rear Desk Mic)</option>
                <option value="HD Webcam Mic (Room Sensor)" ${s.dev.includes('Webcam') ? 'selected' : ''}>HD Webcam Mic (Room Sensor)</option>
                <option value="Headset Ambient Capsule" ${s.dev.includes('Headset') ? 'selected' : ''}>Headset Exterior Ambient Capsule</option>
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ring Buffer Length</span></span>
              </div>
              <select class="form-select" onchange="tempState.bufferLen=this.value">
                <option value="128">128 Samples (2.67 ms) — Ultra-Low Jitter</option>
                <option value="256" selected>256 Samples (5.33 ms) — Balanced</option>
                <option value="512">512 Samples (10.67 ms) — Safe</option>
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ambient Pre-Filter Rumble Cut</span></span>
              </div>
              <select class="form-select" onchange="tempState.preFilter=this.value">
                <option value="none">Flat / No Cut</option>
                <option value="40hz" selected>40 Hz Low-Cut (Sub-sonic Rumble)</option>
                <option value="80hz">80 Hz Low-Cut (Eliminate Handling Thumps)</option>
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Exact Fine Delay (Samples)</span></span>
                <span class="param-val" id="val-ancin-spl">${Math.round(s.delayComp * 48)} spl</span>
              </div>
              <input type="range" class="param-slider" min="0" max="720" step="1" value="${Math.round(s.delayComp * 48)}"
                oninput="tempState.delayComp=parseInt(this.value)/48; document.getElementById('val-ancin-spl').innerText=this.value+' spl'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>DC Offset Removal</span></span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn active" onclick="setNodeConfigMode('adv')">Enabled (Highpass 5Hz)</button>
                <button class="seg-opt-btn" onclick="setNodeConfigMode('adv')">Disabled</button>
              </div>
            </div>
          </div>`;
      }

    case 'anc_filter':
      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="anc-diagram-card">
              <div class="anc-diagram-flow">
                <div class="anc-flow-in main-in">
                  <span class="anc-flow-badge">INPUT 1</span>
                  <span class="anc-flow-title">🎤 Main Mic</span>
                  <span class="anc-flow-desc">Voice + Room Noise</span>
                </div>
                <div class="anc-flow-math">−</div>
                <div class="anc-flow-in anc-in">
                  <span class="anc-flow-badge badge-anc">INPUT 2</span>
                  <span class="anc-flow-title">📡 ANC Aux Mic</span>
                  <span class="anc-flow-desc">Ambient Noise Reference</span>
                </div>
                <div class="anc-flow-math">=</div>
                <div class="anc-flow-out">
                  <span class="anc-flow-badge badge-out">OUTPUT</span>
                  <span class="anc-flow-title">✨ Subtracted Vocal</span>
                  <span class="anc-flow-desc">Acoustically Cleaned Voice</span>
                </div>
              </div>
            </div>

            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Active Cancellation Depth (Strength)</span>${renderHelpBtn('anc_filter_strength')}</span>
                <span class="param-val" id="val-anc-depth">${s.strength}% (${s.depthDb.toFixed(1)} dB)</span>
              </div>
              <input type="range" class="param-slider" min="20" max="100" step="1" value="${s.strength}"
                oninput="tempState.strength=parseInt(this.value); tempState.depthDb=-(this.value*0.25).toFixed(1); document.getElementById('val-anc-depth').innerText=this.value+'% ('+tempState.depthDb+' dB)'">
              <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                <span>Subtle (-6 dB)</span>
                <span>Balanced (-18 dB)</span>
                <span>Maximum (-25 dB)</span>
              </div>
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Fine Phase Alignment</span>${renderHelpBtn('anc_filter_phase')}</span>
                <span class="param-val" id="val-anc-phase">${s.phaseAlign > 0 ? '+' : ''}${s.phaseAlign.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="-3" max="3" step="0.1" value="${s.phaseAlign}"
                oninput="tempState.phaseAlign=parseFloat(this.value); document.getElementById('val-anc-phase').innerText=(this.value>0?'+':'')+parseFloat(this.value).toFixed(1)+' ms'">
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Voice Bleed Protection</span>${renderHelpBtn('anc_filter_leak')}</span>
                <span class="param-val" id="val-anc-leak">${s.leakProtect}%</span>
              </div>
              <input type="range" class="param-slider" min="10" max="90" step="5" value="${s.leakProtect}"
                oninput="tempState.leakProtect=parseInt(this.value); document.getElementById('val-anc-leak').innerText=this.value+'%'">
            </div>

            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Cancellation Frequency Range</span></span>
              </div>
              <select class="form-select" onchange="tempState.filterBand=this.value">
                <option value="Full Band (40 Hz - 8 kHz)" ${s.filterBand.includes('Full') ? 'selected' : ''}>Full Band (40 Hz – 8 kHz) — Complete Spectrum</option>
                <option value="Low-Mid (Fans/AC: 40 Hz - 2 kHz)" ${s.filterBand.includes('Low-Mid') ? 'selected' : ''}>Low-Mid (40 Hz – 2 kHz) — Continuous Fan & AC Drones</option>
                <option value="Mid-High (Keyboard/Clicks: 500 Hz - 6 kHz)" ${s.filterBand.includes('Mid-High') ? 'selected' : ''}>Mid-High (500 Hz – 6 kHz) — Mechanical Keyboard Clatter</option>
              </select>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="anc-diagram-card">
              <div class="anc-diagram-flow">
                <div class="anc-flow-in main-in">
                  <span class="anc-flow-badge">CH 1</span>
                  <span class="anc-flow-title">Primary Vocal</span>
                  <span class="anc-flow-desc">x(t) Signal</span>
                </div>
                <div class="anc-flow-math">−</div>
                <div class="anc-flow-in anc-in">
                  <span class="anc-flow-badge badge-anc">CH 2</span>
                  <span class="anc-flow-title">Noise Reference</span>
                  <span class="anc-flow-desc">d(t) Signal</span>
                </div>
                <div class="anc-flow-math">=</div>
                <div class="anc-flow-out">
                  <span class="anc-flow-badge badge-out">RES</span>
                  <span class="anc-flow-title">Cleaned Error e(t)</span>
                  <span class="anc-flow-desc">y(t) = x(t) - W^T d(t)</span>
                </div>
              </div>
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Adaptive Algorithm Architecture</span></span>
              </div>
              <select class="form-select" onchange="tempState.algorithm=this.value">
                <option value="NLMS" selected>Normalized LMS (NLMS) — Low CPU</option>
                <option value="APF">Affine Projection Filter (APF) — Faster Convergence</option>
                <option value="RLS">Recursive Least Squares (RLS) — Studio Precision</option>
              </select>
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Adaptive Filter Order / Taps</span></span>
              </div>
              <select class="form-select" onchange="tempState.filterOrder=this.value">
                <option value="64 Taps">64 Taps (Low Latency / 1.3 ms)</option>
                <option value="128 Taps (NLMS)" ${s.filterOrder.includes('128') ? 'selected' : ''}>128 Taps (Standard Balance / 2.6 ms)</option>
                <option value="256 Taps">256 Taps (Deep Room Modeling / 5.3 ms)</option>
              </select>
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Learning Step Size (&mu;)</span></span>
                <span class="param-val" id="val-anc-mu">${s.muStep.toFixed(3)}</span>
              </div>
              <input type="range" class="param-slider" min="0.005" max="0.05" step="0.002" value="${s.muStep}"
                oninput="tempState.muStep=parseFloat(this.value); document.getElementById('val-anc-mu').innerText=parseFloat(this.value).toFixed(3)">
            </div>

            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Spectral Oversubtraction (&alpha;)</span></span>
                <span class="param-val" id="val-anc-alpha">1.40</span>
              </div>
              <input type="range" class="param-slider" min="1.0" max="2.5" step="0.05" value="1.40"
                oninput="document.getElementById('val-anc-alpha').innerText=parseFloat(this.value).toFixed(2)">
            </div>
          </div>`;
      }

    case 'gate': {
      const openDb = s.thresh ?? -48.0;
      const closeEffDb = isAdv ? Math.min(openDb, s.closeThresh ?? -54.0) : Math.max(-80.0, openDb - 6.0);
      const threshPct = Math.max(2, Math.min(98, ((openDb + 80) / 80) * 100));
      const closePct = Math.max(2, Math.min(98, ((closeEffDb + 80) / 80) * 100));
      const detMode = s.detectMode || 'RMS';
      const scEnabled = s.sidechainEnabled !== false;
      const scHpfHz = s.sidechainHpfHz ?? 250.0;
      const scLpfHz = s.sidechainLpfHz ?? 4500.0;
      const rmsWinMs = s.rmsWindowMs ?? 15.0;
      const autoFloorOn = s.autoFloorMargin !== false;
      const aecGuardBanner = renderAecSoloGuardBanner();
      const liveGateCard = `
        <div class="gate-live-meter-card">
          <div class="gate-live-header">
            <span>Live Gate Input Envelope</span>
            <span id="gate-live-db" style="font-family:var(--font-mono); color:var(--text-muted);">-- dBFS</span>
            <span id="gate-live-gr" style="font-family:var(--font-mono); color:var(--text-dim);">GR: -- dB</span>
            <span class="gate-state-pill" id="gate-live-state-badge">IDLE</span>
          </div>
          <div class="gate-live-track">
            <div class="gate-live-fill" id="gate-live-bar"></div>
            <div class="gate-floor-marker" id="gate-live-floor-marker" style="left: 18.8%;" title="Estimated Room Noise Floor"></div>
            <div class="gate-eff-marker is-close" id="gate-live-eff-close-marker" style="left: ${closePct.toFixed(1)}%;" title="Effective Guarded Close Threshold"></div>
            <div class="gate-eff-marker" id="gate-live-eff-open-marker" style="left: ${threshPct.toFixed(1)}%;" title="Effective Guarded Open Threshold"></div>
            <div class="gate-close-marker" id="gate-live-close-marker" style="left: ${closePct.toFixed(1)}%;" title="Nominal Close Threshold"></div>
            <div class="gate-thresh-marker" id="gate-live-thresh-marker" style="left: ${threshPct.toFixed(1)}%;" title="Nominal Open Threshold"></div>
          </div>
          <div class="gate-live-foot">
            <span>Ambient Room Floor: <strong id="gate-live-floor-db">-- dBFS</strong></span>
            <button type="button" class="btn-gate-calibrate" id="btn-gate-calibrate"
              onclick="window.phase2Bridge && window.phase2Bridge.calibrateGateRoomFloor()">Calibrate Room Floor (1.5s)</button>
          </div>
        </div>`;
      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            ${aecGuardBanner}
            ${liveGateCard}
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Noise Sensitivity (Threshold)</span>${renderHelpBtn('gate_thresh')}</span>
                <span class="param-val" id="val-thresh">${s.thresh.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" id="slider-gate-thresh" min="-54" max="-30" step="1" value="${s.thresh}"
                oninput="tempState.thresh=parseFloat(this.value); tempState.closeThresh=Math.max(-80, tempState.thresh - 6.0); document.getElementById('val-thresh').innerText=this.value+' dB'; const mk=document.getElementById('gate-live-thresh-marker'); if(mk){mk.style.left=Math.max(2,Math.min(98,((tempState.thresh+80)/80)*100)).toFixed(1)+'%';} const cmk=document.getElementById('gate-live-close-marker'); if(cmk){cmk.style.left=Math.max(2,Math.min(98,((tempState.closeThresh+80)/80)*100)).toFixed(1)+'%';}">
              <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                <span>Quiet Room (-54 dB)</span>
                <span>Normal (-48 dB)</span>
                <span>Noisy Room (-30 dB)</span>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Muting Style</span>${renderHelpBtn('gate_floor')}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${s.floor === -18 ? 'active' : ''}"
                  onclick="applyPopupToggle('floor', -18, 'basic');">Natural Broadcast (-18 dB)</button>
                <button class="seg-opt-btn ${s.floor === -40 ? 'active' : ''}"
                  onclick="applyPopupToggle('floor', -40, 'basic');">Clean Room (-40 dB)</button>
                <button class="seg-opt-btn ${s.floor === -80 ? 'active' : ''}"
                  onclick="applyPopupToggle('floor', -80, 'basic');">Hard Mute (-80 dB)</button>
              </div>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            ${aecGuardBanner}
            ${liveGateCard}
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Open Threshold</span>${renderHelpBtn('gate_thresh')}</span>
                <span class="param-val" id="val-thresh">${s.thresh.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" id="slider-gate-thresh" min="-80" max="0" step="0.5" value="${s.thresh}"
                oninput="tempState.thresh=parseFloat(this.value); document.getElementById('val-thresh').innerText=this.value+' dB'; const mk=document.getElementById('gate-live-thresh-marker'); if(mk){mk.style.left=Math.max(2,Math.min(98,((tempState.thresh+80)/80)*100)).toFixed(1)+'%';} const cmk=document.getElementById('gate-live-close-marker'); if(cmk){const effClose=Math.min(tempState.thresh, tempState.closeThresh ?? -54.0); cmk.style.left=Math.max(2,Math.min(98,((effClose+80)/80)*100)).toFixed(1)+'%';}">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Close Hysteresis</span>${renderHelpBtn('gate_close_thresh')}</span>
                <span class="param-val" id="val-close-thresh">${s.closeThresh.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" id="slider-gate-close-thresh" min="-80" max="0" step="0.5" value="${s.closeThresh}"
                oninput="tempState.closeThresh=parseFloat(this.value); document.getElementById('val-close-thresh').innerText=this.value+' dB'; const mk=document.getElementById('gate-live-thresh-marker'); if(mk){mk.style.left=Math.max(2,Math.min(98,(((tempState.thresh ?? -48.0)+80)/80)*100)).toFixed(1)+'%';} const cmk=document.getElementById('gate-live-close-marker'); if(cmk){const effClose=Math.min(tempState.thresh ?? -48.0, tempState.closeThresh); cmk.style.left=Math.max(2,Math.min(98,((effClose+80)/80)*100)).toFixed(1)+'%';}">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Attack Time</span>${renderHelpBtn('gate_attack')}</span>
                <span class="param-val" id="val-attack">${s.attack.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="0.5" max="50" step="0.5" value="${s.attack}"
                oninput="tempState.attack=parseFloat(this.value); document.getElementById('val-attack').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Hold Duration</span>${renderHelpBtn('gate_hold')}</span>
                <span class="param-val" id="val-hold">${s.hold} ms</span>
              </div>
              <input type="range" class="param-slider" min="0" max="500" step="5" value="${s.hold}"
                oninput="tempState.hold=parseInt(this.value); document.getElementById('val-hold').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Release Time</span>${renderHelpBtn('gate_release')}</span>
                <span class="param-val" id="val-release">${s.release} ms</span>
              </div>
              <input type="range" class="param-slider" min="10" max="1000" step="5" value="${s.release}"
                oninput="tempState.release=parseInt(this.value); document.getElementById('val-release').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Floor Attenuation</span>${renderHelpBtn('gate_floor')}</span>
                <span class="param-val" id="val-floor">${s.floor} dB</span>
              </div>
              <input type="range" class="param-slider" min="-96" max="0" step="1" value="${s.floor}"
                oninput="tempState.floor=parseInt(this.value); document.getElementById('val-floor').innerText=this.value+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Level Detector Mode</span></span>
                <span class="param-val">${detMode}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${detMode === 'RMS' ? 'active' : ''}"
                  onclick="applyPopupToggle('detectMode', 'RMS', 'adv');">RMS Envelope (Vocal Smooth)</button>
                <button class="seg-opt-btn ${detMode === 'Peak' ? 'active' : ''}"
                  onclick="applyPopupToggle('detectMode', 'Peak', 'adv');">Peak Detector (Transient Fast)</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>RMS Integration Window</span></span>
                <span class="param-val" id="val-gate-rms-win">${Number(rmsWinMs).toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="2" max="50" step="0.5" value="${rmsWinMs}"
                oninput="tempState.rmsWindowMs=parseFloat(this.value); document.getElementById('val-gate-rms-win').innerText=parseFloat(this.value).toFixed(1)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Sidechain Voice Bandpass</span></span>
                <span class="param-val">${scEnabled ? 'On' : 'Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${scEnabled ? 'active' : ''}"
                  onclick="applyPopupToggle('sidechainEnabled', true, 'adv');">On (Bandpass)</button>
                <button class="seg-opt-btn ${!scEnabled ? 'active' : ''}"
                  onclick="applyPopupToggle('sidechainEnabled', false, 'adv');">Off (Fullband)</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Auto Floor Guard (Anti-Latch)</span></span>
                <span class="param-val">${autoFloorOn ? 'On (+6.5/+2.5 dB)' : 'Off (Manual)'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${autoFloorOn ? 'active' : ''}"
                  onclick="applyPopupToggle('autoFloorMargin', true, 'adv');">On (Safe Guard)</button>
                <button class="seg-opt-btn ${!autoFloorOn ? 'active' : ''}"
                  onclick="applyPopupToggle('autoFloorMargin', false, 'adv');">Off (Fixed)</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Sidechain High-Pass</span></span>
                <span class="param-val" id="val-gate-sc-hpf">${Math.round(scHpfHz)} Hz</span>
              </div>
              <input type="range" class="param-slider" min="20" max="500" step="10" value="${scHpfHz}"
                oninput="tempState.sidechainHpfHz=parseFloat(this.value); document.getElementById('val-gate-sc-hpf').innerText=Math.round(this.value)+' Hz'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Sidechain Low-Pass</span></span>
                <span class="param-val" id="val-gate-sc-lpf">${Math.round(scLpfHz)} Hz</span>
              </div>
              <input type="range" class="param-slider" min="1500" max="20000" step="100" value="${scLpfHz}"
                oninput="tempState.sidechainLpfHz=parseFloat(this.value); document.getElementById('val-gate-sc-lpf').innerText=Math.round(this.value)+' Hz'">
            </div>
          </div>`;
      }
    }

    case 'comp':
      deriveCompSimpleFromDsp(s);
      const wb = s.whisperBoost !== undefined ? s.whisperBoost : CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
      const yt = s.yellTame !== undefined ? s.yellTame : CompressorUiConstants.DEFAULT_YELL_TAME_PCT;
      const tv = s.targetVol !== undefined ? s.targetVol : CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
      const compDetMode = (s.detectMode === CompressorUiConstants.DETECT_MODE_PEAK)
        ? CompressorUiConstants.DETECT_MODE_PEAK
        : CompressorUiConstants.DETECT_MODE_RMS;
      const compRmsWinMs = (typeof s.rmsWindowMs === 'number') ? s.rmsWindowMs : CompressorUiConstants.DEFAULT_RMS_WINDOW_MS;
      const compScHpfHz = (typeof s.sidechainHpfHz === 'number') ? s.sidechainHpfHz : CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ;
      const compAutoRelOn = s.autoRelease !== false;
      const compLookaheadMs = (typeof s.lookahead === 'number') ? s.lookahead : CompressorUiConstants.DEFAULT_LOOKAHEAD_MS;
      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            <!-- Dynamic Vocal Normalizer Visualizer Card -->
            <div class="vocal-normalizer-card">
              <div class="normalizer-header">
                <span class="normalizer-title">
                  <span>🎙️ Dynamic Vocal Normalizer</span>
                  ${renderHelpBtn('comp_whisper_boost')}
                </span>
                <span class="normalizer-status-pill" id="norm-status-pill">● Uniform Output</span>
              </div>
              <div class="normalizer-visual-wrap">
                <div class="normalizer-meter-lane">
                  <div class="normalizer-zone zone-whisper">Whispers</div>
                  <div class="normalizer-zone zone-target">Target Window</div>
                  <div class="normalizer-zone zone-scream">Yells / Screams</div>
                  <div class="normalizer-live-bar" id="norm-live-bar"></div>
                  <div class="normalizer-target-marker"></div>
                </div>
              </div>
              <div class="normalizer-telemetry-row">
                <div class="telem-pill pill-whisper">
                  <span>Whisper Lift:</span>
                  <strong id="telem-whisper-val">+${wb.toFixed(1)} dB</strong>
                </div>
                <div class="telem-pill pill-scream">
                  <span>Scream Tamed:</span>
                  <strong id="telem-scream-val">-${(yt * 0.12).toFixed(1)} dB</strong>
                </div>
                <div class="telem-pill pill-target">
                  <span>Target Vocal Level:</span>
                  <strong id="telem-target-val">${tv > 0 ? '+' : ''}${tv.toFixed(1)} dB</strong>
                </div>
                <div class="telem-pill pill-lufs">
                  <span>Momentary Loudness:</span>
                  <strong id="${NodeLiveReadoutBuilder.COMP_BASIC_LUFS_ID}">${CompressorUiConstants.LUFS_NO_READING_TEXT}</strong>
                </div>
              </div>
            </div>

            <!-- Whisper Boost Card -->
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap">
                  <span>🌙 Boost Whispers (Quiet Speech)</span>
                  ${renderHelpBtn('comp_whisper_boost')}
                </span>
                <span class="param-val" id="val-comp-wb">+${wb.toFixed(1)} dB (${wb >= 8 ? 'Heavy' : wb >= 4 ? 'Moderate' : 'Gentle'})</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_WHISPER_BOOST_DB}" max="${CompressorUiConstants.MAX_WHISPER_BOOST_DB}" step="0.5" value="${wb}"
                oninput="handleCompWhisperBoost(this.value)">
              <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                <span>Natural (0 dB)</span>
                <span>Gentle (+4 dB)</span>
                <span>Max Whisper (+12 dB)</span>
              </div>
            </div>

            <!-- Scream & Yell Tamer Card -->
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap">
                  <span>🛡️ Limit Yells & Screams (Ear Saver)</span>
                  ${renderHelpBtn('comp_yell_tame')}
                </span>
                <span class="param-val" id="val-comp-yt">${s.ratio.toFixed(1)}:1 (${yt >= 75 ? 'Iron Clamp' : yt >= 45 ? 'Heavy' : 'Balanced'})</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_YELL_TAME_PCT}" max="${CompressorUiConstants.MAX_YELL_TAME_PCT}" step="5" value="${yt}"
                oninput="handleCompYellTame(this.value)">
              <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                <span>Gentle (2:1)</span>
                <span>Balanced (4:1)</span>
                <span>Iron Clamp (8:1)</span>
              </div>
            </div>

            <!-- Target Output Volume (Uniform Level) Card -->
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap">
                  <span>🔊 Target Output Volume (What You Hear)</span>
                  ${renderHelpBtn('comp_target_vol')}
                </span>
                <span class="param-val" id="val-comp-tv">${tv > 0 ? '+' : ''}${tv.toFixed(1)} dB</span>
              </div>
              <input type="range" id="slider-comp-tv" class="param-slider" min="${CompressorUiConstants.MIN_TARGET_VOL_DB}" max="${CompressorUiConstants.MAX_TARGET_VOL_DB}" step="0.5" value="${tv}"
                oninput="handleCompTargetVol(this.value)">
              <div class="target-vol-pills">
                <button type="button" class="target-vol-pill ${tv === -6 ? 'active' : ''}" data-val="-6" onclick="setCompTargetVolPreset(-6)">Soft (-6 dB)</button>
                <button type="button" class="target-vol-pill ${tv === 0 ? 'active' : ''}" data-val="0" onclick="setCompTargetVolPreset(0)">Discord / Stream (0 dB)</button>
                <button type="button" class="target-vol-pill ${tv === 3 ? 'active' : ''}" data-val="3" onclick="setCompTargetVolPreset(3)">YouTube Loud (+3 dB)</button>
                <button type="button" class="target-vol-pill ${tv === 6 ? 'active' : ''}" data-val="6" onclick="setCompTargetVolPreset(6)">Max Broadcast (+6 dB)</button>
              </div>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            ${NodeLiveReadoutBuilder.compCard()}
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Threshold</span>${renderHelpBtn('comp_thresh')}</span>
                <span class="param-val" id="val-comp-thresh">${s.thresh.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_THRESH_DB}" max="${CompressorUiConstants.MAX_THRESH_DB}" step="0.1" value="${s.thresh}"
                oninput="tempState.thresh=parseFloat(this.value); document.getElementById('val-comp-thresh').innerText=parseFloat(this.value).toFixed(1)+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ratio</span>${renderHelpBtn('comp_ratio')}</span>
                <span class="param-val" id="val-comp-ratio">${s.ratio.toFixed(1)} : 1</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_RATIO}" max="${CompressorUiConstants.MAX_RATIO}" step="0.1" value="${s.ratio}"
                oninput="tempState.ratio=parseFloat(this.value); document.getElementById('val-comp-ratio').innerText=parseFloat(this.value).toFixed(1)+' : 1'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Soft Knee Width</span>${renderHelpBtn('comp_knee')}</span>
                <span class="param-val" id="val-comp-knee">${s.knee.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_KNEE_DB}" max="${CompressorUiConstants.MAX_KNEE_DB}" step="0.5" value="${s.knee}"
                oninput="tempState.knee=parseFloat(this.value); document.getElementById('val-comp-knee').innerText=parseFloat(this.value).toFixed(1)+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Attack Time</span>${renderHelpBtn('comp_attack')}</span>
                <span class="param-val" id="val-comp-att">${s.attack.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_ATTACK_MS}" max="${CompressorUiConstants.MAX_ATTACK_MS}" step="0.5" value="${s.attack}"
                oninput="tempState.attack=parseFloat(this.value); document.getElementById('val-comp-att').innerText=parseFloat(this.value).toFixed(1)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Release Time</span>${renderHelpBtn('comp_release')}</span>
                <span class="param-val" id="val-comp-rel">${s.release} ms</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_RELEASE_MS}" max="${CompressorUiConstants.MAX_RELEASE_MS}" step="5" value="${s.release}"
                oninput="tempState.release=parseInt(this.value); document.getElementById('val-comp-rel').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Makeup Gain</span>${renderHelpBtn('comp_makeup')}</span>
                <span class="param-val" id="val-comp-mk">${s.makeup > 0 ? '+' : ''}${s.makeup.toFixed(1)} dB</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_MAKEUP_DB}" max="${CompressorUiConstants.MAX_MAKEUP_DB}" step="0.5" value="${s.makeup}"
                oninput="tempState.makeup=parseFloat(this.value); document.getElementById('val-comp-mk').innerText=(parseFloat(this.value)>0?'+':'')+parseFloat(this.value).toFixed(1)+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Lookahead Buffer</span></span>
                <span class="param-val" id="val-comp-la">${compLookaheadMs.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_LOOKAHEAD_MS}" max="${CompressorUiConstants.MAX_LOOKAHEAD_MS}" step="0.5" value="${compLookaheadMs}"
                oninput="tempState.lookahead=parseFloat(this.value); document.getElementById('val-comp-la').innerText=parseFloat(this.value).toFixed(1)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Level Detector Mode</span>${renderHelpBtn('comp_detect_mode')}</span>
                <span class="param-val">${compDetMode}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${compDetMode === CompressorUiConstants.DETECT_MODE_RMS ? 'active' : ''}"
                  onclick="applyPopupToggle('detectMode', '${CompressorUiConstants.DETECT_MODE_RMS}', 'adv');">RMS Envelope (Vocal Smooth)</button>
                <button class="seg-opt-btn ${compDetMode === CompressorUiConstants.DETECT_MODE_PEAK ? 'active' : ''}"
                  onclick="applyPopupToggle('detectMode', '${CompressorUiConstants.DETECT_MODE_PEAK}', 'adv');">Peak Detector (Transient Fast)</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>RMS Integration Window</span>${renderHelpBtn('comp_rms_window')}</span>
                <span class="param-val" id="val-comp-rms-win">${compRmsWinMs.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_RMS_WINDOW_MS}" max="${CompressorUiConstants.MAX_RMS_WINDOW_MS}" step="0.5" value="${compRmsWinMs}"
                oninput="tempState.rmsWindowMs=parseFloat(this.value); document.getElementById('val-comp-rms-win').innerText=parseFloat(this.value).toFixed(1)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Sidechain High-Pass</span>${renderHelpBtn('comp_sc_hpf')}</span>
                <span class="param-val" id="val-comp-sc-hpf">${Math.round(compScHpfHz)} Hz</span>
              </div>
              <input type="range" class="param-slider" min="${CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ}" max="${CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ}" step="5" value="${compScHpfHz}"
                oninput="tempState.sidechainHpfHz=parseFloat(this.value); document.getElementById('val-comp-sc-hpf').innerText=Math.round(parseFloat(this.value))+' Hz'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Adaptive Release (PDR)</span>${renderHelpBtn('comp_auto_release')}</span>
                <span class="param-val">${compAutoRelOn ? 'On (Program-Dependent)' : 'Off (Manual)'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${compAutoRelOn ? 'active' : ''}"
                  onclick="applyPopupToggle('autoRelease', true, 'adv');">On (Adaptive)</button>
                <button class="seg-opt-btn ${!compAutoRelOn ? 'active' : ''}"
                  onclick="applyPopupToggle('autoRelease', false, 'adv');">Off (Fixed)</button>
              </div>
            </div>
          </div>`;
      }

    case 'denoise': {
      const hwTier = globalState.hardwareTier || 'high';

      // Build hardware advisory banner
      let hwBannerIcon = '🚀';
      let hwTagClass = 'tag-high';
      let hwTagLabel = 'Studio Performance · 8+ Cores';
      let hwTitle = '🚀 High-Tier Rig Detected (CPU Headroom Available)';
      let hwDesc = 'Your system has abundant multi-core CPU headroom to run studio-grade neural filtering alongside 3D games with zero dropped frames. <strong>DeepFilterNet 48kHz</strong> is prioritized for maximum vocal clarity and natural acoustic timbre.';

      if (hwTier === 'mid') {
        hwBannerIcon = '⚖️';
        hwTagClass = 'tag-mid';
        hwTagLabel = 'Mainstream Specs · 6 Cores';
        hwTitle = '⚖️ Mid-Tier PC Detected (Balanced System)';
        hwDesc = 'Your system can comfortably run <strong>DeepFilterNet</strong> for streaming or calls (~4% CPU), or switch to <strong>RNNoise (&lt;1% CPU)</strong> during competitive high-FPS esports to preserve maximum gaming frame rates.';
      } else if (hwTier === 'budget') {
        hwBannerIcon = '⚡';
        hwTagClass = 'tag-budget';
        hwTagLabel = 'Efficiency Priority · Dual/Quad Core';
        hwTitle = '⚡ Budget PC / Laptop Detected (Conserve CPU)';
        hwDesc = 'Heavy neural networks cause high CPU spikes, audio buffer underruns (crackling), and game micro-stutters on budget processors. <strong>RNNoise (&lt;1% CPU)</strong> is strongly recommended for smooth gameplay and zero audio latency.';
      }

      const hwBannerHtml = `
        <div class="denoise-hw-banner banner-${hwTier}">
          <div class="hw-banner-icon">${hwBannerIcon}</div>
          <div class="hw-banner-body">
            <div class="hw-banner-title">
              <span>${hwTitle}</span>
              <span class="hw-tag ${hwTagClass}">${hwTagLabel}</span>
            </div>
            <div class="hw-banner-desc">${hwDesc}</div>
          </div>
        </div>
      `;

      // Build adaptive model dropdown options based on hardware tier
      let modelOptionsHtml = '';
      if (hwTier === 'high') {
        modelOptionsHtml = `
          <option value="DeepFilterNet" ${s.model === 'DeepFilterNet' ? 'selected' : ''}>DeepFilterNet — Full 48kHz Studio Quality ★ RECOMMENDED FOR YOUR SYSTEM</option>
          <option value="RNNoise" ${s.model === 'RNNoise' ? 'selected' : ''}>RNNoise — Gaming Low-CPU (&lt;1% CPU fallback)</option>
          <option value="Off" ${s.model === 'Off' ? 'selected' : ''}>Off / Passthrough (Untouched Raw Audio)</option>
        `;
      } else if (hwTier === 'mid') {
        modelOptionsHtml = `
          <option value="DeepFilterNet" ${s.model === 'DeepFilterNet' ? 'selected' : ''}>DeepFilterNet — Full 48kHz Studio Quality (Best for Streaming & Meetings)</option>
          <option value="RNNoise" ${s.model === 'RNNoise' ? 'selected' : ''}>RNNoise — Ultra-Low CPU (&lt;1% CPU, Best for High-FPS Esports)</option>
          <option value="Off" ${s.model === 'Off' ? 'selected' : ''}>Off / Passthrough</option>
        `;
      } else { // budget
        modelOptionsHtml = `
          <option value="RNNoise" ${s.model === 'RNNoise' ? 'selected' : ''}>RNNoise — Gaming Low-CPU (&lt;1% CPU) ★ RECOMMENDED FOR YOUR SYSTEM</option>
          <option value="DeepFilterNet" ${s.model === 'DeepFilterNet' ? 'selected' : ''}>DeepFilterNet — Studio Quality ⚠️ High CPU Warning (May cause frame drops in games)</option>
          <option value="Off" ${s.model === 'Off' ? 'selected' : ''}>Off / Passthrough</option>
        `;
      }

      // Build dynamic engine guidance hint box
      let engineHintHtml = '';
      if (s.model === 'DeepFilterNet') {
        if (hwTier === 'high') {
          engineHintHtml = `✨ <strong>Studio Broadcast Active:</strong> Full-spectrum 48kHz neural suppression removes fans, AC hum, and mechanical keyboard clicks without muffling speech timbre. CPU load is negligible on your high-tier rig (~2%).`;
        } else if (hwTier === 'mid') {
          engineHintHtml = `🎙️ <strong>Studio Quality Active:</strong> Full 48kHz suppression running at ~4% background CPU. If you play highly CPU-bound competitive games (Valorant, CS2), toggle to RNNoise to maximize FPS.`;
        } else {
          engineHintHtml = `⚠️ <strong>High CPU Warning:</strong> DeepFilterNet uses heavy convolutional neural layers (~12–15% CPU load on budget processors). This may cause audio crackles, robotic buffer dropouts, or game FPS drops on lower-spec hardware. Recommended for podcasts or quiet recording tasks only.`;
        }
      } else if (s.model === 'RNNoise') {
        if (hwTier === 'high') {
          engineHintHtml = `⚡ <strong>Lightweight Fallback:</strong> Fast recurrent neural network using negligible CPU (&lt;0.5%). Note: audio is band-limited to 16kHz internally. DeepFilterNet is recommended for your rig for higher 48kHz clarity.`;
        } else if (hwTier === 'mid') {
          engineHintHtml = `🎮 <strong>Esports Performance Active:</strong> Consumes &lt;1% CPU, guaranteeing zero impact on game framerates while eliminating mechanical keyboard clatter and fan noise.`;
        } else {
          engineHintHtml = `🛡️ <strong>Optimal Efficiency Active:</strong> Consumes &lt;1% CPU with sub-millisecond inference time. Prevents audio buffer underruns, keeps CPU temperatures cool, and preserves 100% of CPU for game performance.`;
        }
      } else {
        engineHintHtml = `🔇 <strong>Bypassed:</strong> No AI noise filtering applied. Clean acoustic environment assumed.`;
      }

      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="denoise-hw-advisory-card">
              ${hwBannerHtml}
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Background Noise Removal Engine</span>${renderHelpBtn('denoise_model')}</span>
              </div>
              <select class="form-select" id="denoise-engine-select" onchange="handleDenoiseModelChange(this.value)">
                ${modelOptionsHtml}
              </select>
              <div class="denoise-engine-hint" id="denoise-engine-hint">
                ${engineHintHtml}
              </div>
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Noise Suppression Strength</span>${renderHelpBtn('denoise_limit')}</span>
                <span class="param-val" id="val-denoise-lim">${s.limit} dB</span>
              </div>
              <input type="range" class="param-slider" min="12" max="45" step="1" value="${s.limit}"
                oninput="tempState.limit=parseInt(this.value); document.getElementById('val-denoise-lim').innerText=this.value+' dB'">
              <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
                <span>Subtle (12 dB)</span>
                <span>Balanced (28 dB)</span>
                <span>Maximum (45 dB)</span>
              </div>
            </div>
          </div>`;
      } else {
        // Advanced Mode
        let precisionOptionsHtml = '';
        if (hwTier === 'high') {
          precisionOptionsHtml = `
            <option value="float32" ${s.quality === 'float32' ? 'selected' : ''}>Float32 (Studio Uncompressed) ★ Recommended</option>
            <option value="int8" ${s.quality === 'int8' ? 'selected' : ''}>Int8 Quantized (40% Lower CPU)</option>
          `;
        } else if (hwTier === 'budget') {
          precisionOptionsHtml = `
            <option value="int8" ${s.quality === 'int8' ? 'selected' : ''}>Int8 Quantized (40% Lower CPU) ★ Recommended for Budget</option>
            <option value="float32" ${s.quality === 'float32' ? 'selected' : ''}>Float32 (Studio Uncompressed — Higher CPU)</option>
          `;
        } else {
          precisionOptionsHtml = `
            <option value="float32" ${s.quality === 'float32' ? 'selected' : ''}>Float32 (Studio Uncompressed)</option>
            <option value="int8" ${s.quality === 'int8' ? 'selected' : ''}>Int8 Quantized (Lower CPU)</option>
          `;
        }

        let hopOptionsHtml = '';
        if (hwTier === 'budget') {
          hopOptionsHtml = `
            <option value="20 ms (960 spl)" ${s.hopSize && s.hopSize.includes('20') ? 'selected' : ''}>20 ms (960 samples) — Power Saver ★ Recommended for Budget</option>
            <option value="10 ms (480 spl)" ${s.hopSize && s.hopSize.includes('10') ? 'selected' : ''}>10 ms (480 samples) — Ultra Low Latency (Higher Interrupts)</option>
          `;
        } else {
          hopOptionsHtml = `
            <option value="10 ms (480 spl)" ${s.hopSize && s.hopSize.includes('10') ? 'selected' : ''}>10 ms (480 samples) — Ultra Low Latency ★ Recommended</option>
            <option value="20 ms (960 spl)" ${s.hopSize && s.hopSize.includes('20') ? 'selected' : ''}>20 ms (960 samples) — Power Saver</option>
          `;
        }

        return `
          ${presetBar}
          <div class="param-grid">
            <div class="denoise-hw-advisory-card">
              ${hwBannerHtml}
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>AI Model Architecture</span>${renderHelpBtn('denoise_model')}</span>
              </div>
              <select class="form-select" id="denoise-engine-select" onchange="handleDenoiseModelChange(this.value)">
                ${modelOptionsHtml}
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Sampling Quality / Precision</span>${renderHelpBtn('denoise_quality')}</span>
              </div>
              <select class="form-select" onchange="tempState.quality=this.value">
                ${precisionOptionsHtml}
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Inference Chunk / Hop Size</span>${renderHelpBtn('denoise_hop')}</span>
              </div>
              <select class="form-select" onchange="tempState.hopSize=this.value">
                ${hopOptionsHtml}
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Noise Profiler Sample Length</span>${renderHelpBtn('denoise_sample_len')}</span>
              </div>
              <select class="form-select" onchange="tempState.sampleLength=this.value">
                <option value="2 seconds" ${s.sampleLength && s.sampleLength.includes('2') ? 'selected' : ''}>2 Seconds (Quick Room Sample)</option>
                <option value="5 seconds" ${s.sampleLength && s.sampleLength.includes('5') ? 'selected' : ''}>5 Seconds (Recommended Standard)</option>
                <option value="10 seconds" ${s.sampleLength && s.sampleLength.includes('10') ? 'selected' : ''}>10 Seconds (Deep Room Calibration)</option>
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>VAD Speech Threshold</span>${renderHelpBtn('denoise_vad')}</span>
                <span class="param-val" id="val-vad">${s.vadThresh.toFixed(2)}</span>
              </div>
              <input type="range" class="param-slider" min="0.1" max="0.9" step="0.05" value="${s.vadThresh}"
                oninput="tempState.vadThresh=parseFloat(this.value); document.getElementById('val-vad').innerText=this.value">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Max Suppression Limit</span>${renderHelpBtn('denoise_limit')}</span>
                <span class="param-val" id="val-denoise-lim">${s.limit} dB</span>
              </div>
              <input type="range" class="param-slider" min="6" max="60" step="1" value="${s.limit}"
                oninput="tempState.limit=parseInt(this.value); document.getElementById('val-denoise-lim').innerText=this.value+' dB'">
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="denoise-engine-hint" id="denoise-engine-hint">
                ${engineHintHtml}
              </div>
            </div>
          </div>`;
      }
    }

    case 'hpf':
      if (!isAdv) {
        return `
          ${presetBar}
          <div style="display:flex; flex-direction:column; gap:14px;">
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Desk Rumble & Plosive Filter</span>${renderHelpBtn('hpf_cutoff')}</span>
                <span class="param-val" id="val-hpf-basic">${s.cutoff} Hz</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${s.cutoff === 65 ? 'active' : ''}"
                  onclick="tempState.cutoff=65; setNodeConfigMode('basic');">Gentle (65 Hz)</button>
                <button class="seg-opt-btn ${s.cutoff === 85 ? 'active' : ''}"
                  onclick="tempState.cutoff=85; setNodeConfigMode('basic');">Standard (85 Hz)</button>
                <button class="seg-opt-btn ${s.cutoff === 110 ? 'active' : ''}"
                  onclick="tempState.cutoff=110; setNodeConfigMode('basic');">Heavy Bump Cut (110 Hz)</button>
              </div>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div style="display: flex; gap: 18px;">
            <div style="flex: 1; height: 140px; background: #090b10; border-radius: 6px; border: 1px solid var(--border);">
              <canvas id="hpf-canvas" style="width: 100%; height: 100%; display: block;"></canvas>
            </div>
            <div style="width: 260px; display: flex; flex-direction: column; gap: 12px;">
              <div class="param-card">
                <div class="param-label-row">
                  <span class="param-name-wrap"><span>Cutoff Frequency</span>${renderHelpBtn('hpf_cutoff')}</span>
                  <span class="param-val" id="val-hpf-cut">${s.cutoff} Hz</span>
                </div>
                <input type="range" class="param-slider" min="20" max="300" step="5" value="${s.cutoff}"
                  oninput="tempState.cutoff=parseInt(this.value); document.getElementById('val-hpf-cut').innerText=this.value+' Hz'; drawHpfCurve(tempState.cutoff);">
              </div>
              <div class="param-card">
                <div class="param-label-row">
                  <span class="param-name-wrap"><span>Filter Slope</span>${renderHelpBtn('hpf_slope')}</span>
                </div>
                <select class="form-select" onchange="tempState.slope=this.value">
                  <option value="6 dB/oct" ${s.slope === '6 dB/oct' ? 'selected' : ''}>6 dB/oct (1st Order Gentle)</option>
                  <option value="12 dB/oct" ${s.slope === '12 dB/oct' ? 'selected' : ''}>12 dB/oct (2nd Order Standard)</option>
                  <option value="18 dB/oct" ${s.slope === '18 dB/oct' ? 'selected' : ''}>18 dB/oct (3rd Order)</option>
                  <option value="24 dB/oct" ${s.slope === '24 dB/oct' ? 'selected' : ''}>24 dB/oct (4th Order Brickwall)</option>
                </select>
              </div>
              <div class="param-card">
                <div class="param-label-row">
                  <span class="param-name-wrap"><span>Q Resonance Factor</span>${renderHelpBtn('hpf_q')}</span>
                  <span class="param-val" id="val-hpf-q">${s.qFactor.toFixed(3)}</span>
                </div>
                <input type="range" class="param-slider" min="0.5" max="2.0" step="0.05" value="${s.qFactor}"
                  oninput="tempState.qFactor=parseFloat(this.value); document.getElementById('val-hpf-q').innerText=this.value">
              </div>
            </div>
          </div>`;
      }

    case 'eq':
      const isAdvMode = mode === 'adv';
      const count = s.bandCount || (s.gains ? s.gains.length : 10);
      const freqs = (s.frequencies && s.frequencies.length === count) ? s.frequencies : generateLogFrequencies(count);
      const curveType = s.curveType || 'bezier';
      const isHorizLocked = (s.lockHorizontal !== false);
      const isVertLocked = !!s.lockVertical;
      return `
        ${presetBar}
        <div class="eq-box-wrap">
          <div class="eq-top-controls-bar">
            <div class="eq-title-info">
              <span class="eq-main-title">
                <span>Graphic EQ & RTA Spectrum</span>
                ${renderHelpBtn('eq_faders')}
              </span>
              <div class="eq-band-count-group">
                <label class="eq-band-label">Bands:</label>
                <input type="text" inputmode="numeric" pattern="[0-9]*" class="eq-band-input" value="${count}"
                  title="Type number of EQ bands (3 to 32)"
                  onfocus="this.select()"
                  onchange="changeEqBandCount(this.value)"
                  onkeydown="if(event.key==='Enter')this.blur()">
                <div class="eq-quick-chips">
                  ${[7, 10, 15].map(n => `
                    <button class="eq-chip-btn ${count === n ? 'active' : ''}" onclick="changeEqBandCount(${n})">${n}</button>
                  `).join('')}
                </div>
              </div>
            </div>

            <div class="eq-top-actions">
              ${isAdvMode ? `
                <div class="eq-curve-select-wrap">
                  <label class="eq-curve-label" title="Interpolation curve algorithm between EQ band points">Curve:</label>
                  <select class="eq-curve-select" onchange="setEqCurveType(this.value)">
                    <option value="bezier" ${curveType === 'bezier' ? 'selected' : ''}>Cubic Bezier (Catmull-Rom)</option>
                    <option value="bspline" ${curveType === 'bspline' ? 'selected' : ''}>Uniform B-Spline</option>
                    <option value="pchip" ${curveType === 'pchip' ? 'selected' : ''}>Monotone Spline (PCHIP)</option>
                    <option value="polyline" ${curveType === 'polyline' ? 'selected' : ''}>Polyline (Linear)</option>
                  </select>
                </div>
                <div class="eq-lock-group">
                  <button id="btn-eq-lock-freq" class="eq-toggle-btn ${isHorizLocked ? 'locked' : 'unlocked'}"
                    onclick="toggleEqHorizontalLock()"
                    title="${isHorizLocked ? 'Horizontal frequency dragging is LOCKED (Hz positions protected). Click to unlock horizontal movement.' : 'Horizontal frequency dragging is UNLOCKED (free dragging between neighbors). Click to lock.'}">
                    ${isHorizLocked ? '🔒 Lock Freq (↔)' : '🔓 Free Freq (↔)'}
                  </button>
                  <button id="btn-eq-lock-gain" class="eq-toggle-btn ${isVertLocked ? 'locked' : ''}"
                    onclick="toggleEqVerticalLock()"
                    title="${isVertLocked ? 'Vertical gain dragging is LOCKED. Click to unlock gain adjustment.' : 'Vertical gain dragging is ENABLED. Click to lock gain.'}">
                    ${isVertLocked ? '🔒 Lock Gain (↕)' : '↕ Gain Free'}
                  </button>
                </div>
                <button class="btn-adv-reset-log" onclick="resetEqFrequenciesToLog()" title="Reset all band frequencies to standard logarithmic octave distribution">
                  ↺ Reset Spacing
                </button>
              ` : `
                <div class="eq-lock-group">
                  <span class="eq-toggle-status-badge" title="Basic Mode: Frequencies are fixed at standard logarithmic intervals. Switch to Advanced Mode to drag or customize frequencies.">
                    🔒 Freq Fixed (Log)
                  </span>
                  <button id="btn-eq-lock-gain" class="eq-toggle-btn ${isVertLocked ? 'locked' : ''}"
                    onclick="toggleEqVerticalLock()"
                    title="${isVertLocked ? 'Vertical gain dragging is LOCKED. Click to unlock gain adjustment.' : 'Vertical gain dragging is ENABLED. Click to lock gain.'}">
                    ${isVertLocked ? '🔒 Lock Gain (↕)' : '↕ Gain Free'}
                  </button>
                </div>
                <div style="display:flex; align-items:center; gap:8px; font-size:10px;">
                  <span style="color:#7892b4; font-weight:600;">Post-EQ Live Spectrum</span>
                </div>
              `}
            </div>
          </div>

          <div class="eq-canvas-box">
            <canvas id="eq-canvas" style="width: 100%; height: 100%; display: block;"></canvas>
          </div>

          <div class="eq-faders-row">
            ${freqs.map((f, i) => {
        const g = s.gains[i] !== undefined ? s.gains[i] : 0;
        const isLow = g <= -15;
        const isHigh = g >= 15;
        const isExtreme = isLow || isHigh;
        const badgeClass = isLow ? 'badge-lp' : (isHigh ? 'badge-hp' : '');
        const badgeText = isLow ? 'LP' : (isHigh ? 'HP' : '');
        const sliderClass = `fader-slider-v ${isLow ? 'is-extreme-low' : (isHigh ? 'is-extreme-high' : '')}`;
        const valClass = `fader-val-input ${isExtreme ? 'val-extreme' : ''}`;
        const lblClass = `fader-lbl ${isExtreme ? 'lbl-extreme' : ''}`;

        const freqElement = isAdvMode ? `
                <input type="text" class="fader-freq-input ${isExtreme ? 'lbl-extreme' : ''}" value="${formatHz(f)}"
                  title="Advanced Mode: Click to type exact frequency in Hz or kHz (e.g. 80Hz, 1.2k)"
                  onfocus="onEqFreqFocus(this)"
                  onblur="onEqFreqBlur(${i}, this)"
                  onkeydown="onEqFreqKeydown(event, ${i}, this)">
              ` : `
                <span class="${lblClass}" title="${f} Hz">${formatHz(f)}</span>
              `;

        return `
                <div class="fader-col">
                  <span class="fader-filter-badge ${badgeClass}" id="eq-badge-${i}">${badgeText}</span>
                  <input type="range" id="eq-slider-${i}" class="${sliderClass}" min="-15" max="15" step="0.1" value="${g}"
                    oninput="handleEqFaderInput(${i}, this.value)">
                  <input type="text" id="eq-val-${i}" class="${valClass}" value="${g > 0 ? '+' : ''}${g.toFixed(1)}"
                    title="Click to type exact dB value (-15 to +15)"
                    onfocus="onEqValFocus(this)"
                    onblur="onEqValBlur(${i}, this)"
                    onkeydown="onEqValKeydown(event, ${i}, this)">
                  ${freqElement}
                </div>
              `;
      }).join('')}
          </div>
        </div>`;

    case 'limiter':
      const ceil = s.ceiling !== undefined ? s.ceiling : LimiterUiConstants.DEFAULT_CEILING_DB;
      const rMode = s.reactionMode || (s.release <= LimiterUiConstants.FAST_RELEASE_MS + 5 ? 'fast' : 'smooth');
      const limRelease = typeof s.release === 'number' ? s.release : LimiterUiConstants.DEFAULT_RELEASE_MS;
      const limLookahead = typeof s.lookahead === 'number' ? s.lookahead : LimiterUiConstants.DEFAULT_LOOKAHEAD_MS;
      const limHoldMs = typeof s.holdMs === 'number' ? s.holdMs : LimiterUiConstants.DEFAULT_HOLD_MS;
      const limTruePeak = s.truePeak !== false;
      const limAutoRel = s.autoRelease !== false;
      const limReactionLabel = rMode === LimiterUiConstants.REACTION_FAST
        ? `Instant (${LimiterUiConstants.FAST_RELEASE_MS.toFixed(0)} ms)`
        : `Smooth (${LimiterUiConstants.SMOOTH_RELEASE_MS.toFixed(0)} ms)`;
      const limChipsHtml = LimiterPresetUiCatalog.CEILING_CHIPS.map(chip => `
                <button type="button" class="target-vol-pill lim-chip-btn ${ceil === chip.db ? 'active' : ''}" data-val="${chip.db}" onclick="setLimiterCeilingPreset(${chip.db})">${chip.label}</button>`).join('');
      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            <!-- Scream Guard Brickwall Visualizer Card -->
            <div class="scream-guard-card">
              <div class="normalizer-header">
                <span class="normalizer-title">
                  <span>🛡️ Brickwall Peak & Scream Guard</span>
                  ${renderHelpBtn('lim_ceiling')}
                </span>
                <span class="scream-blocked-badge" id="scream-blocked-badge">
                  <span id="scream-blocked-icon">●</span> <span id="scream-blocked-text">Ceiling Protected</span>
                </span>
              </div>
              <div class="scream-meter-lane">
                <div class="scream-live-bar" id="scream-live-bar"></div>
                <div class="scream-ceiling-marker" id="scream-ceiling-marker" style="left: ${LimiterUiConstants.dbToMeterPct(ceil).toFixed(1)}%;">
                  <div class="scream-ceiling-tag">${ceil.toFixed(1)} dBFS</div>
                </div>
              </div>
              <div class="normalizer-telemetry-row">
                <div class="telem-pill pill-target">
                  <span>Scream Ceiling:</span>
                  <strong id="telem-lim-ceil">${ceil.toFixed(1)} dBFS</strong>
                </div>
                <div class="telem-pill pill-whisper">
                  <span>Lookahead:</span>
                  <strong id="telem-lim-la">${limLookahead.toFixed(1)} ms (Zero Clip)</strong>
                </div>
                <div class="telem-pill pill-scream">
                  <span>Ear Protection:</span>
                  <strong>100% Guaranteed</strong>
                </div>
              </div>
            </div>

            ${NodeLiveReadoutBuilder.limiterCard()}

            <!-- Maximum Scream Ceiling -->
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap">
                  <span>🛑 Maximum Scream Ceiling</span>
                  ${renderHelpBtn('lim_ceiling')}
                </span>
                <span class="param-val" id="val-lim-ceil">${ceil.toFixed(1)} dBFS</span>
              </div>
              <input type="range" id="slider-lim-ceil" class="param-slider" min="${LimiterUiConstants.MIN_CEILING_DB}" max="${LimiterUiConstants.MAX_CEILING_DB}" step="0.1" value="${ceil}"
                oninput="handleLimiterCeiling(this.value)">
              <div class="target-vol-pills">${limChipsHtml}
              </div>
            </div>

            <!-- Scream Reaction Speed -->
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap">
                  <span>⚡ Yell Clamp Reaction & Recovery</span>
                  ${renderHelpBtn('lim_reaction')}
                </span>
                <span class="param-val" id="val-lim-reaction">${limReactionLabel}</span>
              </div>
              <div class="lim-reaction-group">
                <button type="button" class="lim-reaction-btn ${rMode === LimiterUiConstants.REACTION_FAST ? 'active' : ''}" data-mode="${LimiterUiConstants.REACTION_FAST}" onclick="setLimiterReaction('${LimiterUiConstants.REACTION_FAST}')">
                  ⚡ Fast (Gaming / Screams)
                </button>
                <button type="button" class="lim-reaction-btn ${rMode === LimiterUiConstants.REACTION_SMOOTH ? 'active' : ''}" data-mode="${LimiterUiConstants.REACTION_SMOOTH}" onclick="setLimiterReaction('${LimiterUiConstants.REACTION_SMOOTH}')">
                  🎙️ Smooth (Radio / Podcast)
                </button>
              </div>
              <div style="font-size:9.5px; color:var(--text-dim); margin-top:6px; line-height:1.4;">
                ${rMode === LimiterUiConstants.REACTION_FAST ? 'Instantly resets after a loud yell so following quiet words are not swallowed.' : 'Gently fades out after sustained loud speech for seamless radio tone.'}
              </div>
            </div>
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            ${NodeLiveReadoutBuilder.limiterCard()}
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Ceiling</span>${renderHelpBtn('lim_ceiling')}</span>
                <span class="param-val" id="val-lim-ceil">${ceil.toFixed(1)} dBFS</span>
              </div>
              <input type="range" class="param-slider" min="${LimiterUiConstants.MIN_CEILING_DB}" max="${LimiterUiConstants.MAX_CEILING_DB}" step="0.1" value="${ceil}"
                oninput="tempState.ceiling=parseFloat(this.value); document.getElementById('val-lim-ceil').innerText=parseFloat(this.value).toFixed(1)+' dBFS'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Release Time</span>${renderHelpBtn('lim_release')}</span>
                <span class="param-val" id="val-lim-rel">${limRelease} ms</span>
              </div>
              <input type="range" class="param-slider" min="${LimiterUiConstants.MIN_RELEASE_MS}" max="${LimiterUiConstants.MAX_RELEASE_MS}" step="5" value="${limRelease}"
                oninput="tempState.release=parseFloat(this.value); document.getElementById('val-lim-rel').innerText=parseFloat(this.value).toFixed(0)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Lookahead Buffer</span>${renderHelpBtn('lim_lookahead')}</span>
                <span class="param-val" id="val-lim-la">${limLookahead.toFixed(1)} ms</span>
              </div>
              <input type="range" class="param-slider" min="${LimiterUiConstants.MIN_LOOKAHEAD_MS}" max="${LimiterUiConstants.MAX_LOOKAHEAD_MS}" step="0.1" value="${limLookahead}"
                oninput="tempState.lookahead=parseFloat(this.value); document.getElementById('val-lim-la').innerText=parseFloat(this.value).toFixed(1)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Peak Hold Time</span>${renderHelpBtn('lim_hold')}</span>
                <span class="param-val" id="val-lim-hold">${limHoldMs.toFixed(2)} ms</span>
              </div>
              <input type="range" class="param-slider" min="${LimiterUiConstants.MIN_HOLD_MS}" max="${LimiterUiConstants.MAX_HOLD_MS}" step="0.05" value="${limHoldMs}"
                oninput="tempState.holdMs=parseFloat(this.value); document.getElementById('val-lim-hold').innerText=parseFloat(this.value).toFixed(2)+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>True-Peak 4× ISP Guard</span>${renderHelpBtn('lim_true_peak')}</span>
                <span class="param-val">${limTruePeak ? 'Enabled' : 'Sample Only'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${limTruePeak ? 'active' : ''}"
                  onclick="applyPopupToggle('truePeak', true, 'adv');">True-Peak On</button>
                <button class="seg-opt-btn ${!limTruePeak ? 'active' : ''}"
                  onclick="applyPopupToggle('truePeak', false, 'adv');">Off</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Adaptive Release (PDR)</span>${renderHelpBtn('lim_auto_release')}</span>
                <span class="param-val">${limAutoRel ? 'On (Program-Dependent)' : 'Off (Manual)'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${limAutoRel ? 'active' : ''}"
                  onclick="applyPopupToggle('autoRelease', true, 'adv');">On (Adaptive)</button>
                <button class="seg-opt-btn ${!limAutoRel ? 'active' : ''}"
                  onclick="applyPopupToggle('autoRelease', false, 'adv');">Off (Fixed)</button>
              </div>
            </div>
          </div>`;
      }

    case 'aec': {
      const cancelLoop = s.cancelSpeakerLoop !== false;
      const dereverbOn = Boolean(s.dereverbEnabled);
      const delayMode = s.delayMode === 'manual' ? 'manual' : 'auto';
      const divGuard = s.divergenceGuard !== false;
      const aecStr = typeof s.aecStrength === 'number' ? s.aecStrength : 75;
      const derevStr = typeof s.dereverbStrength === 'number' ? s.dereverbStrength : 45;
      const tailMs = typeof s.tailMs === 'number' ? s.tailMs : 128;
      const manDelayMs = typeof s.manualDelayMs === 'number' ? s.manualDelayMs : 45;
      const stepSz = typeof s.stepSize === 'number' ? s.stepSize : 0.45;
      const dtdSens = typeof s.dtdSensitivity === 'number' ? s.dtdSensitivity : 0.55;
      const resDb = typeof s.resDepthDb === 'number' ? s.resDepthDb : 18;
      const floorDb = typeof s.gainFloorDb === 'number' ? s.gainFloorDb : -24;
      const rt60Ms = typeof s.roomRt60Ms === 'number' ? s.roomRt60Ms : 450;
      const earlyMs = typeof s.earlyReflectMs === 'number' ? s.earlyReflectMs : 32;
      const refDev = typeof s.refDevice === 'string' && s.refDevice ? s.refDevice : 'default';

      const outputs = (window.phase2Bridge && Array.isArray(window.phase2Bridge.playbackOutputs))
        ? window.phase2Bridge.playbackOutputs
        : [];
      const refOptionsHtml = [
        `<option value="default" ${refDev === 'default' ? 'selected' : ''}>Windows Default Playback Speakers (Auto)</option>`,
        ...outputs.map(dev => {
          const id = String(dev.endpoint_id || dev.id || '');
          const name = String(dev.name || id);
          const rateVal = Number(dev.sample_rate || 48000);
          const rateTxt = `${(rateVal / 1000).toFixed(rateVal % 1000 === 0 ? 0 : 1)} kHz`;
          const star = dev.is_default ? ' ★' : '';
          return `<option value="${id}" ${refDev === id ? 'selected' : ''}>${name} (${rateTxt})${star}</option>`;
        })
      ].join('');

      const diagCardHtml = `
        <div class="aec-diag-card">
          <div class="aec-diag-header">
            <span>📡 Live Speaker Loopback &amp; Echo Telemetry</span>
            <span class="diag-led" id="aec-diag-loop-led">LOOP IDLE</span>
          </div>
          <div class="aec-diag-grid">
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Loopback Level</span></span>
              <span class="aec-diag-pill-val" id="aec-diag-loopback">-120.0 dBFS</span>
            </div>
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Auto Delay</span></span>
              <span class="aec-diag-pill-val" id="aec-diag-delay">-- ms · SEARCHING</span>
            </div>
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Echo Return Loss (ERLE)</span></span>
              <span class="aec-diag-pill-val" id="aec-diag-erle">0.0 dB</span>
            </div>
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Double-Talk Detector</span></span>
              <span class="diag-led" id="aec-diag-dtd">STANDBY (NO SPEAKER REF)</span>
            </div>
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Howl Guard</span></span>
              <span class="diag-led" id="aec-diag-howl">CLEAR</span>
            </div>
            <div class="aec-diag-pill">
              <span class="aec-diag-pill-label"><span>Room Dereverb</span></span>
              <span class="aec-diag-pill-val" id="aec-diag-dereverb">-0.0 dB</span>
            </div>
          </div>
          <div class="aec-diag-actions">
            <button type="button" class="btn-echo-burst" id="btn-aec-echo-burst" onclick="toggleAecEchoTestBurst()">
              🔊 Play Speaker Echo Test Burst
            </button>
            <span style="font-size:10px; color:var(--text-dim);">Plays 2.5s speech-band burst to speakers so WASAPI loopback &amp; ERLE can be verified live.</span>
          </div>
        </div>`;

      const monitorLoopAdvisory = (cancelLoop && window.phase2Bridge && window.phase2Bridge.monitorEnabled)
        ? `<div class="aec-loop-warning" id="aec-loop-warning">
             <span>⚠️</span>
             <span><strong>Heads up:</strong> Live Browser Monitor routes your mic to Windows speakers, which WASAPI loopback hears as echo. Use headphones or A/B Recording to test speaker AEC cleanly.</span>
           </div>`
        : '';

      if (!isAdv) {
        return `
          ${presetBar}
          <div class="param-grid">
            ${monitorLoopAdvisory}
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Cancel Speakers Feedback Loop</span>${renderHelpBtn('aec_loop')}</span>
                <span class="param-val">${cancelLoop ? 'Loopback AEC Active' : 'Speaker Loop Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${cancelLoop ? 'active' : ''}"
                  onclick="applyPopupToggle('cancelSpeakerLoop', true, 'basic');">ON — Cancel Speaker Echo</button>
                <button class="seg-opt-btn ${!cancelLoop ? 'active' : ''}"
                  onclick="applyPopupToggle('cancelSpeakerLoop', false, 'basic');">OFF — Headphones Only</button>
              </div>
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Speaker Loopback Reference Device</span>${renderHelpBtn('aec_ref_device')}</span>
              </div>
              <select class="form-select" id="aec-ref-device-select"
                onchange="tempState.refDevice=this.value; if(window.phase2Bridge){window.phase2Bridge.syncLoopbackDevice(this.value, Boolean(tempState.cancelSpeakerLoop));}">
                ${refOptionsHtml}
              </select>
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>AEC Cancellation Strength</span>${renderHelpBtn('aec_strength')}</span>
                <span class="param-val" id="val-aec-strength">${aecStr}%</span>
              </div>
              <input type="range" class="param-slider" min="0" max="100" step="1" value="${aecStr}"
                oninput="handleAecStrengthInput(this.value)">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Room Echo / Dereverb</span>${renderHelpBtn('aec_dereverb')}</span>
                <span class="param-val">${dereverbOn ? 'On' : 'Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${dereverbOn ? 'active' : ''}"
                  onclick="applyPopupToggle('dereverbEnabled', true, 'basic');">On (Dry Room)</button>
                <button class="seg-opt-btn ${!dereverbOn ? 'active' : ''}"
                  onclick="applyPopupToggle('dereverbEnabled', false, 'basic');">Off</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Dereverb Strength</span>${renderHelpBtn('aec_dereverb')}</span>
                <span class="param-val" id="val-aec-dereverb-str">${derevStr}%</span>
              </div>
              <input type="range" class="param-slider" min="0" max="100" step="1" value="${derevStr}"
                oninput="tempState.dereverbStrength=parseFloat(this.value); document.getElementById('val-aec-dereverb-str').innerText=this.value+'%'">
            </div>
            ${diagCardHtml}
          </div>`;
      } else {
        return `
          ${presetBar}
          <div class="param-grid">
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Cancel Speakers Feedback Loop</span>${renderHelpBtn('aec_loop')}</span>
                <span class="param-val">${cancelLoop ? 'On' : 'Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${cancelLoop ? 'active' : ''}"
                  onclick="applyPopupToggle('cancelSpeakerLoop', true, 'adv');">On</button>
                <button class="seg-opt-btn ${!cancelLoop ? 'active' : ''}"
                  onclick="applyPopupToggle('cancelSpeakerLoop', false, 'adv');">Off</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Speaker Loopback Endpoint</span>${renderHelpBtn('aec_ref_device')}</span>
              </div>
              <select class="form-select" id="aec-ref-device-select"
                onchange="tempState.refDevice=this.value; if(window.phase2Bridge){window.phase2Bridge.syncLoopbackDevice(this.value, Boolean(tempState.cancelSpeakerLoop));}">
                ${refOptionsHtml}
              </select>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>AEC Cancellation Strength</span>${renderHelpBtn('aec_strength')}</span>
                <span class="param-val" id="val-aec-strength">${aecStr}%</span>
              </div>
              <input type="range" class="param-slider" min="0" max="100" step="1" value="${aecStr}"
                oninput="tempState.aecStrength=parseFloat(this.value); document.getElementById('val-aec-strength').innerText=this.value+'%'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Adaptive Tail Length</span>${renderHelpBtn('aec_tail')}</span>
                <span class="param-val" id="val-aec-tail">${tailMs} ms</span>
              </div>
              <input type="range" class="param-slider" min="32" max="256" step="8" value="${tailMs}"
                oninput="tempState.tailMs=parseFloat(this.value); document.getElementById('val-aec-tail').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Delay Alignment Mode</span>${renderHelpBtn('aec_delay')}</span>
                <span class="param-val">${delayMode === 'auto' ? 'Auto (GCC-PHAT)' : 'Manual'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${delayMode === 'auto' ? 'active' : ''}"
                  onclick="applyPopupToggle('delayMode', 'auto', 'adv');">Auto</button>
                <button class="seg-opt-btn ${delayMode === 'manual' ? 'active' : ''}"
                  onclick="applyPopupToggle('delayMode', 'manual', 'adv');">Manual</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Manual Delay Offset</span>${renderHelpBtn('aec_delay')}</span>
                <span class="param-val" id="val-aec-manual-delay">${manDelayMs} ms</span>
              </div>
              <input type="range" class="param-slider" min="0" max="250" step="1" value="${manDelayMs}"
                oninput="tempState.manualDelayMs=parseFloat(this.value); document.getElementById('val-aec-manual-delay').innerText=this.value+' ms'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>PBFDAF Step Size (μ)</span>${renderHelpBtn('aec_step')}</span>
                <span class="param-val" id="val-aec-step">${stepSz.toFixed(2)}</span>
              </div>
              <input type="range" class="param-slider" min="0.05" max="0.85" step="0.05" value="${stepSz}"
                oninput="tempState.stepSize=parseFloat(this.value); document.getElementById('val-aec-step').innerText=parseFloat(this.value).toFixed(2)">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Double-Talk Sensitivity</span>${renderHelpBtn('aec_dtd')}</span>
                <span class="param-val" id="val-aec-dtd">${dtdSens.toFixed(2)}</span>
              </div>
              <input type="range" class="param-slider" min="0.10" max="0.90" step="0.05" value="${dtdSens}"
                oninput="tempState.dtdSensitivity=parseFloat(this.value); document.getElementById('val-aec-dtd').innerText=parseFloat(this.value).toFixed(2)">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Residual Echo Suppression</span>${renderHelpBtn('aec_res')}</span>
                <span class="param-val" id="val-aec-res">${resDb} dB</span>
              </div>
              <input type="range" class="param-slider" min="0" max="36" step="1" value="${resDb}"
                oninput="tempState.resDepthDb=parseFloat(this.value); document.getElementById('val-aec-res').innerText=this.value+' dB'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Spectral Gain Floor</span>${renderHelpBtn('aec_floor')}</span>
                <span class="param-val" id="val-aec-floor">${floorDb} dBFS</span>
              </div>
              <input type="range" class="param-slider" min="-60" max="-6" step="1" value="${floorDb}"
                oninput="tempState.gainFloorDb=parseFloat(this.value); document.getElementById('val-aec-floor').innerText=this.value+' dBFS'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Divergence Guard</span></span>
                <span class="param-val">${divGuard ? 'Active' : 'Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${divGuard ? 'active' : ''}"
                  onclick="applyPopupToggle('divergenceGuard', true, 'adv');">On</button>
                <button class="seg-opt-btn ${!divGuard ? 'active' : ''}"
                  onclick="applyPopupToggle('divergenceGuard', false, 'adv');">Off</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Room Echo / Dereverb</span>${renderHelpBtn('aec_dereverb')}</span>
                <span class="param-val">${dereverbOn ? 'On' : 'Off'}</span>
              </div>
              <div class="seg-options">
                <button class="seg-opt-btn ${dereverbOn ? 'active' : ''}"
                  onclick="applyPopupToggle('dereverbEnabled', true, 'adv');">On</button>
                <button class="seg-opt-btn ${!dereverbOn ? 'active' : ''}"
                  onclick="applyPopupToggle('dereverbEnabled', false, 'adv');">Off</button>
              </div>
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Dereverb Strength</span>${renderHelpBtn('aec_dereverb')}</span>
                <span class="param-val" id="val-aec-dereverb-str">${derevStr}%</span>
              </div>
              <input type="range" class="param-slider" min="0" max="100" step="1" value="${derevStr}"
                oninput="tempState.dereverbStrength=parseFloat(this.value); document.getElementById('val-aec-dereverb-str').innerText=this.value+'%'">
            </div>
            <div class="param-card">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Room RT60 Decay</span>${renderHelpBtn('aec_rt60')}</span>
                <span class="param-val" id="val-aec-rt60">${rt60Ms} ms</span>
              </div>
              <input type="range" class="param-slider" min="150" max="1200" step="25" value="${rt60Ms}"
                oninput="tempState.roomRt60Ms=parseFloat(this.value); document.getElementById('val-aec-rt60').innerText=this.value+' ms'">
            </div>
            <div class="param-card" style="grid-column: span 2;">
              <div class="param-label-row">
                <span class="param-name-wrap"><span>Early Reflection Protection</span>${renderHelpBtn('aec_early')}</span>
                <span class="param-val" id="val-aec-early">${earlyMs} ms</span>
              </div>
              <input type="range" class="param-slider" min="20" max="60" step="2" value="${earlyMs}"
                oninput="tempState.earlyReflectMs=parseFloat(this.value); document.getElementById('val-aec-early').innerText=this.value+' ms'">
            </div>
            ${diagCardHtml}
          </div>`;
      }
    }

    default: // input / output
      const isOut = type === 'output';
      const ioVal = isOut
        ? (typeof s.gain === 'number' ? s.gain : (typeof s.trim === 'number' ? s.trim : 0.0))
        : (typeof s.trim === 'number' ? s.trim : 0.0);
      const outCapVal = typeof s.outputCap === 'number' ? s.outputCap : 0.0;
      const smoothMsVal = typeof s.gainSmoothMs === 'number' ? s.gainSmoothMs : 5.0;
      const dcOn = s.dcBlock !== false;
      const phaseInv = Boolean(s.phaseInvert);
      const selectedMicName = (typeof s.dev === 'string' && s.dev.trim())
        ? s.dev.trim()
        : (globalState.mic || 'Default Microphone');
      let micOptionsHtml = '';
      if (!isOut) {
        const liveInputs = (window.phase2Bridge && Array.isArray(window.phase2Bridge.inputDevices))
          ? window.phase2Bridge.inputDevices
          : [];
        if (liveInputs.length > 0) {
          const hasSelected = liveInputs.some((d) => d.name === selectedMicName);
          if (!hasSelected && selectedMicName) {
            micOptionsHtml += `<option value="${selectedMicName.replace(/"/g, '&quot;')}" selected>${selectedMicName}</option>`;
          }
          for (const dev of liveInputs) {
            const devRates = Array.isArray(dev.rates) ? dev.rates : (Array.isArray(dev.supported_rates) ? dev.supported_rates : []);
            const rateLabel = devRates.length > 0
              ? `${(devRates[0] / 1000).toFixed(devRates[0] % 1000 === 0 ? 0 : 1)} kHz`
              : '48 kHz';
            const label = `[${dev.host_api}] ${dev.name} (${rateLabel})${dev.is_default ? ' ★' : ''}`;
            const isSel = dev.name === selectedMicName;
            micOptionsHtml += `<option value="${dev.name.replace(/"/g, '&quot;')}" data-device-index="${dev.index}" ${isSel ? 'selected' : ''}>${label}</option>`;
          }
        } else {
          const cfgMicEl = document.getElementById('cfg-mic');
          if (cfgMicEl && cfgMicEl.options.length > 0) {
            for (const opt of Array.from(cfgMicEl.options)) {
              const idxAttr = opt.getAttribute('data-device-index');
              const isSel = opt.value === selectedMicName;
              micOptionsHtml += `<option value="${opt.value.replace(/"/g, '&quot;')}" ${idxAttr !== null ? `data-device-index="${idxAttr}"` : ''} ${isSel ? 'selected' : ''}>${opt.textContent}</option>`;
            }
          } else {
            micOptionsHtml = `<option value="${selectedMicName.replace(/"/g, '&quot;')}" selected>${selectedMicName}</option>`;
          }
        }
      }
      const ioLiveCard = `
        <div class="io-live-meter-card">
          <div class="io-meter-header">
            <span>${isOut ? 'Virtual Output Level & Safety Meter' : 'Mic Input Level & Conditioning Meter'}</span>
            <div class="io-meter-metrics">
              <span>Peak: <strong id="io-live-peak">-120.0 dBFS</strong></span>
              <span>RMS: <strong id="io-live-rms">-120.0 dBFS</strong></span>
            </div>
            <span class="diag-led is-active" id="io-live-status-led">SAFE</span>
          </div>
          <div class="io-meter-track">
            <div class="io-meter-fill" id="io-live-bar"></div>
          </div>
          <div class="io-meter-foot">
            ${isOut
              ? '<span>Headroom: <strong id="io-live-headroom">0.0 dB</strong></span><span>Hardware Guard: [-1.0, +1.0]</span>'
              : '<span>DC Offset Est: <strong id="io-live-dc">0.000000</strong></span><span>5 Hz High-Pass Conditioning</span>'}
          </div>
        </div>`;
      return `
        ${presetBar}
        <div class="param-grid">
          ${!isOut ? renderAecSoloGuardBanner() : ''}
          ${ioLiveCard}
          ${!isOut ? `
          <div class="param-card" style="grid-column: span 2;">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>Recording Input Microphone</span></span>
              <span class="param-val" id="val-input-mic-badge">${selectedMicName.split(' ').slice(0, 3).join(' ')}</span>
            </div>
            <select class="param-select" id="input-mic-select" onchange="handleInputMicChange(this)">
              ${micOptionsHtml}
            </select>
          </div>` : ''}
          <div class="param-card" style="grid-column: span 2;">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>${isOut ? 'Output Master Gain' : 'Microphone Input Gain'}</span>${renderHelpBtn('io_gain')}</span>
              <span class="param-val" id="val-io-gain">${ioVal} dB</span>
            </div>
            <input type="range" class="param-slider" min="-24" max="24" step="0.5" value="${ioVal}"
              oninput="${isOut ? 'tempState.gain' : 'tempState.trim'}=parseFloat(this.value); document.getElementById('val-io-gain').innerText=this.value+' dB'">
          </div>
          ${isOut ? `
          <div class="param-card" style="grid-column: span 2;">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>Output Volume Cap (Ceiling)</span>${renderHelpBtn('lim_ceiling')}</span>
              <span class="param-val" id="val-io-cap">${outCapVal.toFixed(1)} dBFS</span>
            </div>
            <input type="range" class="param-slider" min="-36" max="0" step="0.5" value="${outCapVal}"
              oninput="tempState.outputCap=parseFloat(this.value); document.getElementById('val-io-cap').innerText=parseFloat(this.value).toFixed(1)+' dBFS'">
          </div>` : `
          <div class="param-card">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>5 Hz DC Offset Blocker</span></span>
              <span class="param-val">${dcOn ? 'Active' : 'Off'}</span>
            </div>
            <div class="seg-options">
              <button class="seg-opt-btn ${dcOn ? 'active' : ''}"
                onclick="applyPopupToggle('dcBlock', true);">On (5 Hz)</button>
              <button class="seg-opt-btn ${!dcOn ? 'active' : ''}"
                onclick="applyPopupToggle('dcBlock', false);">Off</button>
            </div>
          </div>
          <div class="param-card">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>Polarity (180° Phase Invert)</span></span>
              <span class="param-val">${phaseInv ? 'Inverted' : 'Normal (0°)'}</span>
            </div>
            <div class="seg-options">
              <button class="seg-opt-btn ${!phaseInv ? 'active' : ''}"
                onclick="applyPopupToggle('phaseInvert', false);">Normal (0°)</button>
              <button class="seg-opt-btn ${phaseInv ? 'active' : ''}"
                onclick="applyPopupToggle('phaseInvert', true);">Invert (180°)</button>
            </div>
          </div>`}
          ${isAdv ? `
          <div class="param-card" style="grid-column: span 2;">
            <div class="param-label-row">
              <span class="param-name-wrap"><span>Gain Smoothing Time (Zipper Guard)</span>${renderHelpBtn('io_smooth')}</span>
              <span class="param-val" id="val-io-smooth">${smoothMsVal.toFixed(1)} ms</span>
            </div>
            <input type="range" class="param-slider" min="0" max="30" step="0.5" value="${smoothMsVal}"
              oninput="tempState.gainSmoothMs=parseFloat(this.value); document.getElementById('val-io-smooth').innerText=parseFloat(this.value).toFixed(1)+' ms'">
          </div>` : ''}
        </div>`;
  }
}

/* =========================================================================
 * 8. Visual Response Curves (EQ RTA Spectrum & HPF Frequency Response)
 * ========================================================================= */
const RTA_BARS_PER_BAND = 8;
const RTA_BAND_COUNT = 10;
const TOTAL_RTA_BARS = RTA_BARS_PER_BAND * RTA_BAND_COUNT; // Exactly 80 bars

let rtaAnimId = null;
let rtaEnergy = new Float32Array(TOTAL_RTA_BARS);
let rtaPeaks = new Float32Array(TOTAL_RTA_BARS);
let rtaTime = 0;

function startEqRtaAnimation() {
  stopEqRtaAnimation();

  function animate() {
    rtaTime += 0.045;

    // Simulate natural human vocal dialogue cadence (phrasing and micro-pauses)
    const speechCadence = 0.5 + 0.5 * Math.sin(rtaTime * 1.7) * Math.sin(rtaTime * 0.65);

    for (let k = 0; k < TOTAL_RTA_BARS; k++) {
      const normFreq = k / TOTAL_RTA_BARS; // 0 (31 Hz) to 1 (16 kHz)

      // Human voice acoustic formant distributions:
      const bodyProfile = Math.exp(-Math.pow((normFreq - 0.22) * 5.5, 2)) * 0.86; // 100-250 Hz
      const formantProfile = Math.exp(-Math.pow((normFreq - 0.52) * 4.2, 2)) * 0.78; // 800-2500 Hz
      const airProfile = Math.exp(-Math.pow((normFreq - 0.80) * 5.0, 2)) * 0.42; // 6k-10k Hz
      const roomNoise = 0.07 + 0.04 * Math.sin(k * 4.1 + rtaTime * 3.5);
      const harmonics = 0.14 * Math.sin(k * 0.9 + rtaTime * 6.5) * Math.cos(k * 1.4 - rtaTime * 4.5);

      let target = (bodyProfile + formantProfile + airProfile) * speechCadence + roomNoise + harmonics;
      target = Math.max(0.04, Math.min(0.94, target));

      // Fast responsive attack & smooth decay
      if (target > rtaEnergy[k]) {
        rtaEnergy[k] += (target - rtaEnergy[k]) * 0.35;
      } else {
        rtaEnergy[k] += (target - rtaEnergy[k]) * 0.07;
      }

      // Ballistic peak hold & slow release
      if (rtaEnergy[k] > rtaPeaks[k]) {
        rtaPeaks[k] = rtaEnergy[k];
      } else {
        rtaPeaks[k] = Math.max(0, rtaPeaks[k] - 0.006);
      }
    }

    if (currentNodeType === 'eq' && tempState && tempState.gains) {
      drawEqCurve(tempState.gains);
    }

    rtaAnimId = requestAnimationFrame(animate);
  }

  rtaAnimId = requestAnimationFrame(animate);
}

function stopEqRtaAnimation() {
  if (rtaAnimId) {
    cancelAnimationFrame(rtaAnimId);
    rtaAnimId = null;
  }
}

let eqDraggedBandIndex = -1;
let eqHoveredBandIndex = -1;
let lastEqPoints = [];
let lastEqGeometry = null;

function traceEqCurve(ctx, pts, curveType, w, zeroY) {
  if (!pts || pts.length === 0) return;
  if (pts.length === 1) {
    ctx.moveTo(0, pts[0].y);
    ctx.lineTo(w, pts[0].y);
    return;
  }

  const n = pts.length;

  if (curveType === 'polyline') {
    // 1. Direct Linear Polyline
    ctx.moveTo(0, pts[0].y);
    ctx.lineTo(pts[0].x, pts[0].y);
    for (let i = 1; i < n; i++) {
      ctx.lineTo(pts[i].x, pts[i].y);
    }
    ctx.lineTo(w, pts[n - 1].y);
    return;
  }

  if (curveType === 'bspline') {
    // 2. Uniform Cubic B-Spline (Smooth C2 continuous approximation)
    ctx.moveTo(0, pts[0].y);
    ctx.lineTo(pts[0].x, pts[0].y);

    const ext = [
      { x: pts[0].x - (pts[1].x - pts[0].x), y: pts[0].y },
      ...pts,
      { x: pts[n - 1].x + (pts[n - 1].x - pts[n - 2].x), y: pts[n - 1].y }
    ];

    const steps = 14;
    for (let i = 0; i < ext.length - 3; i++) {
      const p0 = ext[i];
      const p1 = ext[i + 1];
      const p2 = ext[i + 2];
      const p3 = ext[i + 3];

      for (let s = 1; s <= steps; s++) {
        const t = s / steps;
        const t2 = t * t;
        const t3 = t2 * t;

        const b0 = (1 - 3 * t + 3 * t2 - t3) / 6;
        const b1 = (4 - 6 * t2 + 3 * t3) / 6;
        const b2 = (1 + 3 * t + 3 * t2 - 3 * t3) / 6;
        const b3 = t3 / 6;

        const x = b0 * p0.x + b1 * p1.x + b2 * p2.x + b3 * p3.x;
        const y = b0 * p0.y + b1 * p1.y + b2 * p2.y + b3 * p3.y;
        ctx.lineTo(x, y);
      }
    }

    ctx.lineTo(w, pts[n - 1].y);
    return;
  }

  if (curveType === 'pchip') {
    // 3. Monotone Cubic Hermite Spline (PCHIP - Guaranteed Zero Overshoot)
    ctx.moveTo(0, pts[0].y);
    ctx.lineTo(pts[0].x, pts[0].y);

    const h = [];
    const delta = [];
    for (let i = 0; i < n - 1; i++) {
      h[i] = pts[i + 1].x - pts[i].x;
      delta[i] = h[i] !== 0 ? (pts[i + 1].y - pts[i].y) / h[i] : 0;
    }

    const d = new Array(n).fill(0);
    for (let i = 1; i < n - 1; i++) {
      if (delta[i - 1] * delta[i] <= 0) {
        d[i] = 0;
      } else {
        const w1 = 2 * h[i] + h[i - 1];
        const w2 = h[i] + 2 * h[i - 1];
        d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i]);
      }
    }

    if (n >= 3) {
      d[0] = ((2 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1]);
      if (d[0] * delta[0] <= 0) d[0] = 0;
      else if (delta[0] * delta[1] <= 0 && Math.abs(d[0]) > Math.abs(3 * delta[0])) d[0] = 3 * delta[0];

      const last = n - 1;
      d[last] = ((2 * h[last - 1] + h[last - 2]) * delta[last - 1] - h[last - 1] * delta[last - 2]) / (h[last - 1] + h[last - 2]);
      if (d[last] * delta[last - 1] <= 0) d[last] = 0;
      else if (delta[last - 1] * delta[last - 2] <= 0 && Math.abs(d[last]) > Math.abs(3 * delta[last - 1])) d[last] = 3 * delta[last - 1];
    } else {
      d[0] = delta[0];
      d[1] = delta[0];
    }

    for (let i = 0; i < n - 1; i++) {
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const dx = h[i] / 3;
      const cp1x = p1.x + dx;
      const cp1y = p1.y + d[i] * dx;
      const cp2x = p2.x - dx;
      const cp2y = p2.y - d[i + 1] * dx;
      ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
    }

    ctx.lineTo(w, pts[n - 1].y);
    return;
  }

  // 4. Default: Catmull-Rom to Cubic Bezier Curve ('bezier')
  ctx.moveTo(0, pts[0].y);
  ctx.lineTo(pts[0].x, pts[0].y);

  for (let i = 0; i < n - 1; i++) {
    const p0 = i > 0 ? pts[i - 1] : { x: pts[0].x - (pts[1].x - pts[0].x), y: pts[0].y };
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = i < n - 2 ? pts[i + 2] : { x: pts[i + 1].x + (pts[i + 1].x - pts[i].x), y: pts[i + 1].y };

    const cp1x = p1.x + (p2.x - p0.x) / 6;
    const cp1y = p1.y + (p2.y - p0.y) / 6;
    const cp2x = p2.x - (p3.x - p1.x) / 6;
    const cp2y = p2.y - (p3.y - p1.y) / 6;

    ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, p2.x, p2.y);
  }

  ctx.lineTo(w, pts[n - 1].y);
}

function getEqGainAtFreq(targetF, freqs, gains, curveType = 'bezier') {
  if (!freqs || !gains || freqs.length === 0 || gains.length === 0) return 0;
  const n = Math.min(freqs.length, gains.length);
  if (n === 1) return gains[0];

  // Pair and sort by frequency to guarantee monotonic search
  const pairs = [];
  for (let i = 0; i < n; i++) {
    pairs.push({ f: freqs[i], g: gains[i] !== undefined ? gains[i] : 0 });
  }
  pairs.sort((a, b) => a.f - b.f);

  if (targetF <= pairs[0].f) {
    if (pairs[0].g <= -14.8) return -24;
    return pairs[0].g;
  }
  if (targetF >= pairs[n - 1].f) {
    return pairs[n - 1].g;
  }

  let j = 0;
  for (let i = 0; i < n - 1; i++) {
    if (targetF >= pairs[i].f && targetF <= pairs[i + 1].f) {
      j = i;
      break;
    }
  }

  const logF0 = Math.log10(pairs[j].f);
  const logF1 = Math.log10(pairs[j + 1].f);
  const t = logF1 > logF0 ? (Math.log10(targetF) - logF0) / (logF1 - logF0) : 0;

  if (curveType === 'polyline') {
    return pairs[j].g + t * (pairs[j + 1].g - pairs[j].g);
  }

  if (curveType === 'pchip') {
    const g0 = j > 0 ? pairs[j - 1].g : pairs[0].g;
    const g1 = pairs[j].g;
    const g2 = pairs[j + 1].g;
    const g3 = j < n - 2 ? pairs[j + 2].g : pairs[n - 1].g;

    const d1 = (g2 - g0) / 2;
    const d2 = (g3 - g1) / 2;
    const s = g2 - g1;
    const m1 = s * d1 <= 0 ? 0 : d1;
    const m2 = s * d2 <= 0 ? 0 : d2;

    const t2 = t * t;
    const t3 = t2 * t;
    const h00 = 2 * t3 - 3 * t2 + 1;
    const h10 = t3 - 2 * t2 + t;
    const h01 = -2 * t3 + 3 * t2;
    const h11 = t3 - t2;
    return h00 * g1 + h10 * m1 + h01 * g2 + h11 * m2;
  }

  // Catmull-Rom cubic interpolation for 'bezier' and 'bspline'
  const p0 = j > 0 ? pairs[j - 1].g : pairs[0].g - (pairs[1].g - pairs[0].g);
  const p1 = pairs[j].g;
  const p2 = pairs[j + 1].g;
  const p3 = j < n - 2 ? pairs[j + 2].g : pairs[n - 1].g + (pairs[n - 1].g - pairs[n - 2].g);

  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * (
    (2 * p1) +
    (-p0 + p2) * t +
    (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
    (-p0 + 3 * p1 - 3 * p2 + p3) * t3
  );
}

function drawEqCurve(gains = [-4, -2.5, -1, 0, -1.5, 0, 1.5, 3, 2, 1]) {
  const canvas = document.getElementById('eq-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.parentElement.clientWidth;
  const h = canvas.parentElement.clientHeight;
  canvas.width = w;
  canvas.height = h;

  // Dark background
  ctx.fillStyle = '#07090f';
  ctx.fillRect(0, 0, w, h);

  const zeroY = h * 0.5;

  // 1. Reference Grid Lines & Decibel Labels
  ctx.strokeStyle = '#181f2c';
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 4]);

  [-10, -5, 5, 10].forEach((db) => {
    const y = zeroY - (db / 15) * (h * 0.38);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();

    ctx.fillStyle = '#3a4459';
    ctx.font = '8.5px Cascadia Code, Consolas, monospace';
    ctx.fillText(`${db > 0 ? '+' : ''}${db}dB`, 6, y - 2);
  });

  // Solid zero dB center reference line
  ctx.strokeStyle = '#263145';
  ctx.lineWidth = 1.2;
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.moveTo(0, zeroY);
  ctx.lineTo(w, zeroY);
  ctx.stroke();

  ctx.fillStyle = '#54627d';
  ctx.font = 'bold 8.5px Cascadia Code, Consolas, monospace';
  ctx.fillText('0 dB', 6, zeroY - 3);

  // Layout parameters across spectrum
  const gap = 2;
  const barW = Math.max(2.5, Math.floor((w - 24 - (TOTAL_RTA_BARS - 1) * gap) / TOTAL_RTA_BARS));
  const totalBarsWidth = TOTAL_RTA_BARS * barW + (TOTAL_RTA_BARS - 1) * gap;
  const startX = (w - totalBarsWidth) / 2;

  const minLog = Math.log10(20);
  const maxLog = Math.log10(20000);

  // Faint vertical octave reference lines
  ctx.strokeStyle = '#141a27';
  ctx.setLineDash([2, 3]);
  [63, 125, 250, 500, 1000, 2000, 4000, 8000].forEach((refF) => {
    const norm = (Math.log10(refF) - minLog) / (maxLog - minLog);
    const sepX = startX + norm * totalBarsWidth;
    ctx.beginPath();
    ctx.moveTo(sepX, 0);
    ctx.lineTo(sepX, h);
    ctx.stroke();
  });
  ctx.setLineDash([]);

  // 2. Dynamic Band Parameters & Control Points mapped to Logarithmic Frequency scale
  const bandCount = (tempState && tempState.gains) ? tempState.gains.length : gains.length;
  const freqs = (tempState && tempState.frequencies && tempState.frequencies.length === bandCount)
    ? tempState.frequencies
    : generateLogFrequencies(bandCount);
  const activeGains = (tempState && tempState.gains) ? tempState.gains : gains;
  const curveType = (tempState && tempState.curveType) || 'bezier';

  const rawPts = [];
  for (let i = 0; i < bandCount; i++) {
    const f = freqs[i] || 1000;
    const norm = (Math.log10(Math.max(20, Math.min(20000, f))) - minLog) / (maxLog - minLog);
    const x = startX + norm * totalBarsWidth;
    const y = zeroY - ((activeGains[i] !== undefined ? activeGains[i] : 0) / 15) * (h * 0.38);
    rawPts.push({ x, y, gain: activeGains[i] !== undefined ? activeGains[i] : 0, freq: f, originalIndex: i });
  }

  // Save for pointer hit-testing and dragging geometry
  lastEqPoints = rawPts;
  lastEqGeometry = { startX, totalBarsWidth, minLog, maxLog, zeroY, w, h };

  // Sort by x for curve rendering
  const pts = rawPts.slice().sort((a, b) => a.x - b.x);

  // 3. Render Post-EQ Filtered Logarithmic Spectrum Bars (Subtle & Responsive)
  for (let k = 0; k < TOTAL_RTA_BARS; k++) {
    const bx = startX + k * (barW + gap);
    const normK = (k + 0.5) / TOTAL_RTA_BARS;
    const logFk = minLog + normK * (maxLog - minLog);
    const barFreq = Math.pow(10, logFk);

    // Evaluate live EQ gain in dB at this exact spectrum bar frequency
    const eqGainDb = getEqGainAtFreq(barFreq, freqs, activeGains, curveType);

    // Dynamic acoustic filter scaling:
    // 0 dB: 1.0 (unaltered voice energy)
    // +6 dB: ~1.54 (noticeable boost)
    // +15 dB: ~2.90 (prominent vocal boost)
    // -6 dB: ~0.65
    // -15 dB: ~0.15 (heavy attenuation / low-pass cut)
    let eqMultiplier = Math.pow(10, eqGainDb / 32);
    if (eqGainDb <= -14.8) {
      eqMultiplier = 0.05; // Full cut / LP drops to flat floor
    }

    const rawEnergy = rtaEnergy[k] || 0.05;
    const filteredEnergy = Math.max(0.012, Math.min(0.96, rawEnergy * eqMultiplier));
    const barH = Math.max(2, filteredEnergy * (h * 0.70));
    const by = h - 6 - barH;

    // Elegant, non-intrusive slate-navy gradient
    const barGrad = ctx.createLinearGradient(0, by + barH, 0, by);
    barGrad.addColorStop(0, 'rgba(38, 52, 74, 0.14)');
    barGrad.addColorStop(0.5, 'rgba(54, 78, 110, 0.30)');
    barGrad.addColorStop(1, 'rgba(74, 110, 150, 0.48)');

    ctx.fillStyle = barGrad;
    ctx.fillRect(bx, by, barW, barH);

    // Subtle hairline peak marker
    const rawPeak = rtaPeaks[k] || 0.05;
    const filteredPeak = Math.max(0.018, Math.min(0.98, rawPeak * eqMultiplier));
    const py = h - 6 - Math.max(2, filteredPeak * (h * 0.70));
    ctx.fillStyle = 'rgba(105, 145, 190, 0.45)';
    ctx.fillRect(bx, py, barW, 1);
  }

  // 4. Trace Curve (Fill & Stroke)
  if (pts.length >= 2) {
    // Fill under curve
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(0, zeroY);
    traceEqCurve(ctx, pts, curveType, w, zeroY);
    ctx.lineTo(w, zeroY);
    ctx.closePath();
    ctx.fillStyle = 'rgba(94, 114, 228, 0.12)';
    ctx.fill();
    ctx.restore();

    // Stroke the curve line
    ctx.save();
    ctx.strokeStyle = '#5e72e4';
    ctx.lineWidth = 2.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(94, 114, 228, 0.6)';
    ctx.shadowBlur = 8;

    ctx.beginPath();
    traceEqCurve(ctx, pts, curveType, w, zeroY);
    ctx.stroke();
    ctx.restore();
  }

  // 5. Draw Control Point Nodes with Extreme Red Indicators & Interactive Feedback
  const isAdvMode = (currentConfigMode === 'adv');
  const canMoveH = isAdvMode && (tempState && tempState.lockHorizontal === false);
  const canMoveV = !(tempState && tempState.lockVertical);

  rawPts.forEach((pt) => {
    const isLow = pt.gain <= -15;
    const isHigh = pt.gain >= 15;
    const isHovered = eqHoveredBandIndex === pt.originalIndex;
    const isDragged = eqDraggedBandIndex === pt.originalIndex;

    // Draw constraint guide rails if this node is being dragged
    if (isDragged && tempState && tempState.frequencies) {
      if (canMoveH) {
        // Horizontal movement allowed: draw horizontal boundary rail with bracket stops
        const idx = pt.originalIndex;
        const N = tempState.frequencies.length;
        let fMin = 20;
        if (idx > 0) {
          fMin = Math.round(tempState.frequencies[idx - 1] * 1.05 + 1);
        }
        let fMax = 20000;
        if (idx < N - 1) {
          fMax = Math.round(tempState.frequencies[idx + 1] * 0.95 - 1);
        }
        if (fMin >= fMax) fMin = fMax;

        const normMin = (Math.log10(Math.max(20, fMin)) - minLog) / (maxLog - minLog);
        const normMax = (Math.log10(Math.min(20000, fMax)) - minLog) / (maxLog - minLog);
        const xMin = startX + normMin * totalBarsWidth;
        const xMax = startX + normMax * totalBarsWidth;

        ctx.save();
        ctx.strokeStyle = 'rgba(45, 206, 137, 0.45)';
        ctx.setLineDash([3, 3]);
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(xMin, pt.y);
        ctx.lineTo(xMax, pt.y);
        ctx.stroke();

        ctx.setLineDash([]);
        ctx.strokeStyle = '#2dce89';
        ctx.beginPath();
        ctx.moveTo(xMin, pt.y - 4); ctx.lineTo(xMin, pt.y + 4);
        ctx.moveTo(xMax, pt.y - 4); ctx.lineTo(xMax, pt.y + 4);
        ctx.stroke();
        ctx.restore();
      } else {
        // Horizontal is LOCKED: draw vertical guide dashed line showing fixed frequency axis
        ctx.save();
        ctx.strokeStyle = 'rgba(251, 99, 64, 0.4)';
        ctx.setLineDash([2, 3]);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(pt.x, 0);
        ctx.lineTo(pt.x, h);
        ctx.stroke();
        ctx.restore();
      }
    }

    if (isLow) {
      // Low-Pass Extreme: Red Glowing Node + "LP" Label
      ctx.save();
      ctx.fillStyle = '#f5365c';
      ctx.shadowColor = '#f5365c';
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 5.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 2, 0, Math.PI * 2);
      ctx.fill();

      // "LP" Tag
      ctx.font = 'bold 9px Cascadia Code, Consolas, monospace';
      ctx.fillStyle = '#f5365c';
      ctx.fillText('LP', pt.x - 5.5, pt.y - 10);
      ctx.restore();
    } else if (isHigh) {
      // High-Pass Extreme: Red Glowing Node + "HP" Label
      ctx.save();
      ctx.fillStyle = '#f5365c';
      ctx.shadowColor = '#f5365c';
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 5.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 2, 0, Math.PI * 2);
      ctx.fill();

      // "HP" Tag
      ctx.font = 'bold 9px Cascadia Code, Consolas, monospace';
      ctx.fillStyle = '#f5365c';
      ctx.fillText('HP', pt.x - 5.5, pt.y + 16);
      ctx.restore();
    } else {
      // Normal EQ Control Point
      ctx.save();
      ctx.fillStyle = '#7789f2';
      ctx.shadowColor = 'rgba(94, 114, 228, 0.4)';
      ctx.shadowBlur = 5;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 3.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 1.5, 0, Math.PI * 2);
      ctx.fill();

      if (bandCount <= 16 && !isDragged) {
        ctx.fillStyle = '#4c5972';
        ctx.font = '8px Cascadia Code, Consolas, monospace';
        const lbl = formatHz(pt.freq);
        ctx.fillText(lbl, pt.x - (lbl.length * 2.5), pt.y > zeroY ? pt.y + 12 : pt.y - 6);
      }
      ctx.restore();
    }

    // Hover Halo Ring
    if (isHovered && !isDragged) {
      ctx.save();
      ctx.strokeStyle = 'rgba(94, 114, 228, 0.85)';
      ctx.lineWidth = 1.8;
      ctx.shadowColor = '#5e72e4';
      ctx.shadowBlur = 6;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 8, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Drag Glow Ring & Floating HUD Tooltip
    if (isDragged) {
      ctx.save();
      ctx.strokeStyle = canMoveH ? '#2dce89' : '#fb6340';
      ctx.lineWidth = 2.2;
      ctx.shadowColor = canMoveH ? '#2dce89' : '#fb6340';
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 9, 0, Math.PI * 2);
      ctx.stroke();

      const hLockPrefix = !canMoveH ? '🔒 ' : '';
      const vLockPrefix = !canMoveV ? '🔒 ' : '';
      const hudText = `${hLockPrefix}${formatHz(pt.freq)}  |  ${vLockPrefix}${pt.gain > 0 ? '+' : ''}${pt.gain.toFixed(1)} dB`;

      ctx.font = 'bold 9.5px Cascadia Code, Consolas, monospace';
      const textWidth = ctx.measureText(hudText).width;
      const pillW = textWidth + 14;
      const pillH = 19;
      let pillX = pt.x - pillW / 2;
      let pillY = pt.y - 25;
      if (pillX < 6) pillX = 6;
      if (pillX + pillW > w - 6) pillX = w - 6 - pillW;
      if (pillY < 6) pillY = pt.y + 14;

      ctx.fillStyle = 'rgba(10, 14, 25, 0.94)';
      ctx.strokeStyle = canMoveH ? '#2dce89' : '#fb6340';
      ctx.lineWidth = 1.2;
      ctx.shadowColor = 'rgba(0, 0, 0, 0.7)';
      ctx.shadowBlur = 6;
      ctx.beginPath();
      if (ctx.roundRect) {
        ctx.roundRect(pillX, pillY, pillW, pillH, 4);
      } else {
        ctx.rect(pillX, pillY, pillW, pillH);
      }
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#ffffff';
      ctx.shadowBlur = 0;
      ctx.fillText(hudText, pillX + 7, pillY + 13);
      ctx.restore();
    }
  });
}

function processEqDrag(mx, my, e = null) {
  if (eqDraggedBandIndex === -1 || !tempState || !tempState.gains || !tempState.frequencies) return;
  const geom = lastEqGeometry;
  if (!geom) return;

  const idx = eqDraggedBandIndex;
  const N = tempState.frequencies.length;
  const isAdv = (currentConfigMode === 'adv');
  const shiftHeld = !!(e && e.shiftKey);

  // Horizontal movement is allowed ONLY in Advanced Mode when lock is OFF and Shift is not held
  const canMoveH = isAdv && (tempState.lockHorizontal === false) && !shiftHeld;
  // Vertical movement is allowed unless locked
  const canMoveV = !tempState.lockVertical;

  // 1. Vertical -> Gain (-15 dB to +15 dB)
  if (canMoveV) {
    const rawGain = ((geom.zeroY - my) / (geom.h * 0.38)) * 15;
    const gain = Math.max(-15, Math.min(15, Math.round(rawGain * 10) / 10));
    tempState.gains[idx] = gain;

    const slider = document.getElementById(`eq-slider-${idx}`);
    if (slider) {
      slider.value = gain;
      slider.classList.remove('is-extreme-low', 'is-extreme-high');
      if (gain <= -15) slider.classList.add('is-extreme-low');
      else if (gain >= 15) slider.classList.add('is-extreme-high');
    }

    const badge = document.getElementById(`eq-badge-${idx}`);
    if (badge) {
      badge.className = `fader-filter-badge ${gain <= -15 ? 'badge-lp' : (gain >= 15 ? 'badge-hp' : '')}`;
      badge.textContent = gain <= -15 ? 'LP' : (gain >= 15 ? 'HP' : '');
    }

    const valInput = document.getElementById(`eq-val-${idx}`);
    if (valInput) {
      valInput.value = `${gain > 0 ? '+' : ''}${gain.toFixed(1)}`;
      if (gain <= -15 || gain >= 15) valInput.classList.add('val-extreme');
      else valInput.classList.remove('val-extreme');
    }
  }

  // 2. Horizontal -> Frequency constrained strictly between left and right neighbors
  if (canMoveH) {
    let fMin = 20;
    if (idx > 0) {
      fMin = Math.round(tempState.frequencies[idx - 1] * 1.05 + 1); // Stay to the right of left neighbor
    }

    let fMax = 20000;
    if (idx < N - 1) {
      fMax = Math.round(tempState.frequencies[idx + 1] * 0.95 - 1); // Stay to the left of right neighbor
    }

    if (fMin >= fMax) {
      fMin = idx > 0 ? tempState.frequencies[idx - 1] + 1 : 20;
      fMax = idx < N - 1 ? tempState.frequencies[idx + 1] - 1 : 20000;
      if (fMin >= fMax) fMin = fMax;
    }

    const normX = Math.max(0, Math.min(1, (mx - geom.startX) / geom.totalBarsWidth));
    const logF = geom.minLog + normX * (geom.maxLog - geom.minLog);
    const rawF = Math.pow(10, logF);

    // Round frequency gracefully
    let roundedF;
    if (rawF < 100) roundedF = Math.round(rawF);
    else if (rawF < 1000) roundedF = Math.round(rawF / 5) * 5;
    else if (rawF < 5000) roundedF = Math.round(rawF / 20) * 20;
    else roundedF = Math.round(rawF / 50) * 50;

    const freq = Math.max(fMin, Math.min(fMax, roundedF));
    tempState.frequencies[idx] = freq;

    const faderCols = document.querySelectorAll('.eq-faders-row .fader-col');
    if (faderCols && faderCols[idx]) {
      const fInput = faderCols[idx].querySelector('.fader-freq-input');
      if (fInput) fInput.value = formatHz(freq);
      const fSpan = faderCols[idx].querySelector('.fader-lbl');
      if (fSpan) {
        fSpan.textContent = formatHz(freq);
        fSpan.title = `${Math.round(freq)} Hz`;
      }
    }
  }

  drawEqCurve(tempState.gains);
}

function onEqCanvasPointerDown(e) {
  const canvas = document.getElementById('eq-canvas');
  if (!canvas || !lastEqPoints || lastEqPoints.length === 0) return;

  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  const mx = (e.clientX - rect.left) * scaleX;
  const my = (e.clientY - rect.top) * scaleY;

  let closestPt = null;
  let minDist = 18;

  for (const pt of lastEqPoints) {
    const d = Math.hypot(mx - pt.x, my - pt.y);
    if (d < minDist) {
      minDist = d;
      closestPt = pt;
    }
  }

  if (closestPt) {
    eqDraggedBandIndex = closestPt.originalIndex;
    eqHoveredBandIndex = closestPt.originalIndex;
    try { canvas.setPointerCapture(e.pointerId); } catch (_) { }

    const isAdv = (currentConfigMode === 'adv');
    const canMoveH = isAdv && (tempState && tempState.lockHorizontal === false) && !e.shiftKey;
    const canMoveV = !(tempState && tempState.lockVertical);

    if (canMoveV && canMoveH) canvas.style.cursor = 'grabbing';
    else if (canMoveV && !canMoveH) canvas.style.cursor = 'ns-resize';
    else if (!canMoveV && canMoveH) canvas.style.cursor = 'ew-resize';
    else canvas.style.cursor = 'not-allowed';

    processEqDrag(mx, my, e);
    e.preventDefault();
  }
}

function onEqCanvasPointerMove(e) {
  const canvas = document.getElementById('eq-canvas');
  if (!canvas) return;

  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  const mx = (e.clientX - rect.left) * scaleX;
  const my = (e.clientY - rect.top) * scaleY;

  const isAdv = (currentConfigMode === 'adv');
  const canMoveH = isAdv && (tempState && tempState.lockHorizontal === false) && !e.shiftKey;
  const canMoveV = !(tempState && tempState.lockVertical);

  if (eqDraggedBandIndex !== -1) {
    if (canMoveV && canMoveH) canvas.style.cursor = 'grabbing';
    else if (canMoveV && !canMoveH) canvas.style.cursor = 'ns-resize';
    else if (!canMoveV && canMoveH) canvas.style.cursor = 'ew-resize';
    else canvas.style.cursor = 'not-allowed';

    processEqDrag(mx, my, e);
    e.preventDefault();
    return;
  }

  let hovered = -1;
  if (lastEqPoints && lastEqPoints.length > 0) {
    let minDist = 18;
    for (const pt of lastEqPoints) {
      const d = Math.hypot(mx - pt.x, my - pt.y);
      if (d < minDist) {
        minDist = d;
        hovered = pt.originalIndex;
      }
    }
  }

  if (hovered !== eqHoveredBandIndex) {
    eqHoveredBandIndex = hovered;
    if (hovered !== -1) {
      if (canMoveV && canMoveH) canvas.style.cursor = 'grab';
      else if (canMoveV && !canMoveH) canvas.style.cursor = 'ns-resize';
      else if (!canMoveV && canMoveH) canvas.style.cursor = 'ew-resize';
      else canvas.style.cursor = 'not-allowed';
    } else {
      canvas.style.cursor = 'crosshair';
    }
    if (tempState && tempState.gains) {
      drawEqCurve(tempState.gains);
    }
  }
}

function onEqCanvasPointerUp(e) {
  const canvas = document.getElementById('eq-canvas');
  if (canvas && canvas.hasPointerCapture && canvas.hasPointerCapture(e.pointerId)) {
    try { canvas.releasePointerCapture(e.pointerId); } catch (_) { }
  }
  eqDraggedBandIndex = -1;
  if (canvas) {
    const isAdv = (currentConfigMode === 'adv');
    const canMoveH = isAdv && (tempState && tempState.lockHorizontal === false);
    const canMoveV = !(tempState && tempState.lockVertical);

    if (eqHoveredBandIndex !== -1) {
      if (canMoveV && canMoveH) canvas.style.cursor = 'grab';
      else if (canMoveV && !canMoveH) canvas.style.cursor = 'ns-resize';
      else if (!canMoveV && canMoveH) canvas.style.cursor = 'ew-resize';
      else canvas.style.cursor = 'not-allowed';
    } else {
      canvas.style.cursor = 'crosshair';
    }
  }
  if (tempState && tempState.gains) {
    drawEqCurve(tempState.gains);
  }
}

function initEqCanvasInteraction() {
  const canvas = document.getElementById('eq-canvas');
  if (!canvas) return;

  canvas.removeEventListener('pointerdown', onEqCanvasPointerDown);
  canvas.removeEventListener('pointermove', onEqCanvasPointerMove);
  canvas.removeEventListener('pointerup', onEqCanvasPointerUp);
  canvas.removeEventListener('pointercancel', onEqCanvasPointerUp);

  canvas.addEventListener('pointerdown', onEqCanvasPointerDown);
  canvas.addEventListener('pointermove', onEqCanvasPointerMove);
  canvas.addEventListener('pointerup', onEqCanvasPointerUp);
  canvas.addEventListener('pointercancel', onEqCanvasPointerUp);
  canvas.addEventListener('mouseleave', () => {
    if (eqDraggedBandIndex === -1 && eqHoveredBandIndex !== -1) {
      eqHoveredBandIndex = -1;
      if (tempState && tempState.gains) drawEqCurve(tempState.gains);
    }
  });
}

function drawHpfCurve(cutoff = 85) {
  const canvas = document.getElementById('hpf-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.parentElement.clientWidth;
  const h = canvas.parentElement.clientHeight;
  canvas.width = w;
  canvas.height = h;

  ctx.fillStyle = '#090b10';
  ctx.fillRect(0, 0, w, h);

  const cx = (cutoff / 300) * (w * 0.7) + 20;
  ctx.strokeStyle = '#2dce89';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(0, h - 8);
  ctx.quadraticCurveTo(cx - 20, h - 10, cx, 30);
  ctx.lineTo(w, 30);
  ctx.stroke();

  ctx.strokeStyle = 'rgba(45, 206, 137, 0.4)';
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(cx, 0);
  ctx.lineTo(cx, h);
  ctx.stroke();
}

/* =========================================================================
 * 9. Global Settings Popup (Workstation Mode, Presets & Devices) with OK / Cancel
 * ========================================================================= */
function openGlobalPopup() {
  closeHelp();
  globalSnapshot = JSON.parse(JSON.stringify(globalState));
  tempGlobalMode = globalState.appMode;
  tempGlobalOverarching = globalState.activeOverarching;
  overarchingPresetChanged = false;

  updateGlobalModeCards(tempGlobalMode);

  // Sync overarching preset dropdown & description summary
  const presetSelect = document.getElementById('global-overarching-select');
  if (presetSelect) presetSelect.value = tempGlobalOverarching;
  onSelectGlobalOverarching(tempGlobalOverarching, false);

  document.getElementById('cfg-mic').value = globalState.mic;
  document.getElementById('cfg-phones').value = globalState.phones;
  document.getElementById('cfg-buffer').value = globalState.buffer;

  document.getElementById('global-modal').classList.add('open');
}

function selectGlobalMode(mode) {
  tempGlobalMode = mode;
  updateGlobalModeCards(mode);
}

function updateGlobalModeCards(mode) {
  const cardBasic = document.getElementById('card-mode-basic');
  const cardAdv = document.getElementById('card-mode-adv');
  if (mode === 'adv') {
    cardAdv.classList.add('active');
    cardBasic.classList.remove('active');
  } else {
    cardBasic.classList.add('active');
    cardAdv.classList.remove('active');
  }
}

function onSelectGlobalOverarching(presetKey, userInitiated = true) {
  tempGlobalOverarching = presetKey;
  if (userInitiated) {
    overarchingPresetChanged = true;
  }
  const p = overarchingPresets[presetKey];
  const summaryEl = document.getElementById('overarching-summary');
  if (p && summaryEl) {
    summaryEl.textContent = p.summary;
  }
}

function updateTopBarModeDisplay() {
  const label = document.getElementById('top-bar-mode-label');
  const dot = document.getElementById('top-bar-mode-dot');
  if (globalState.appMode === 'adv') {
    label.textContent = 'Advanced';
    dot.className = 'mode-dot dot-adv';
  } else {
    label.textContent = 'Basic';
    dot.className = 'mode-dot dot-basic';
  }
}

function updateTopBarPresetDisplay() {
  const lbl = document.getElementById('top-bar-preset-label');
  const p = overarchingPresets[globalState.activeOverarching];
  if (lbl && p) {
    lbl.textContent = p.label;
  }
}

function applyGlobalPopup() {
  // Commit chosen mode as the primary workstation mode and propagate to all nodes
  globalState.appMode = tempGlobalMode;
  currentConfigMode = tempGlobalMode;
  for (const key of Object.keys(nodeStates)) {
    nodeStates[key].mode = tempGlobalMode;
  }

  // Only apply overarching preset if the user explicitly switched it to a real preset
  const shouldApplyPreset = Boolean(
    overarchingPresetChanged &&
    tempGlobalOverarching &&
    tempGlobalOverarching !== 'custom' &&
    overarchingPresets[tempGlobalOverarching] &&
    typeof overarchingPresets[tempGlobalOverarching].apply === 'function'
  );
  if (shouldApplyPreset) {
    globalState.activeOverarching = tempGlobalOverarching;
    overarchingPresets[tempGlobalOverarching].apply();
    for (const key of Object.keys(nodeStates)) {
      delete nodeStates[key]._activePreset;
      updateNodeCardStats(key, nodeStates[key]);
    }
  }

  // Commit device selections
  const micEl = document.getElementById('cfg-mic');
  const selectedOpt = micEl.options[micEl.selectedIndex];
  const deviceIdxAttr = selectedOpt ? selectedOpt.getAttribute('data-device-index') : null;
  globalState.mic = micEl.value;
  nodeStates.input.dev = globalState.mic;
  globalState.phones = document.getElementById('cfg-phones').value;
  globalState.buffer = document.getElementById('cfg-buffer').value;

  document.getElementById('stat-input-dev').textContent = globalState.mic.split(' ')[0] + ' ' + (globalState.mic.split(' ')[1] || '');
  updateTopBarModeDisplay();
  updateTopBarPresetDisplay();
  setHardwareTier(globalState.hardwareTier || 'high', true);

  if (window.phase2Bridge) {
    if (shouldApplyPreset) {
      window.phase2Bridge.syncFullSettingsSnapshot();
    } else {
      window.phase2Bridge.syncGlobalSettings({
        app_mode: globalState.appMode,
        active_overarching: globalState.activeOverarching,
        hardware_tier: globalState.hardwareTier,
        mic: globalState.mic,
        phones: globalState.phones,
        input_device_index: deviceIdxAttr !== null ? parseInt(deviceIdxAttr, 10) : null,
        buffer: parseInt(globalState.buffer, 10)
      });
    }
  }

  document.getElementById('global-modal').classList.remove('open');
}

function cancelGlobalPopup() {
  tempGlobalMode = globalSnapshot ? globalSnapshot.appMode : 'basic';
  tempGlobalOverarching = globalSnapshot ? globalSnapshot.activeOverarching : 'close_balanced';
  document.getElementById('global-modal').classList.remove('open');
}

/* =========================================================================
 * 10. Phase 2 Live Backend Bridge & In-Browser Web Audio Monitor Player
 * ========================================================================= */
class BrowserAudioMonitorPlayer {
  static SAMPLE_RATE = 48000;
  static BYTES_PER_SAMPLE = 4;
  static JITTER_CUSHION_SEC = 0.045;
  static MAX_LAG_SEC = 0.16;
  static WORKLET_NAME = 'monitor-ring-processor';
  static WORKLET_CODE = `
class MonitorRingProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    this.cap = 16384;
    this.mask = this.cap - 1;
    this.ring = new Float32Array(this.cap);
    this.writePos = 0;
    this.readPos = 0;
    this.primed = false;
    this.primeSamples = 768;
    this.maxQueued = 3072;
    this.targetQueued = 1024;
    this.lastOut = 0.0;
    this.srcRate = (options && options.processorOptions && options.processorOptions.streamSampleRate) || sampleRate;
    this.fracPhase = 0.0;
    this.port.onmessage = (ev) => {
      const msg = ev.data;
      if (!msg) return;
      if (msg.type === 'rate' && Number.isFinite(msg.sampleRate)) {
        this.srcRate = msg.sampleRate;
        return;
      }
      if (msg.type === 'reset') {
        this.ring.fill(0);
        this.writePos = 0;
        this.readPos = 0;
        this.primed = false;
        this.lastOut = 0.0;
        this.fracPhase = 0.0;
        return;
      }
      const chunk = msg instanceof Float32Array ? msg : (msg.samples instanceof Float32Array ? msg.samples : null);
      if (!chunk || chunk.length === 0) return;
      const queued = this.writePos - this.readPos;
      if (queued + chunk.length >= this.cap) {
        this.readPos = this.writePos - Math.min(this.targetQueued, queued);
      }
      for (let i = 0; i < chunk.length; i++) {
        this.ring[this.writePos & this.mask] = chunk[i];
        this.writePos++;
      }
      if (!this.primed && (this.writePos - this.readPos) >= this.primeSamples) {
        this.primed = true;
      }
      if ((this.writePos - this.readPos) > this.maxQueued) {
        this.readPos = this.writePos - this.targetQueued;
      }
    };
  }

  process(_inputs, outputs) {
    const out = outputs[0] && outputs[0][0];
    if (!out) return true;
    const avail = this.writePos - this.readPos;
    if (!this.primed || avail < 2) {
      if (this.primed && avail < 2) {
        this.primed = false;
        this.readPos = this.writePos;
      }
      for (let i = 0; i < out.length; i++) {
        this.lastOut *= 0.92;
        out[i] = this.lastOut;
      }
      return true;
    }

    const ratio = this.srcRate / sampleRate;
    if (Math.abs(ratio - 1.0) < 1e-4) {
      for (let i = 0; i < out.length; i++) {
        if (this.readPos < this.writePos) {
          const s = this.ring[this.readPos & this.mask];
          this.readPos++;
          this.lastOut = s;
          out[i] = s;
        } else {
          this.primed = false;
          this.lastOut *= 0.92;
          out[i] = this.lastOut;
        }
      }
      return true;
    }

    for (let i = 0; i < out.length; i++) {
      const idx0 = this.readPos + Math.floor(this.fracPhase);
      if (idx0 + 1 < this.writePos) {
        const alpha = this.fracPhase - Math.floor(this.fracPhase);
        const s0 = this.ring[idx0 & this.mask];
        const s1 = this.ring[(idx0 + 1) & this.mask];
        const s = s0 + (s1 - s0) * alpha;
        this.lastOut = s;
        out[i] = s;
        this.fracPhase += ratio;
        if (this.fracPhase >= 1.0) {
          const adv = Math.floor(this.fracPhase);
          this.readPos += adv;
          this.fracPhase -= adv;
        }
      } else {
        this.primed = false;
        this.readPos = this.writePos;
        this.fracPhase = 0.0;
        this.lastOut *= 0.92;
        out[i] = this.lastOut;
      }
    }
    return true;
  }
}
registerProcessor('monitor-ring-processor', MonitorRingProcessor);
`;

  constructor() {
    this.audioCtx = null;
    this.gainNode = null;
    this.workletNode = null;
    this.workletReady = false;
    this.workletBlobUrl = null;
    this.abortController = null;
    this.nextPlayTime = 0;
    this.active = false;
    this.streamSampleRate = BrowserAudioMonitorPlayer.SAMPLE_RATE;
    this.onStreamEnded = null;
  }

  isPlaying() {
    return this.active;
  }

  async prepareAudioContext(preferredRate = BrowserAudioMonitorPlayer.SAMPLE_RATE) {
    const targetRate = Number.isFinite(preferredRate) && preferredRate >= 8000 ? preferredRate : BrowserAudioMonitorPlayer.SAMPLE_RATE;
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      try {
        this.audioCtx = new AudioCtx({ sampleRate: targetRate, latencyHint: 'interactive' });
      } catch (_err) {
        try {
          this.audioCtx = new AudioCtx({ latencyHint: 'interactive' });
        } catch (_fallbackErr) {
          this.audioCtx = new AudioCtx();
        }
      }
      this.gainNode = this.audioCtx.createGain();
      this.gainNode.gain.value = 1.0;
      this.gainNode.connect(this.audioCtx.destination);
      this.workletReady = false;
      this.workletNode = null;
    }
    if (this.audioCtx.state === 'suspended') {
      await this.audioCtx.resume();
    }
    if (!this.workletReady && this.audioCtx.audioWorklet && typeof this.audioCtx.audioWorklet.addModule === 'function') {
      try {
        if (!this.workletBlobUrl) {
          const blob = new Blob([BrowserAudioMonitorPlayer.WORKLET_CODE], { type: 'application/javascript' });
          this.workletBlobUrl = URL.createObjectURL(blob);
        }
        await this.audioCtx.audioWorklet.addModule(this.workletBlobUrl);
        this.workletNode = new AudioWorkletNode(this.audioCtx, BrowserAudioMonitorPlayer.WORKLET_NAME, {
          numberOfInputs: 0,
          numberOfOutputs: 1,
          outputChannelCount: [1],
          processorOptions: { streamSampleRate: this.streamSampleRate || targetRate }
        });
        this.workletNode.connect(this.gainNode);
        this.workletReady = true;
      } catch (_workletErr) {
        this.workletNode = null;
        this.workletReady = false;
      }
    }
    return true;
  }

  _abortStreamReader() {
    this.active = false;
    if (this.abortController) {
      try { this.abortController.abort(); } catch (_err) { /* ignore */ }
      this.abortController = null;
    }
    return true;
  }

  async start(streamUrl = '/api/audio/monitor/stream', onStreamEnded = null) {
    this._abortStreamReader();
    await this.prepareAudioContext(this.streamSampleRate);
    this.onStreamEnded = typeof onStreamEnded === 'function' ? onStreamEnded : null;
    this.nextPlayTime = this.audioCtx.currentTime + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    if (this.workletReady && this.workletNode) {
      this.workletNode.port.postMessage({ type: 'reset' });
    }

    this.abortController = new AbortController();
    this.active = true;
    const sep = streamUrl.includes('?') ? '&' : '?';
    const bustedUrl = `${streamUrl}${sep}t=${Date.now()}`;
    this._consumeStream(bustedUrl, this.abortController.signal);
    return true;
  }

  async _consumeStream(streamUrl, signal) {
    let leftover = new Uint8Array(0);
    let endedUnexpectedly = false;
    let endReason = 'Monitor audio stream closed';
    try {
      const response = await fetch(streamUrl, { signal, cache: 'no-store' });
      if (!response.ok || !response.body) {
        endedUnexpectedly = this.active;
        endReason = `Monitor stream HTTP ${response.status}`;
        this.active = false;
        if (endedUnexpectedly && this.onStreamEnded) this.onStreamEnded(endReason);
        return false;
      }

      const rawRate = parseInt(response.headers.get('X-Audio-Sample-Rate') || '', 10);
      if (Number.isFinite(rawRate) && rawRate >= 8000 && rawRate <= 192000) {
        this.streamSampleRate = rawRate;
        if (this.workletReady && this.workletNode) {
          this.workletNode.port.postMessage({ type: 'rate', sampleRate: rawRate });
        }
      }

      const reader = response.body.getReader();
      while (this.active) {
        const { done, value } = await reader.read();
        if (done) {
          endedUnexpectedly = this.active;
          break;
        }
        if (!value || value.byteLength === 0) continue;

        let combined;
        if (leftover.byteLength > 0) {
          combined = new Uint8Array(leftover.byteLength + value.byteLength);
          combined.set(leftover, 0);
          combined.set(value, leftover.byteLength);
        } else {
          combined = value;
        }

        const usableBytes = combined.byteLength - (combined.byteLength % BrowserAudioMonitorPlayer.BYTES_PER_SAMPLE);
        const remainderBytes = combined.byteLength - usableBytes;
        leftover = remainderBytes > 0 ? combined.slice(usableBytes) : new Uint8Array(0);

        if (usableBytes > 0) {
          const sliceBuf = combined.slice(0, usableBytes).buffer;
          const floatSamples = new Float32Array(sliceBuf);
          this._scheduleChunk(floatSamples);
        }
      }
    } catch (err) {
      if (err && err.name === 'AbortError') {
        return true;
      }
      endedUnexpectedly = this.active;
      endReason = err && err.message ? err.message : endReason;
    }

    if (endedUnexpectedly) {
      this.active = false;
      if (this.onStreamEnded) this.onStreamEnded(endReason);
    }
    return true;
  }

  _scheduleChunk(floatSamples) {
    if (!this.active || !this.audioCtx || !this.gainNode || floatSamples.length === 0) return false;
    if (this.workletReady && this.workletNode) {
      this.workletNode.port.postMessage(floatSamples, [floatSamples.buffer]);
      return true;
    }
    const sampleRate = this.streamSampleRate || BrowserAudioMonitorPlayer.SAMPLE_RATE;
    const buf = this.audioCtx.createBuffer(1, floatSamples.length, sampleRate);
    buf.getChannelData(0).set(floatSamples);

    const src = this.audioCtx.createBufferSource();
    src.buffer = buf;
    src.connect(this.gainNode);

    const now = this.audioCtx.currentTime;
    if (this.nextPlayTime < now || this.nextPlayTime - now > BrowserAudioMonitorPlayer.MAX_LAG_SEC) {
      this.nextPlayTime = now + BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC;
    }
    src.start(this.nextPlayTime);
    this.nextPlayTime += buf.duration;
    return true;
  }

  async stop() {
    this._abortStreamReader();
    this.onStreamEnded = null;
    if (this.workletNode) {
      try {
        this.workletNode.port.postMessage({ type: 'reset' });
        this.workletNode.disconnect();
      } catch (_err) { /* ignore */ }
      this.workletNode = null;
    }
    this.workletReady = false;
    if (this.workletBlobUrl) {
      try { URL.revokeObjectURL(this.workletBlobUrl); } catch (_err) { /* ignore */ }
      this.workletBlobUrl = null;
    }
    if (this.audioCtx) {
      try { await this.audioCtx.close(); } catch (_err) { /* ignore */ }
      this.audioCtx = null;
      this.gainNode = null;
    }
    this.nextPlayTime = 0;
    return true;
  }
}

class AecEchoTestBurstPlayer {
  static DURATION_SEC = 2.5;
  static SAMPLE_RATE = 48000;

  constructor() {
    this.audioCtx = null;
    this.active = false;
    this.stopTimerId = null;
    this.resumeMonitorAfter = false;
    this._sources = [];
  }

  isPlaying() {
    return this.active;
  }

  _updateButtonState(playing) {
    const btn = document.getElementById('btn-aec-echo-burst');
    if (!btn) return false;
    btn.classList.toggle('is-playing', Boolean(playing));
    btn.textContent = playing ? '⏹ Stop Speaker Echo Test Burst' : '🔊 Play Speaker Echo Test Burst';
    return true;
  }

  async playBurst() {
    if (this.active) {
      await this.stop();
      return false;
    }

    const bridge = window.phase2Bridge || null;
    this.resumeMonitorAfter = Boolean(bridge && bridge.monitorEnabled && bridge.player && bridge.player.isPlaying());
    if (this.resumeMonitorAfter && bridge) {
      await bridge.player.stop();
      bridge._updateTransportButtons();
    }

    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return false;
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      this.audioCtx = new AudioCtx();
    }
    if (this.audioCtx.state === 'suspended') {
      await this.audioCtx.resume();
    }

    const sr = this.audioCtx.sampleRate || AecEchoTestBurstPlayer.SAMPLE_RATE;
    const totalSamples = Math.floor(sr * AecEchoTestBurstPlayer.DURATION_SEC);
    const buffer = this.audioCtx.createBuffer(1, totalSamples, sr);
    const ch = buffer.getChannelData(0);

    // 120ms alignment chirp (600Hz -> 1800Hz) + speech-cadence shaped burst
    const chirpSamples = Math.floor(0.12 * sr);
    for (let i = 0; i < totalSamples; i++) {
      const t = i / sr;
      if (i < chirpSamples) {
        const frac = i / Math.max(1, chirpSamples);
        const freq = 600 + 1200 * frac;
        const env = Math.sin(Math.PI * frac);
        ch[i] = 0.28 * env * Math.sin(2 * Math.PI * freq * t);
      } else {
        const cadence = 0.45 + 0.55 * Math.max(0, Math.sin(2 * Math.PI * 3.2 * t));
        const edge = Math.min(1.0, (totalSamples - i) / (0.04 * sr));
        ch[i] = (Math.random() * 2 - 1) * 0.28 * cadence * edge;
      }
    }

    const src = this.audioCtx.createBufferSource();
    src.buffer = buffer;

    const hp = this.audioCtx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = 300;
    const lp = this.audioCtx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 3400;

    const gain = this.audioCtx.createGain();
    gain.gain.value = 0.85;

    src.connect(hp);
    hp.connect(lp);
    lp.connect(gain);
    gain.connect(this.audioCtx.destination);

    this._sources = [src];
    this.active = true;
    this._updateButtonState(true);

    src.onended = () => {
      if (this.active) {
        this.stop();
      }
    };
    src.start();

    if (this.stopTimerId) clearTimeout(this.stopTimerId);
    this.stopTimerId = setTimeout(() => {
      this.stop();
    }, Math.round((AecEchoTestBurstPlayer.DURATION_SEC + 0.1) * 1000));
    return true;
  }

  async stop() {
    if (this.stopTimerId) {
      clearTimeout(this.stopTimerId);
      this.stopTimerId = null;
    }
    this.active = false;
    for (const s of this._sources) {
      try { s.onended = null; s.stop(); } catch (_err) { /* ignore */ }
    }
    this._sources = [];
    this._updateButtonState(false);

    const bridge = window.phase2Bridge || null;
    const shouldResume = this.resumeMonitorAfter;
    this.resumeMonitorAfter = false;
    if (shouldResume && bridge && bridge.monitorEnabled && !bridge.isRecording && !bridge.player.isPlaying()) {
      await bridge.player.start('/api/audio/monitor/stream', (reason) => {
        bridge._handleMonitorStreamEnded(reason);
      });
      bridge._updateTransportButtons();
    }
    return true;
  }
}

// Used only until the server reports its settings schema_version via GET /api/state.
// Must equal SettingsSchemaConstants.CURRENT_SCHEMA_VERSION (enforced by tests/test_api/test_gui_contract.py).
const SETTINGS_SCHEMA_FALLBACK_VERSION = 4;

/**
 * Task 21-001A: endpoints, limits, ids and labels for manual settings export / import.
 * Mirrors ApiRouteConstants, SettingsExportConstants and ImportAction on the server.
 */
class SettingsTransferConstants {
  static EXPORT_ENDPOINT = '/api/settings/export';
  static IMPORT_ENDPOINT = '/api/settings/import';
  // ApiRouteConstants.MAX_BODY_BYTES: the server rejects a larger wire payload with 400.
  static MAX_FILE_BYTES = 1048576;
  static MIME_JSON = 'application/json';
  static FALLBACK_FILENAME = 'resonantaudio-settings.json';
  static DOWNLOAD_REVOCATION_MS = 1000;
  static OFFLINE_HINT = 'Start the Python backend (python main.py) to export or import settings files.';
  static ACTION_ORDER = ['applied', 'clamped', 'rejected', 'skipped'];
  static ACTION_LABELS = {
    applied: 'Applied',
    clamped: 'Clamped',
    rejected: 'Rejected',
    skipped: 'Skipped'
  };
  static SECTION_LABELS = {
    global: 'Global audio settings',
    nodes: 'Node parameters',
    graph: 'Graph wiring',
    layout: 'Canvas layout',
    ui: 'Window state',
    live: 'Live runtime',
    persist: 'Local storage',
    '$': 'Settings file'
  };
  static IDS = {
    exportButton: 'btn-export-settings',
    importButton: 'btn-import-settings',
    fileInput: 'settings-import-input',
    modal: 'import-report-modal',
    summary: 'import-report-summary',
    notes: 'import-report-notes',
    groups: 'import-report-groups'
  };
  static TOASTS = {
    fileTooLarge: 'Import refused: the file is larger than 1 MiB.',
    fileNotJson: 'Import refused: the file is not valid JSON.',
    fileNotObject: 'Import refused: the file root must be a JSON object.',
    fileUnreadable: 'Import failed: the selected file could not be read.',
    exportFailed: 'Export failed: {reason}',
    exported: '↓ Exported {filename}',
    importFailed: 'Import refused: {reason}',
    imported: '↑ Imported {applied} applied · {clamped} clamped · {rejected} rejected · {skipped} skipped',
    refused: '↑ Import refused: this file was written by a newer settings version.',
    reportEmpty: 'The file contained no importable settings field.'
  };
}

/** Renders a tolerant-import report into the shared settings modal scaffold (no second dialog). */
class SettingsImportReportPresenter {
  static escape(value) {
    return String(value === null || value === undefined ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  static formatValue(value) {
    if (value === null || value === undefined) return '—';
    if (typeof value === 'object') return Array.isArray(value) ? 'array' : 'object';
    return SettingsImportReportPresenter.escape(value);
  }

  static sectionOf(path) {
    const head = String(path || '').split('.')[0];
    return SettingsTransferConstants.SECTION_LABELS[head] || head || 'Settings file';
  }

  static groupKeyOf(path) {
    const parts = String(path || '').split('.');
    return parts.length > 1 ? parts.slice(0, 2).join('.') : parts[0];
  }

  static buildChips(summary) {
    const counts = summary || {};
    return SettingsTransferConstants.ACTION_ORDER.map((action) => (
      `<span class="import-chip import-${action}">` +
      `<span>${SettingsTransferConstants.ACTION_LABELS[action]}</span>` +
      `<span class="import-chip-count">${Number(counts[action] || 0)}</span></span>`
    )).join('');
  }

  static buildRow(entry) {
    const action = String(entry && entry.action ? entry.action : 'skipped');
    return (
      `<div class="import-report-row">` +
      `<span class="import-cell import-path">${SettingsImportReportPresenter.escape(entry.path)}</span>` +
      `<span class="import-cell import-action import-${action}">${SettingsImportReportPresenter.escape(action)}</span>` +
      `<span class="import-cell">${SettingsImportReportPresenter.formatValue(entry.from)}</span>` +
      `<span class="import-cell">${SettingsImportReportPresenter.formatValue(entry.to)}</span>` +
      `<span class="import-cell">${SettingsImportReportPresenter.escape(entry.reason)}</span>` +
      `</div>`
    );
  }

  static buildGroups(entries) {
    const order = [];
    const grouped = new Map();
    (Array.isArray(entries) ? entries : []).forEach((entry) => {
      const section = SettingsImportReportPresenter.sectionOf(entry.path);
      const key = SettingsImportReportPresenter.groupKeyOf(entry.path);
      const groupKey = `${section}::${key}`;
      if (!grouped.has(groupKey)) {
        grouped.set(groupKey, { title: key, section, rows: [] });
        order.push(groupKey);
      }
      grouped.get(groupKey).rows.push(entry);
    });
    return order.map((groupKey) => {
      const group = grouped.get(groupKey);
      return (
        `<div class="import-report-group">` +
        `<div class="import-report-group-title"><span>${SettingsImportReportPresenter.escape(group.title)}</span>` +
        `<span>${SettingsImportReportPresenter.escape(group.section)} · ${group.rows.length}</span></div>` +
        `<div class="import-report-rows">${group.rows.map((entry) => SettingsImportReportPresenter.buildRow(entry)).join('')}</div>` +
        `</div>`
      );
    }).join('');
  }

  static render(report) {
    const summary = document.getElementById(SettingsTransferConstants.IDS.summary);
    const notes = document.getElementById(SettingsTransferConstants.IDS.notes);
    const groups = document.getElementById(SettingsTransferConstants.IDS.groups);
    if (!summary || !notes || !groups) return false;
    const payload = report && typeof report === 'object' ? report : {};
    summary.innerHTML = SettingsImportReportPresenter.buildChips(payload.summary);
    const noteList = Array.isArray(payload.notes) ? payload.notes : [];
    notes.innerHTML = noteList.map((note) => (
      `<div class="import-report-note">• ${SettingsImportReportPresenter.escape(note)}</div>`
    )).join('');
    const entries = Array.isArray(payload.entries) ? payload.entries : [];
    groups.innerHTML = entries.length
      ? SettingsImportReportPresenter.buildGroups(entries)
      : `<div class="import-report-note">${SettingsTransferConstants.TOASTS.reportEmpty}</div>`;
    return true;
  }
}

class Phase2WorkstationBridge {
  static TELEMETRY_POLL_MS = 160;
  static DSP_HEALTH_POLL_MS = 5000;
  static PREVIEW_DEBOUNCE_MS = 50;
  static ALL_CANVAS_NODES = [
    'input',
    'anc_input',
    'anc_filter',
    'aec',
    'gate',
    'denoise',
    'hpf',
    'comp',
    'eq',
    'limiter',
    'output'
  ];
  static CANONICAL_MAIN_CHAIN = [
    'input',
    'anc_filter',
    'aec',
    'gate',
    'denoise',
    'hpf',
    'comp',
    'eq',
    'limiter',
    'output'
  ];

  constructor() {
    this.online = false;
    this.isHydrating = false;
    this.monitorEnabled = false;
    this.wasMonitorBeforeRec = false;
    this.isRecording = false;
    this.recStartEpochMs = 0;
    this.recTimerId = null;
    this.telemetryTimerId = null;
    this.healthTimerId = null;
    this.latestDspHealth = null;
    this.latestDspErrors = null;
    this.toastTimerId = null;
    this.previewTimerId = null;
    this.latestRecordingId = null;
    this.latestTelemetry = null;
    this.modalPreviewBound = false;
    this.inputDevices = [];
    this.playbackOutputs = [];
    this.settingsSchemaVersion = SETTINGS_SCHEMA_FALLBACK_VERSION;
    this.environment = {
      mode: 'full_workstation',
      label: 'Full Workstation',
      implemented_only: false,
      implemented_nodes: [],
      locked_nodes: []
    };
    this.generalMonitorCustom = false;
    this.generalMonitorIds = new Set();
    this.multiAuditionIds = this.generalMonitorIds;
    this.keepAecOnMonitor = true;
    this.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
    this._auditionRequestSeq = 0;
    this.player = new BrowserAudioMonitorPlayer();
  }

  _bindPopupLivePreview() {
    if (this.modalPreviewBound) return true;
    const body = document.getElementById('popup-node-body');
    if (!body) return false;
    const onMutate = () => {
      if (this.online && currentNodeType && tempState) {
        this.scheduleNodePreview(currentNodeType, tempState);
      }
    };
    body.addEventListener('input', onMutate);
    body.addEventListener('change', onMutate);
    this.modalPreviewBound = true;
    return true;
  }

  isNodeLocked(nodeId) {
    if (!this.environment || !this.environment.implemented_only) return false;
    return Array.isArray(this.environment.locked_nodes)
      && this.environment.locked_nodes.includes(nodeId);
  }

  applyEnvironmentState(env) {
    if (!env || typeof env !== 'object') return false;
    this.environment = env;

    const pill = document.getElementById('top-bar-env-pill');
    const lbl = document.getElementById('top-bar-env-label');
    const isTestEnv = Boolean(env.implemented_only);
    if (pill) {
      pill.style.display = isTestEnv ? 'inline-flex' : 'none';
    }
    if (lbl && typeof env.label === 'string') {
      lbl.textContent = env.label;
    }

    for (const nid of Phase2WorkstationBridge.ALL_CANVAS_NODES) {
      const el = document.getElementById(this._toDomNodeId(nid));
      if (!el) continue;
      const locked = this.isNodeLocked(nid);
      el.classList.toggle('node-locked', locked);
      const header = el.querySelector('.node-header');
      if (header) {
        const existingBadge = header.querySelector('.node-locked-badge');
        if (locked && !existingBadge) {
          const badge = document.createElement('span');
          badge.className = 'node-locked-badge';
          badge.textContent = 'LOCKED';
          header.appendChild(badge);
        } else if (!locked && existingBadge) {
          existingBadge.remove();
        }
      }
    }
    renderDropupMenu();
    for (const nid of Array.from(this.generalMonitorIds)) {
      if (this.isNodeLocked(nid)) {
        this.generalMonitorIds.delete(nid);
      }
    }
    this._applyGeneralMonitorCardVisuals();
    this.refreshMonitorIndicators();
    return true;
  }

  async init() {
    this._bindPopupLivePreview();
    this._bindSettingsImportInput();
    if (window.location.protocol === 'file:') {
      this._setOfflineBadge('Mockup Mode');
      this.applyDspHealth(null, null);
      this.refreshMonitorIndicators();
      this._updateSettingsTransferAvailability();
      return false;
    }
    this.isHydrating = true;
    try {
      const res = await fetch('/api/health', { cache: 'no-store' });
      if (!res.ok) throw new Error('Health check failed');
      const health = await res.json();
      if (!health || !health.success) throw new Error('Backend unhealthy');

      this.online = true;
      await this.loadDevices();
      await this.loadInitialState();
      await this.refreshRecordingCount();
      this._startTelemetryPolling();
      this._startDspHealthPolling();
      this.refreshMonitorIndicators();
      this._updateSettingsTransferAvailability();
      return true;
    } catch (_err) {
      this.online = false;
      this._setOfflineBadge('Offline');
      this.applyDspHealth(null, null);
      this.refreshMonitorIndicators();
      this._updateSettingsTransferAvailability();
      return false;
    } finally {
      this.isHydrating = false;
    }
  }

  _toDomNodeId(canonicalId) {
    if (!canonicalId) return '';
    if (canonicalId.startsWith('node-')) return canonicalId;
    return `node-${canonicalId.replace(/_/g, '-')}`;
  }

  _fromDomNodeId(domId) {
    if (!domId) return '';
    const stripped = domId.startsWith('node-') ? domId.slice(5) : domId;
    return stripped.replace(/-/g, '_');
  }

  _setAuditionPillText(label) {
    const auditionPill = document.getElementById('audition-status');
    if (!auditionPill) return false;
    auditionPill.textContent = 'Monitoring: ';
    const span = document.createElement('span');
    span.textContent = String(label || 'Master Output');
    auditionPill.appendChild(span);
    return true;
  }

  _applyHydratedSettings(settings, status) {
    if (!settings || typeof settings !== 'object') return false;
    if (Number.isInteger(settings.schema_version) && settings.schema_version > 0) {
      this.settingsSchemaVersion = settings.schema_version;
    }
    this.isHydrating = true;
    try {
      const g = settings.global || {};
      if (g.app_mode === 'adv' || g.app_mode === 'basic') {
        globalState.appMode = g.app_mode;
        currentConfigMode = g.app_mode;
      }
      if (typeof g.active_overarching === 'string' && g.active_overarching) {
        globalState.activeOverarching = g.active_overarching;
      }
      if (typeof g.hardware_tier === 'string' && ['budget', 'mid', 'high'].includes(g.hardware_tier)) {
        globalState.hardwareTier = g.hardware_tier;
      }
      if (g.buffer_size) {
        globalState.buffer = String(g.buffer_size);
        const bufEl = document.getElementById('cfg-buffer');
        if (bufEl) bufEl.value = globalState.buffer;
      }
      if (typeof g.monitor_device_name === 'string' && g.monitor_device_name) {
        globalState.phones = g.monitor_device_name;
      }

      const micEl = document.getElementById('cfg-mic');
      if (micEl && micEl.options.length > 0) {
        let matchedIdx = -1;
        let defaultOptIdx = -1;
        const targetName = typeof g.input_device_name === 'string' ? g.input_device_name.trim().toLowerCase() : '';
        const targetIdx = typeof g.input_device_index === 'number' ? String(g.input_device_index) : null;
        for (let i = 0; i < micEl.options.length; i++) {
          const opt = micEl.options[i];
          if (opt.getAttribute('data-is-default') === 'true' && defaultOptIdx < 0) {
            defaultOptIdx = i;
          }
          if (targetName && opt.value.toLowerCase() === targetName) {
            matchedIdx = i;
            break;
          }
          if (!targetName && matchedIdx < 0 && targetIdx !== null && opt.getAttribute('data-device-index') === targetIdx) {
            matchedIdx = i;
          }
        }
        if (matchedIdx >= 0) {
          micEl.selectedIndex = matchedIdx;
        } else if (defaultOptIdx >= 0) {
          micEl.selectedIndex = defaultOptIdx;
        } else {
          micEl.selectedIndex = 0;
        }
        const activeOpt = micEl.options[micEl.selectedIndex];
        if (activeOpt) {
          globalState.mic = activeOpt.value;
          nodeStates.input.dev = activeOpt.value;
          const devLabel = document.getElementById('stat-input-dev');
          if (devLabel) {
            const parts = activeOpt.value.split(' ');
            devLabel.textContent = parts.slice(0, 2).join(' ');
          }
        }
      }

      const savedNodes = settings.nodes || {};
      for (const [nid, saved] of Object.entries(savedNodes)) {
        if (!saved || typeof saved !== 'object') continue;
        if (!nodeStates[nid]) nodeStates[nid] = {};
        if (saved.params && typeof saved.params === 'object') {
          Object.assign(nodeStates[nid], JSON.parse(JSON.stringify(saved.params)));
        }
        nodeStates[nid].mode = saved.mode === 'adv' ? 'adv' : 'basic';
        nodeStates[nid].bypassed = Boolean(saved.bypassed);
        if (saved.active_preset) {
          nodeStates[nid]._activePreset = saved.active_preset;
        } else {
          delete nodeStates[nid]._activePreset;
        }
        const el = document.getElementById(this._toDomNodeId(nid));
        if (el) {
          el.classList.toggle('bypassed', nodeStates[nid].bypassed);
        }
        updateNodeCardStats(nid, nodeStates[nid]);
      }

      const graphSec = settings.graph || {};
      if (Array.isArray(graphSec.active_nodes) && graphSec.active_nodes.length > 0) {
        activeNodes.clear();
        for (const nid of graphSec.active_nodes) {
          activeNodes.add(nid);
        }
        for (const known of Phase2WorkstationBridge.ALL_CANVAS_NODES) {
          const el = document.getElementById(this._toDomNodeId(known));
          if (el) {
            el.classList.toggle('is-hidden', !activeNodes.has(known));
          }
        }
        updateContainerLayout();
        renderDropupMenu();
      }

      if (Array.isArray(graphSec.edges)) {
        graphEdges = graphSec.edges.map((edge, idx) => {
          const fromNode = this._toDomNodeId(edge.source_id);
          const toNode = this._toDomNodeId(edge.target_id);
          const isAnc = edge.target_port === 'anc' || edge.source_id === 'anc_input';
          let toPin = 'pin-in';
          if (toNode === 'node-anc-filter') {
            toPin = edge.target_port === 'anc' ? 'pin-in-anc' : 'pin-in-main';
          }
          return {
            id: `hydrated_e_${idx + 1}`,
            fromNode,
            fromPin: 'pin-out',
            toNode,
            toPin,
            isAnc
          };
        });
      }

      const layoutSec = settings.layout || {};
      if (layoutSec.node_positions && typeof layoutSec.node_positions === 'object') {
        for (const [domId, pos] of Object.entries(layoutSec.node_positions)) {
          if (!pos || typeof pos.x !== 'number' || typeof pos.y !== 'number') continue;
          nodePositions[domId] = { x: pos.x, y: pos.y };
          const el = document.getElementById(domId);
          if (el) {
            el.style.left = `${pos.x}px`;
            el.style.top = `${pos.y}px`;
          }
        }
      }

      const uiSec = settings.ui || {};
      if (typeof uiSec.window_width === 'number' && typeof uiSec.window_height === 'number') {
        setWindowSize(uiSec.window_width, uiSec.window_height, true);
      }

      const aud = graphSec.audition;
      if (aud && Array.isArray(aud.selected_node_ids)) {
        this._syncAuditionStateFromServer(aud);
      } else {
        this.refreshMonitorIndicators();
      }

      updateTopBarModeDisplay();
      updateTopBarPresetDisplay();
      setHardwareTier(globalState.hardwareTier || 'high', true);
      drawWires();

      const storageEl = document.getElementById('settings-storage-path');
      if (storageEl && status && typeof status.storage_location === 'string') {
        storageEl.textContent = status.storage_location;
        storageEl.title = status.storage_location;
      }
      return true;
    } finally {
      this.isHydrating = false;
    }
  }

  _setOfflineBadge(label) {
    const dot = document.getElementById('live-backend-dot');
    const txt = document.getElementById('live-telemetry-text');
    if (dot) dot.className = 'live-dot dot-offline';
    if (txt) txt.textContent = label;
    return true;
  }

  showToast(message, variant = '', durationMs = 3600, linkSpec = null) {
    const el = document.getElementById('live-toast');
    if (!el) return false;
    el.textContent = String(message);
    if (linkSpec && typeof linkSpec.href === 'string' && typeof linkSpec.text === 'string') {
      el.appendChild(document.createTextNode(' — '));
      const link = document.createElement('a');
      link.href = linkSpec.href;
      link.textContent = linkSpec.text;
      el.appendChild(link);
    }
    el.className = 'live-toast visible' + (variant ? ` toast-${variant}` : '');
    if (this.toastTimerId) clearTimeout(this.toastTimerId);
    this.toastTimerId = setTimeout(() => {
      el.classList.remove('visible');
    }, durationMs);
    return true;
  }

  async loadDevices() {
    try {
      const res = await fetch('/api/devices', { cache: 'no-store' });
      const json = await res.json();
      if (!json || !json.success || !json.data) return false;
      this.playbackOutputs = Array.isArray(json.data.playback_outputs) ? json.data.playback_outputs : [];
      const inputs = json.data.inputs || [];
      this.inputDevices = inputs;
      const micSelect = document.getElementById('cfg-mic');
      if (!micSelect || inputs.length === 0) return false;

      micSelect.innerHTML = '';
      for (const dev of inputs) {
        const opt = document.createElement('option');
        opt.value = dev.name;
        opt.setAttribute('data-device-index', String(dev.index));
        opt.setAttribute('data-is-default', dev.is_default ? 'true' : 'false');
        const devRates = Array.isArray(dev.rates) ? dev.rates : (Array.isArray(dev.supported_rates) ? dev.supported_rates : []);
        const rates = devRates.length > 0
          ? `${(devRates[0] / 1000).toFixed(devRates[0] % 1000 === 0 ? 0 : 1)} kHz`
          : '48 kHz';
        opt.textContent = `[${dev.host_api}] ${dev.name} (${rates})${dev.is_default ? ' ★' : ''}`;
        if (dev.is_default) opt.selected = true;
        micSelect.appendChild(opt);
      }

      const activeOpt = micSelect.options[micSelect.selectedIndex];
      if (activeOpt) {
        globalState.mic = activeOpt.value;
        nodeStates.input.dev = activeOpt.value;
        const devLabel = document.getElementById('stat-input-dev');
        if (devLabel) {
          const parts = activeOpt.value.split(' ');
          devLabel.textContent = parts.slice(0, 2).join(' ');
        }
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  async loadInitialState() {
    try {
      const res = await fetch('/api/state', { cache: 'no-store' });
      const json = await res.json();
      if (!json || !json.success || !json.data) return false;
      const cfg = json.data.engine_config || {};
      if (cfg.buffer_size) {
        globalState.buffer = String(cfg.buffer_size);
        const bufEl = document.getElementById('cfg-buffer');
        if (bufEl) bufEl.value = globalState.buffer;
      }
      this.monitorEnabled = Boolean(cfg.monitor_enabled);
      if (!this.monitorEnabled && this.player.isPlaying()) {
        await this.player.stop();
      }
      if (json.data.environment) {
        this.applyEnvironmentState(json.data.environment);
      }
      if (json.data.settings) {
        this._applyHydratedSettings(json.data.settings, json.data.settings_status || null);
      }
      if (json.data.audition && Array.isArray(json.data.audition.selected_node_ids)) {
        this._syncAuditionStateFromServer(json.data.audition);
      }
      if (json.data.environment) {
        this.applyEnvironmentState(json.data.environment);
      }
      this.isRecording = Boolean(json.data.is_recording);
      this.applyDspHealth(
        json.data[DspHealthUiConstants.HEALTH_KEY],
        json.data[DspHealthUiConstants.ERRORS_KEY]
      );
      this._updateTransportButtons();
      return true;
    } catch (_err) {
      return false;
    }
  }

  async refreshRecordingCount() {
    try {
      const res = await fetch('/api/recordings', { cache: 'no-store' });
      const json = await res.json();
      const count = json && json.data ? Number(json.data.count || 0) : 0;
      const badge = document.getElementById('live-rec-count');
      if (badge) badge.textContent = String(count);
      return count;
    } catch (_err) {
      return 0;
    }
  }

  async toggleMonitor() {
    if (!this.online) {
      this.showToast('Start the Python backend (python main.py -w 8765 -hl) for live browser monitoring.', 'error');
      return false;
    }
    if (this.isRecording) {
      this.showToast('Live monitoring is muted while Dual-Track A/B Recording is active. Stop recording first.', 'error');
      return false;
    }

    const nextEnabled = !(this.monitorEnabled && this.player.isPlaying());
    try {
      if (nextEnabled) {
        // Prepare AudioContext synchronously within the click gesture before awaiting fetch
        await this.player.prepareAudioContext();
      }
      const res = await fetch('/api/monitor', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled: nextEnabled })
      });
      const json = await res.json();
      if (!res.ok || !json.success) {
        if (nextEnabled) await this.player.stop();
        this.monitorEnabled = false;
        this._updateTransportButtons();
        this.showToast(`Monitor error: ${json.message || 'Unable to start audio device'}`, 'error');
        return false;
      }

      this.monitorEnabled = nextEnabled;
      if (nextEnabled) {
        const streamUrl = (json.data && json.data.stream_url) || '/api/audio/monitor/stream';
        await this.player.start(streamUrl, (reason) => {
          this._handleMonitorStreamEnded(reason);
        });
        this.showToast('🎧 Live browser monitoring active (48 kHz mono → active browser output)', 'success');
      } else {
        await this.player.stop();
        this.showToast('Monitoring paused');
      }
      this._updateTransportButtons();
      return true;
    } catch (err) {
      if (nextEnabled) await this.player.stop();
      this._updateTransportButtons();
      this.showToast(`Monitor connection failed: ${err.message}`, 'error');
      return false;
    }
  }

  _handleMonitorStreamEnded(reason) {
    if (!this.isRecording) {
      this.monitorEnabled = false;
      this.showToast(`Monitor stream ended: ${reason || 'disconnected'}`, 'error');
    }
    this._updateTransportButtons();
    return true;
  }

  async toggleRecord() {
    if (!this.online) {
      this.showToast('Start the Python backend to capture synchronized Raw + Filter WAV takes.', 'error');
      return false;
    }

    if (!this.isRecording) {
      this.wasMonitorBeforeRec = this.monitorEnabled;
      if (this.player.isPlaying()) {
        await this.player.stop();
      }
      try {
        const res = await fetch('/api/recordings/start', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({})
        });
        const json = await res.json();
        if (!res.ok || !json.success) {
          this.showToast(`Recording error: ${json.message || 'Unable to start recording'}`, 'error');
          return false;
        }
        this.isRecording = true;
        this.recStartEpochMs = Date.now();
        this._startRecTimer();
        this._updateTransportButtons();
        const label = (json.data && json.data.audition && json.data.audition.label) || 'Selected Monitor';
        this.showToast(`⏺ Recording Raw Mic + ${label} (live monitoring muted)`, 'success');
        return true;
      } catch (err) {
        this.showToast(`Recording failed: ${err.message}`, 'error');
        return false;
      }
    }

    // Stop active recording
    try {
      const res = await fetch('/api/recordings/stop', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      const json = await res.json();
      this.isRecording = false;
      this._stopRecTimer();
      await this.refreshRecordingCount();

      if (this.wasMonitorBeforeRec && this.monitorEnabled) {
        await this.player.start('/api/audio/monitor/stream', (reason) => {
          this._handleMonitorStreamEnded(reason);
        });
      }
      this._updateTransportButtons();

      if (res.ok && json.success && json.data) {
        const d = json.data;
        this.latestRecordingId = d.recording_id || null;
        const reviewHref = `review.html?id=${encodeURIComponent(d.recording_id)}`;
        const popupReviewBtn = document.getElementById('popup-review-btn');
        if (popupReviewBtn) popupReviewBtn.href = reviewHref;
        const topReviewBtn = document.getElementById('btn-review-ab');
        if (topReviewBtn) topReviewBtn.href = reviewHref;
        this.showToast(
          `✓ Saved ${d.audition_label} (${Number(d.duration_sec).toFixed(1)}s)`,
          'success',
          6500,
          { href: reviewHref, text: 'Open Side-by-Side A/B Review ↗' }
        );
        return true;
      }
      this.showToast(`Recording finalize warning: ${json.message || 'Unknown error'}`, 'error');
      return false;
    } catch (err) {
      this.isRecording = false;
      this._stopRecTimer();
      this._updateTransportButtons();
      this.showToast(`Stop recording failed: ${err.message}`, 'error');
      return false;
    }
  }

  _startRecTimer() {
    this._stopRecTimer();
    this.recTimerId = setInterval(() => {
      const sec = Math.floor((Date.now() - this.recStartEpochMs) / 1000);
      const mins = Math.floor(sec / 60);
      const rem = sec % 60;
      const text = `Stop ${mins}:${rem < 10 ? '0' : ''}${rem}`;
      const lbl = document.getElementById('live-record-label');
      if (lbl) lbl.textContent = text;
      const popupLbl = document.getElementById('popup-rec-label');
      if (popupLbl) popupLbl.textContent = text;
    }, 250);
    return true;
  }

  _stopRecTimer() {
    if (this.recTimerId) {
      clearInterval(this.recTimerId);
      this.recTimerId = null;
    }
    return true;
  }

  _updateTransportButtons() {
    const monBtn = document.getElementById('btn-live-monitor');
    const monLbl = document.getElementById('live-monitor-label');
    const recBtn = document.getElementById('btn-live-record');
    const recLbl = document.getElementById('live-record-label');
    const popupRecBtn = document.getElementById('popup-rec-btn');
    const popupRecLbl = document.getElementById('popup-rec-label');

    if (monBtn && monLbl) {
      if (this.isRecording) {
        monBtn.className = 'live-pill-btn is-muted-note';
        monLbl.textContent = 'MUTED (REC)';
      } else if (this.monitorEnabled && this.player.isPlaying()) {
        monBtn.className = 'live-pill-btn is-active';
        monLbl.textContent = 'ON';
      } else if (this.monitorEnabled && !this.player.isPlaying()) {
        monBtn.className = 'live-pill-btn is-muted-note';
        monLbl.textContent = 'CLICK TO LISTEN';
      } else {
        monBtn.className = 'live-pill-btn';
        monLbl.textContent = 'OFF';
      }
    }

    if (recBtn && recLbl) {
      recBtn.classList.toggle('is-recording', this.isRecording);
      if (!this.isRecording) {
        recLbl.textContent = 'Rec A/B';
      }
    }
    if (popupRecBtn && popupRecLbl) {
      popupRecBtn.classList.toggle('is-recording', this.isRecording);
      if (!this.isRecording) {
        popupRecLbl.textContent = 'Rec Solo A/B';
      }
    }
    return true;
  }

  async syncGlobalSettings(payload) {
    if (!this.online) return false;
    try {
      const body = {};
      if (payload.buffer !== undefined) body.buffer = payload.buffer;
      if (typeof payload.mic === 'string') body.mic = payload.mic;
      if (typeof payload.phones === 'string') body.phones = payload.phones;
      if (typeof payload.app_mode === 'string') body.app_mode = payload.app_mode;
      if (typeof payload.active_overarching === 'string') {
        body.active_overarching = payload.active_overarching;
      }
      if (typeof payload.hardware_tier === 'string') body.hardware_tier = payload.hardware_tier;
      if (typeof payload.input_device_index === 'number' && !Number.isNaN(payload.input_device_index)) {
        body.input_device_index = payload.input_device_index;
      }
      const res = await fetch('/api/global', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      const json = await res.json();
      if (!res.ok || !json.success) {
        this.showToast(`Audio config error: ${json.message}`, 'error');
        return false;
      }
      if (!payload.silent) {
        const msg = payload.buffer
          ? `Settings saved (${payload.buffer} samples)`
          : 'Global settings saved';
        this.showToast(msg, 'success', 2400);
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  async syncLayout(payload) {
    if (!this.online || this.isHydrating) return false;
    try {
      const res = await fetch('/api/layout', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      return res.ok;
    } catch (_err) {
      return false;
    }
  }

  async syncFullSettingsSnapshot() {
    if (!this.online) return false;
    try {
      const micEl = document.getElementById('cfg-mic');
      const selectedOpt = micEl && micEl.options[micEl.selectedIndex];
      const deviceIdxAttr = selectedOpt ? selectedOpt.getAttribute('data-device-index') : null;
      const nodesPayload = {};
      for (const [nid, st] of Object.entries(nodeStates)) {
        const cleanParams = {};
        for (const [k, v] of Object.entries(st)) {
          if (!['mode', 'bypassed', '_activePreset'].includes(k)) {
            cleanParams[k] = v;
          }
        }
        nodesPayload[nid] = {
          enabled: !st.bypassed,
          bypassed: Boolean(st.bypassed),
          mode: st.mode || globalState.appMode,
          active_preset: st._activePreset || null,
          params: cleanParams
        };
      }
      const unlockedNodes = Array.from(activeNodes).filter((nid) => !this.isNodeLocked(nid));
      const edgesPayload = graphEdges
        .filter((e) => !this.isNodeLocked(this._fromDomNodeId(e.fromNode)) && !this.isNodeLocked(this._fromDomNodeId(e.toNode)))
        .map((e) => ({
          source_id: this._fromDomNodeId(e.fromNode),
          target_id: this._fromDomNodeId(e.toNode),
          target_port: e.toPin === 'pin-in-anc' ? 'anc' : 'main'
        }));
      const docPayload = {
        schema_version: this.settingsSchemaVersion,
        global: {
          app_mode: globalState.appMode,
          active_overarching: globalState.activeOverarching,
          hardware_tier: globalState.hardwareTier,
          input_device_name: globalState.mic,
          input_device_index: deviceIdxAttr !== null ? parseInt(deviceIdxAttr, 10) : null,
          monitor_device_name: globalState.phones,
          buffer_size: parseInt(globalState.buffer, 10)
        },
        nodes: nodesPayload,
        graph: {
          active_nodes: unlockedNodes,
          edges: edgesPayload
        },
        layout: {
          node_positions: nodePositions
        },
        ui: {
          window_width: currentWinWidth,
          window_height: currentWinHeight
        }
      };
      const res = await fetch('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ settings: docPayload })
      });
      const json = await res.json();
      if (!res.ok || !json.success) {
        this.showToast(`Settings sync error: ${json.message || 'Invalid settings'}`, 'error');
        return false;
      }
      this.showToast(`Preset & settings saved (${globalState.buffer} samples)`, 'success', 2600);
      return true;
    } catch (_err) {
      return false;
    }
  }

  async resetAllSettings() {
    if (!this.online) {
      this.showToast('Start the Python backend to reset persisted settings.', 'error');
      return false;
    }
    try {
      const res = await fetch('/api/settings/reset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      const json = await res.json();
      if (!res.ok || !json.success || !json.data) {
        this.showToast(`Reset error: ${json.message || 'Unable to reset'}`, 'error');
        return false;
      }
      if (this.player.isPlaying()) {
        await this.player.stop();
      }
      this.monitorEnabled = false;
      this._updateTransportButtons();
      this._applyHydratedSettings(json.data.settings, json.data.settings_status || null);
      openGlobalPopup();
      this.showToast('↺ Settings reset to factory defaults', 'success', 2800);
      return true;
    } catch (err) {
      this.showToast(`Reset failed: ${err.message}`, 'error');
      return false;
    }
  }

  _setSettingsTransferEnabled(enabled, hint) {
    const ids = SettingsTransferConstants.IDS;
    [ids.exportButton, ids.importButton].forEach((id) => {
      const btn = document.getElementById(id);
      if (!btn) return;
      btn.disabled = !enabled;
      btn.title = enabled ? hint : SettingsTransferConstants.OFFLINE_HINT;
    });
    return true;
  }

  _updateSettingsTransferAvailability() {
    if (!this.online) {
      return this._setSettingsTransferEnabled(false, '');
    }
    return this._setSettingsTransferEnabled(
      true,
      'Saves the audio setup (global settings, node parameters, wiring, layout) as a JSON file'
    );
  }

  _bindSettingsImportInput() {
    const input = document.getElementById(SettingsTransferConstants.IDS.fileInput);
    if (!input || input.dataset.settingsBound === '1') return false;
    input.dataset.settingsBound = '1';
    input.addEventListener('change', (event) => {
      const file = event.target.files && event.target.files[0];
      event.target.value = '';
      if (file) {
        this.importFile(file);
      }
    });
    return true;
  }

  async exportSettings() {
    if (!this.online) {
      this.showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', 4200);
      return false;
    }
    try {
      const res = await fetch(SettingsTransferConstants.EXPORT_ENDPOINT, { cache: 'no-store' });
      const json = await res.json();
      if (!res.ok || !json.success || !json.data || !json.data.document) {
        this.showToast(
          SettingsTransferConstants.TOASTS.exportFailed.replace(
            '{reason}',
            json && json.message ? json.message : 'server refused the export'
          ),
          'error',
          4200
        );
        return false;
      }
      const filename = json.data.filename || SettingsTransferConstants.FALLBACK_FILENAME;
      const written = this._triggerBrowserDownload(
        JSON.stringify(json.data.document, null, 2),
        filename,
        SettingsTransferConstants.MIME_JSON
      );
      if (written) {
        this.showToast(
          SettingsTransferConstants.TOASTS.exported.replace('{filename}', filename),
          'success',
          3200
        );
      }
      return written;
    } catch (err) {
      this.showToast(
        SettingsTransferConstants.TOASTS.exportFailed.replace('{reason}', err.message),
        'error',
        4200
      );
      return false;
    }
  }

  _triggerBrowserDownload(text, filename, mime) {
    try {
      const blob = new Blob([text], { type: mime });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      document.body.removeChild(anchor);
      setTimeout(() => URL.revokeObjectURL(url), SettingsTransferConstants.DOWNLOAD_REVOCATION_MS);
      return true;
    } catch (_err) {
      return false;
    }
  }

  openUserSettingsImport() {
    if (!this.online) {
      this.showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', 4200);
      return false;
    }
    const input = document.getElementById(SettingsTransferConstants.IDS.fileInput);
    if (!input) return false;
    input.value = '';
    input.click();
    return true;
  }

  async importFile(file) {
    if (!this.online) {
      this.showToast(SettingsTransferConstants.OFFLINE_HINT, 'error', 4200);
      return false;
    }
    if (!file) return false;
    if (file.size > SettingsTransferConstants.MAX_FILE_BYTES) {
      this.showToast(SettingsTransferConstants.TOASTS.fileTooLarge, 'error', 5000);
      return false;
    }
    let parsed = null;
    try {
      const text = await file.text();
      parsed = JSON.parse(text);
    } catch (_err) {
      this.showToast(SettingsTransferConstants.TOASTS.fileNotJson, 'error', 5000);
      return false;
    }
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      this.showToast(SettingsTransferConstants.TOASTS.fileNotObject, 'error', 5000);
      return false;
    }
    try {
      const res = await fetch(SettingsTransferConstants.IMPORT_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': SettingsTransferConstants.MIME_JSON },
        body: JSON.stringify(parsed)
      });
      const json = await res.json();
      if (!json || !json.data) {
        this.showToast(
          SettingsTransferConstants.TOASTS.importFailed.replace(
            '{reason}',
            json && json.message ? json.message : 'no report returned'
          ),
          'error',
          5200
        );
        return false;
      }
      this.showImportReport(json.data.report);
      if (!res.ok || !json.success) {
        const reason = json.message || 'the settings file was refused';
        this.showToast(
          reason.indexOf('newer ResonantAudio schema version') >= 0
            ? SettingsTransferConstants.TOASTS.refused
            : SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', reason),
          'error',
          5200
        );
        return false;
      }
      this._applyHydratedSettings(json.data.settings, json.data.settings_status || null);
      this._announceImportSummary(json.data.report);
      return true;
    } catch (err) {
      this.showToast(
        SettingsTransferConstants.TOASTS.importFailed.replace('{reason}', err.message),
        'error',
        5200
      );
      return false;
    }
  }

  _announceImportSummary(report) {
    const summary = (report && report.summary) || {};
    this.showToast(
      SettingsTransferConstants.TOASTS.imported
        .replace('{applied}', Number(summary.applied || 0))
        .replace('{clamped}', Number(summary.clamped || 0))
        .replace('{rejected}', Number(summary.rejected || 0))
        .replace('{skipped}', Number(summary.skipped || 0)),
      'success',
      4200
    );
    return true;
  }

  showImportReport(report) {
    if (!SettingsImportReportPresenter.render(report)) return false;
    const modal = document.getElementById(SettingsTransferConstants.IDS.modal);
    if (!modal) return false;
    modal.classList.add('open');
    return true;
  }

  async syncGraphEdges(edges, previousEdges) {
    this.onGraphTopologyChanged();
    if (!this.online) return false;
    try {
      const res = await fetch('/api/graph/edges', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          edges,
          active_nodes: Array.from(activeNodes)
        })
      });
      const json = await res.json();
      if (!res.ok || !json.success) {
        if (Array.isArray(previousEdges)) {
          graphEdges = previousEdges;
          drawWires();
          this.onGraphTopologyChanged();
        }
        this.showToast(`Graph rejected: ${json.message || 'Cycle detected'}`, 'error');
        return false;
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  _getActiveUnlockedNodes() {
    const result = [];
    for (const nid of Phase2WorkstationBridge.ALL_CANVAS_NODES) {
      if (activeNodes.has(nid) && !this.isNodeLocked(nid)) {
        result.push(nid);
      }
    }
    return result;
  }

  _kahnSortNodeIds(eligibleIds) {
    const eligibleSet = new Set(eligibleIds);
    if (eligibleSet.size === 0) return [];
    const inDegree = new Map();
    const adjacency = new Map();
    const rank = new Map();
    Phase2WorkstationBridge.ALL_CANVAS_NODES.forEach((id, idx) => rank.set(id, idx));

    for (const id of eligibleSet) {
      inDegree.set(id, 0);
      adjacency.set(id, []);
    }

    for (const edge of graphEdges) {
      const src = this._fromDomNodeId(edge.fromNode);
      const dst = this._fromDomNodeId(edge.toNode);
      if (src !== dst && eligibleSet.has(src) && eligibleSet.has(dst)) {
        adjacency.get(src).push(dst);
        inDegree.set(dst, inDegree.get(dst) + 1);
      }
    }

    const queue = [];
    for (const [id, deg] of inDegree.entries()) {
      if (deg === 0) queue.push(id);
    }
    queue.sort((a, b) => (rank.get(a) ?? 999) - (rank.get(b) ?? 999));

    const ordered = [];
    while (queue.length > 0) {
      const curr = queue.shift();
      ordered.push(curr);
      const neighbors = [...adjacency.get(curr)].sort((a, b) => (rank.get(a) ?? 999) - (rank.get(b) ?? 999));
      for (const nxt of neighbors) {
        const nextDeg = inDegree.get(nxt) - 1;
        inDegree.set(nxt, nextDeg);
        if (nextDeg === 0) {
          queue.push(nxt);
          queue.sort((a, b) => (rank.get(a) ?? 999) - (rank.get(b) ?? 999));
        }
      }
    }
    return ordered;
  }

  _computeMasterWiredNodeIds() {
    const eligible = this._getActiveUnlockedNodes();
    const eligibleSet = new Set(eligible);
    if (!eligibleSet.has('input') || !eligibleSet.has('output')) {
      return [];
    }

    const fwd = new Map();
    const rev = new Map();
    for (const id of eligibleSet) {
      fwd.set(id, []);
      rev.set(id, []);
    }
    for (const edge of graphEdges) {
      const src = this._fromDomNodeId(edge.fromNode);
      const dst = this._fromDomNodeId(edge.toNode);
      if (eligibleSet.has(src) && eligibleSet.has(dst)) {
        fwd.get(src).push(dst);
        rev.get(dst).push(src);
      }
    }

    const fromInput = new Set();
    const stack = ['input'];
    while (stack.length > 0) {
      const curr = stack.pop();
      if (fromInput.has(curr)) continue;
      fromInput.add(curr);
      for (const nxt of fwd.get(curr) || []) stack.push(nxt);
    }
    if (!fromInput.has('output')) return [];

    const toOutput = new Set();
    const revStack = ['output'];
    while (revStack.length > 0) {
      const curr = revStack.pop();
      if (toOutput.has(curr)) continue;
      toOutput.add(curr);
      for (const prv of rev.get(curr) || []) revStack.push(prv);
    }

    const orderedAll = this._kahnSortNodeIds(eligible);
    if (orderedAll.length === eligible.length) {
      return orderedAll.filter((id) => toOutput.has(id));
    }
    return Array.from(toOutput);
  }

  _orderNodeIdsByGraph(nodeIds) {
    const wanted = new Set(nodeIds);
    const eligible = this._getActiveUnlockedNodes();
    const ordered = this._kahnSortNodeIds(eligible).filter((id) => wanted.has(id));
    const seen = new Set(ordered);
    for (const id of nodeIds) {
      if (!seen.has(id) && activeNodes.has(id) && !this.isNodeLocked(id)) {
        ordered.push(id);
        seen.add(id);
      }
    }
    return ordered;
  }

  getAppliedMonitorNodeIds() {
    const aud = this.activeAudition || { mode: 'output', selected_node_ids: ['output'] };
    const ids = Array.isArray(aud.selected_node_ids) ? aud.selected_node_ids : [];
    const mode = aud.mode || 'output';
    const isUsable = (id) => activeNodes.has(id) && !this.isNodeLocked(id);

    if (mode === 'output') {
      return new Set(this._computeMasterWiredNodeIds());
    }
    if (mode === 'input') {
      return new Set(isUsable('input') ? ['input'] : []);
    }
    if (mode === 'solo') {
      return new Set(['input', ...ids].filter(isUsable));
    }
    return new Set(ids.filter(isUsable));
  }

  refreshMonitorIndicators() {
    const applied = this.getAppliedMonitorNodeIds();
    for (const nid of Phase2WorkstationBridge.ALL_CANVAS_NODES) {
      const btn = document.querySelector(`.node-monitor-btn[data-node="${nid}"]`);
      if (!btn) continue;
      const locked = this.isNodeLocked(nid);
      const isOn = !locked && applied.has(nid);
      btn.classList.toggle('is-monitored', isOn);
      btn.classList.toggle('is-locked', locked);
      btn.setAttribute('aria-pressed', isOn ? 'true' : 'false');
      if (locked) {
        btn.title = 'Locked in Implemented-Only Test Env';
      } else if (isOn) {
        btn.title = 'Applied to monitor — Click to exclude from general monitor';
      } else {
        btn.title = 'Not applied to monitor — Click to include in general monitor';
      }
    }
    return true;
  }

  _applyGeneralMonitorCardVisuals() {
    document.querySelectorAll('.audio-node.multi-selected').forEach((n) => n.classList.remove('multi-selected'));
    if (!this.generalMonitorCustom || currentNodeType) return false;
    for (const nid of this.generalMonitorIds) {
      const el = document.getElementById(this._toDomNodeId(nid));
      if (el) el.classList.add('multi-selected');
    }
    return true;
  }

  hasMultiAudition() {
    return this.generalMonitorCustom;
  }

  clearMultiAuditionVisuals() {
    this.generalMonitorCustom = false;
    this.generalMonitorIds.clear();
    document.querySelectorAll('.audio-node.multi-selected').forEach((n) => n.classList.remove('multi-selected'));
    return true;
  }

  toggleGeneralMonitorNode(nodeType) {
    if (this.isNodeLocked(nodeType)) {
      this.showToast(`'${nodeType}' is locked in Implemented-Only Test Env.`, 'error');
      return false;
    }
    if (!activeNodes.has(nodeType)) {
      return false;
    }

    if (!this.generalMonitorCustom) {
      this.generalMonitorIds.clear();
      for (const nid of this.getAppliedMonitorNodeIds()) {
        this.generalMonitorIds.add(nid);
      }
      this.generalMonitorCustom = true;
    }

    if (this.generalMonitorIds.has(nodeType)) {
      this.generalMonitorIds.delete(nodeType);
    } else {
      this.generalMonitorIds.add(nodeType);
    }

    const masterIds = this._computeMasterWiredNodeIds();
    const matchesMaster =
      masterIds.length > 0 &&
      this.generalMonitorIds.size === masterIds.length &&
      masterIds.every((id) => this.generalMonitorIds.has(id));

    if (matchesMaster) {
      this.generalMonitorCustom = false;
      this.generalMonitorIds.clear();
      this.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
      this._applyGeneralMonitorCardVisuals();
      this._setAuditionPillText('Master Output');
      this.refreshMonitorIndicators();
      this.syncAudition(['output']);
      return true;
    }

    const ordered = this._orderNodeIdsByGraph(Array.from(this.generalMonitorIds));
    this.activeAudition = { mode: 'multi', selected_node_ids: ordered };
    this._applyGeneralMonitorCardVisuals();
    this._setAuditionPillText(
      this._formatAuditionSelectionLabel(this.activeAudition) || 'Raw Bypass (No Nodes)'
    );
    this.refreshMonitorIndicators();
    this.syncAudition(ordered, 'multi');
    return true;
  }

  toggleMultiAudition(nodeType) {
    return this.toggleGeneralMonitorNode(nodeType);
  }

  toggleKeepAecOnMonitor(enabled) {
    this.keepAecOnMonitor = Boolean(enabled);
    if (currentNodeType) {
      this.enterPopupAudition(currentNodeType);
    }
    return true;
  }

  async calibrateGateRoomFloor() {
    if (!this.online) {
      this.showToast('Room calibration requires the live DSP backend.', 'error');
      return false;
    }
    const btn = document.getElementById('btn-gate-calibrate');
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Calibrating room (1.5s)...';
    }
    try {
      const res = await fetch('/api/nodes/gate/calibrate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ duration_ms: 1500 })
      });
      if (!res.ok) {
        this.showToast('Failed to start room calibration.', 'error');
        return false;
      }
      await new Promise((resolve) => setTimeout(resolve, 1650));
      const getRes = await fetch('/api/nodes/gate', { cache: 'no-store' });
      if (getRes.ok) {
        const json = await getRes.json();
        const params = json && json.data && json.data.params ? json.data.params : null;
        if (params && typeof params.thresh === 'number') {
          nodeStates.gate.thresh = params.thresh;
          nodeStates.gate.closeThresh = typeof params.closeThresh === 'number'
            ? params.closeThresh
            : Math.max(-80, params.thresh - 6.0);
          if (currentNodeType === 'gate' && tempState) {
            tempState.thresh = nodeStates.gate.thresh;
            tempState.closeThresh = nodeStates.gate.closeThresh;
            const tValEl = document.getElementById('val-thresh');
            if (tValEl) tValEl.textContent = `${tempState.thresh.toFixed(1)} dB`;
            const cValEl = document.getElementById('val-close-thresh');
            if (cValEl) cValEl.textContent = `${tempState.closeThresh.toFixed(1)} dB`;
            const tSlider = document.getElementById('slider-gate-thresh');
            if (tSlider) tSlider.value = String(tempState.thresh);
            const cSlider = document.getElementById('slider-gate-close-thresh');
            if (cSlider) cSlider.value = String(tempState.closeThresh);
            const mk = document.getElementById('gate-live-thresh-marker');
            if (mk) mk.style.left = `${Math.max(2, Math.min(98, ((tempState.thresh + 80) / 80) * 100)).toFixed(1)}%`;
            const cmk = document.getElementById('gate-live-close-marker');
            if (cmk) cmk.style.left = `${Math.max(2, Math.min(98, ((Math.min(tempState.thresh, tempState.closeThresh) + 80) / 80) * 100)).toFixed(1)}%`;
          }
          updateNodeCardStats('gate', nodeStates.gate);
          this.showToast(`Room calibrated: Open ${nodeStates.gate.thresh.toFixed(1)} dB / Close ${nodeStates.gate.closeThresh.toFixed(1)} dB`, 'info');
        }
      }
      return true;
    } catch (_err) {
      this.showToast('Room calibration request failed.', 'error');
      return false;
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'Calibrate Room Floor (1.5s)';
      }
    }
  }

  enterPopupAudition(type) {
    document.querySelectorAll('.audio-node.multi-selected').forEach((n) => n.classList.remove('multi-selected'));
    const canGuardWithAec = (
      this.monitorEnabled
      && this.keepAecOnMonitor
      && activeNodes.has('aec')
      && nodeStates.aec
      && !nodeStates.aec.bypassed
      && nodeStates.aec.cancelSpeakerLoop !== false
      && type !== 'aec'
      && type !== 'output'
    );
    if (canGuardWithAec) {
      const guardedIds = type === 'input' ? ['input', 'aec'] : ['input', 'aec', type];
      const ordered = this._orderNodeIdsByGraph(guardedIds);
      this.activeAudition = { mode: 'multi', selected_node_ids: ordered };
      const label = this._formatAuditionSelectionLabel(this.activeAudition);
      if (label) this._setAuditionPillText(`${label} (AEC Guard)`);
      this.refreshMonitorIndicators();
      this.syncAudition(ordered, 'multi');
      return true;
    }
    if (type === 'output') {
      this.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
    } else if (type === 'input') {
      this.activeAudition = { mode: 'input', selected_node_ids: ['input'] };
    } else {
      this.activeAudition = { mode: 'solo', selected_node_ids: [type] };
    }
    const label = this._formatAuditionSelectionLabel(this.activeAudition);
    if (label) this._setAuditionPillText(label);
    this.refreshMonitorIndicators();
    this.syncAudition([type]);
    return true;
  }

  restoreGeneralMonitor() {
    if (this.generalMonitorCustom) {
      for (const nid of Array.from(this.generalMonitorIds)) {
        if (!activeNodes.has(nid) || this.isNodeLocked(nid)) {
          this.generalMonitorIds.delete(nid);
        }
      }
      const ordered = this._orderNodeIdsByGraph(Array.from(this.generalMonitorIds));
      this.activeAudition = { mode: 'multi', selected_node_ids: ordered };
      this._applyGeneralMonitorCardVisuals();
      this._setAuditionPillText(
        this._formatAuditionSelectionLabel(this.activeAudition) || 'Raw Bypass (No Nodes)'
      );
      this.refreshMonitorIndicators();
      this.syncAudition(ordered, 'multi');
      return true;
    }

    this.activeAudition = { mode: 'output', selected_node_ids: ['output'] };
    this._applyGeneralMonitorCardVisuals();
    this._setAuditionPillText('Master Output');
    this.refreshMonitorIndicators();
    this.syncAudition(['output']);
    return true;
  }

  onGraphTopologyChanged() {
    for (const nid of Array.from(this.generalMonitorIds)) {
      if (!activeNodes.has(nid) || this.isNodeLocked(nid)) {
        this.generalMonitorIds.delete(nid);
      }
    }
    if (this.generalMonitorCustom && !currentNodeType) {
      const ordered = this._orderNodeIdsByGraph(Array.from(this.generalMonitorIds));
      this.activeAudition = { mode: 'multi', selected_node_ids: ordered };
      this._applyGeneralMonitorCardVisuals();
      this._setAuditionPillText(
        this._formatAuditionSelectionLabel(this.activeAudition) || 'Raw Bypass (No Nodes)'
      );
      if (this.online && !this.isHydrating) {
        this.syncAudition(ordered, 'multi');
      }
    }
    this.refreshMonitorIndicators();
    return true;
  }

  _syncAuditionStateFromServer(aud) {
    if (!aud || !Array.isArray(aud.selected_node_ids)) return false;
    document.querySelectorAll('.audio-node.selected').forEach((n) => n.classList.remove('selected'));
    this.generalMonitorIds.clear();

    if (aud.mode === 'multi') {
      this.generalMonitorCustom = true;
      for (const nid of aud.selected_node_ids) {
        this.generalMonitorIds.add(nid);
      }
      this.activeAudition = {
        mode: 'multi',
        selected_node_ids: [...aud.selected_node_ids]
      };
    } else {
      this.generalMonitorCustom = false;
      this.activeAudition = {
        mode: aud.mode || 'output',
        selected_node_ids: [...aud.selected_node_ids]
      };
      if (aud.mode === 'solo' && aud.selected_node_ids.length === 1) {
        const soloEl = document.getElementById(this._toDomNodeId(aud.selected_node_ids[0]));
        if (soloEl) soloEl.classList.add('selected');
      }
    }

    this._applyGeneralMonitorCardVisuals();
    const formatted = this._formatAuditionSelectionLabel(this.activeAudition);
    if (formatted) {
      this._setAuditionPillText(formatted);
    } else if (typeof aud.label === 'string') {
      this._setAuditionPillText(aud.label);
    }
    this.refreshMonitorIndicators();
    return true;
  }

  _formatAuditionSelectionLabel(auditionObj) {
    if (!auditionObj || typeof auditionObj !== 'object') return null;
    const ids = Array.isArray(auditionObj.selected_node_ids) ? auditionObj.selected_node_ids : [];
    const displayName = (nid) => {
      const el = document.getElementById(this._toDomNodeId(nid));
      return (el && el.getAttribute('data-name')) || nid;
    };
    if (auditionObj.mode === 'output') return 'Master Output';
    if (auditionObj.mode === 'input') return 'Mic Input';
    if (auditionObj.mode === 'solo' && ids.length === 1) {
      return `Solo (Mic Input → ${displayName(ids[0])})`;
    }
    if (auditionObj.mode === 'multi') {
      if (ids.length === 0) return 'Raw Bypass (No Nodes)';
      return `Chain (${ids.map(displayName).join(' → ')})`;
    }
    if (ids.length > 0) {
      return `Chain (${ids.map(displayName).join(' → ')})`;
    }
    return typeof auditionObj.label === 'string' ? auditionObj.label : null;
  }

  resetAuditionToMaster() {
    this.generalMonitorCustom = false;
    this.generalMonitorIds.clear();
    return this.restoreGeneralMonitor();
  }

  async syncAudition(nodeIds, explicitMode = null) {
    if (!this.online) return false;
    const reqSeq = ++this._auditionRequestSeq;
    try {
      const payload = { selected_node_ids: nodeIds };
      if (explicitMode) payload.mode = explicitMode;
      const res = await fetch('/api/audition', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) return false;
      const json = await res.json().catch(() => null);
      if (reqSeq !== this._auditionRequestSeq) return false;
      if (json && json.success && json.data) {
        this.activeAudition = {
          mode: json.data.mode || (explicitMode || 'output'),
          selected_node_ids: Array.isArray(json.data.selected_node_ids)
            ? json.data.selected_node_ids
            : []
        };
        const formatted = this._formatAuditionSelectionLabel(this.activeAudition);
        if (formatted) this._setAuditionPillText(formatted);
        this.refreshMonitorIndicators();
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  cancelNodePreview() {
    if (this.previewTimerId) {
      clearTimeout(this.previewTimerId);
      this.previewTimerId = null;
    }
    return true;
  }

  scheduleNodePreview(nodeId, stateObj) {
    if (!this.online || !nodeId || !stateObj) return false;
    this.cancelNodePreview();
    const snapshotCopy = JSON.parse(JSON.stringify(stateObj));
    this.previewTimerId = setTimeout(() => {
      this.previewTimerId = null;
      this.syncNodeParams(nodeId, snapshotCopy, true);
    }, Phase2WorkstationBridge.PREVIEW_DEBOUNCE_MS);
    return true;
  }

  async syncLoopbackDevice(deviceId, enabled = true) {
    if (!this.online) return false;
    try {
      const res = await fetch('/api/audio/loopback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          device_id: deviceId || 'default',
          enabled: Boolean(enabled)
        })
      });
      if (!res.ok) {
        const json = await res.json().catch(() => ({}));
        this.showToast(`Loopback error: ${json.message || 'Unable to switch playback reference'}`, 'error');
        return false;
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  async syncNodeParams(nodeId, stateObj, isPreview = false) {
    if (!this.online) return false;
    try {
      const res = await fetch(`/api/nodes/${encodeURIComponent(nodeId)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          bypassed: Boolean(stateObj.bypassed),
          mode: stateObj.mode || 'basic',
          active_preset: stateObj._activePreset || null,
          preview: Boolean(isPreview),
          params: stateObj
        })
      });
      if (!res.ok) {
        const json = await res.json().catch(() => ({}));
        this.showToast(`Node error: ${json.message || 'Invalid parameter'}`, 'error');
        return false;
      }
      return true;
    } catch (_err) {
      return false;
    }
  }

  _startTelemetryPolling() {
    if (this.telemetryTimerId) clearInterval(this.telemetryTimerId);
    this.telemetryTimerId = setInterval(() => this._pollTelemetry(), Phase2WorkstationBridge.TELEMETRY_POLL_MS);
    this._pollTelemetry();
    return true;
  }

  _startDspHealthPolling() {
    if (this.healthTimerId) clearInterval(this.healthTimerId);
    this.healthTimerId = setInterval(
      () => this.refreshDspHealth(),
      Phase2WorkstationBridge.DSP_HEALTH_POLL_MS
    );
    return true;
  }

  _nodeDomIdPairs() {
    return Phase2WorkstationBridge.ALL_CANVAS_NODES.map(nid => [nid, this._toDomNodeId(nid)]);
  }

  applyDspHealth(health, errors) {
    this.latestDspHealth = (health && typeof health === 'object') ? health : null;
    this.latestDspErrors = (errors && typeof errors === 'object') ? errors : null;
    const summary = DspHealthPresenter.summarize(this.latestDspHealth, this.latestDspErrors);
    return DspHealthPresenter.apply(summary, this._nodeDomIdPairs());
  }

  async refreshDspHealth() {
    if (!this.online) return false;
    try {
      const res = await fetch('/api/state', { cache: 'no-store' });
      if (!res.ok) return false;
      const json = await res.json();
      if (!json || !json.success || !json.data) return false;
      return this.applyDspHealth(
        json.data[DspHealthUiConstants.HEALTH_KEY],
        json.data[DspHealthUiConstants.ERRORS_KEY]
      );
    } catch (_err) {
      return false;
    }
  }

  _updatePopupGateTelemetry(telemData) {
    if (currentNodeType !== 'gate') return false;
    const modal = document.getElementById('node-modal');
    if (!modal || !modal.classList.contains('open')) return false;

    const metricsMap = telemData.node_metrics || {};
    const gateNode = metricsMap.gate || {};
    const custom = gateNode.custom_metrics || {};
    const envDb = typeof custom.input_env_dbfs === 'number'
      ? custom.input_env_dbfs
      : (typeof telemData.input_rms_dbfs === 'number' ? telemData.input_rms_dbfs : -80.0);
    const grDb = typeof custom.gain_reduction_db === 'number' ? custom.gain_reduction_db : null;
    const gateState = typeof custom.gate_state === 'string'
      ? custom.gate_state.toUpperCase()
      : (envDb >= ((tempState && tempState.thresh) || -48.0) ? 'OPEN' : 'CLOSED');
    const floorDb = typeof custom.ambient_floor_dbfs === 'number' ? custom.ambient_floor_dbfs : null;
    const effOpenDb = typeof custom.effective_open_thresh_db === 'number' ? custom.effective_open_thresh_db : null;
    const effCloseDb = typeof custom.effective_close_thresh_db === 'number' ? custom.effective_close_thresh_db : null;
    const isCalibrating = Boolean(custom.is_calibrating);

    const fillEl = document.getElementById('gate-live-bar');
    const dbEl = document.getElementById('gate-live-db');
    const grEl = document.getElementById('gate-live-gr');
    const stateEl = document.getElementById('gate-live-state-badge');
    const floorDbEl = document.getElementById('gate-live-floor-db');
    const floorMk = document.getElementById('gate-live-floor-marker');
    const effOpenMk = document.getElementById('gate-live-eff-open-marker');
    const effCloseMk = document.getElementById('gate-live-eff-close-marker');
    if (fillEl) {
      const pct = Math.max(0, Math.min(100, ((envDb + 80.0) / 80.0) * 100));
      fillEl.style.width = `${pct.toFixed(1)}%`;
    }
    if (dbEl) {
      dbEl.textContent = `${envDb.toFixed(1)} dBFS`;
    }
    if (grEl) {
      grEl.textContent = grDb !== null ? `GR: ${grDb.toFixed(1)} dB` : 'GR: -- dB';
    }
    if (floorDbEl) {
      floorDbEl.textContent = floorDb !== null ? `${floorDb.toFixed(1)} dBFS` : '-- dBFS';
    }
    if (floorMk && floorDb !== null) {
      floorMk.style.left = `${Math.max(2, Math.min(98, ((floorDb + 80.0) / 80.0) * 100)).toFixed(1)}%`;
    }
    if (effOpenMk && effOpenDb !== null) {
      effOpenMk.style.left = `${Math.max(2, Math.min(98, ((effOpenDb + 80.0) / 80.0) * 100)).toFixed(1)}%`;
    }
    if (effCloseMk && effCloseDb !== null) {
      effCloseMk.style.left = `${Math.max(2, Math.min(98, ((effCloseDb + 80.0) / 80.0) * 100)).toFixed(1)}%`;
    }
    if (stateEl) {
      stateEl.textContent = isCalibrating ? 'CALIBRATING' : gateState;
      stateEl.classList.toggle('state-open', !isCalibrating && (gateState === 'OPEN' || gateState === 'ATTACK'));
      stateEl.classList.toggle('state-hold', isCalibrating || gateState === 'HOLD');
      stateEl.classList.toggle('state-release', !isCalibrating && gateState === 'RELEASE');
      stateEl.classList.toggle('state-closed', !isCalibrating && gateState === 'CLOSED');
    }
    return true;
  }

  async _pollTelemetry() {
    try {
      const res = await fetch('/api/telemetry/snapshot', { cache: 'no-store' });
      if (!res.ok) return false;
      const json = await res.json();
      if (!json || !json.success || !json.data) return false;

      const d = json.data;
      this.latestTelemetry = d;
      const dot = document.getElementById('live-backend-dot');
      const txt = document.getElementById('live-telemetry-text');
      const peakDb = typeof d.output_peak_dbfs === 'number' ? d.output_peak_dbfs.toFixed(1) : '-120.0';
      const dspUs = typeof d.total_dsp_us === 'number' ? d.total_dsp_us : 0;
      const dspText = dspUs >= 1000 ? `${(dspUs / 1000).toFixed(2)} ms` : `${dspUs.toFixed(0)} µs`;

      if (dot) {
        if (this.isRecording) dot.className = 'live-dot dot-recording';
        else if (this.monitorEnabled) dot.className = 'live-dot dot-running';
        else dot.className = 'live-dot dot-online';
      }
      if (txt) {
        txt.textContent = `${peakDb} dB · ${dspText}`;
      }
      this._updatePopupGateTelemetry(d);
      this._updatePopupNodeTelemetry(d);
      return true;
    } catch (_err) {
      return false;
    }
  }

  _updatePopupNodeTelemetry(telemData) {
    if (!telemData || typeof telemData !== 'object') return false;
    const metricsMap = telemData.node_metrics || {};

    // Always keep canvas AEC ERLE stat fresh when node is wired/processed
    const aecNode = metricsMap.aec || {};
    const aecCustom = aecNode.custom_metrics || {};
    const aecState = typeof aecCustom.aec_state === 'string' ? aecCustom.aec_state : '';
    const isIdleNoRef = !aecCustom.loopback_active || aecState === 'IDLE_NO_REF';
    const cardErleEl = document.getElementById('stat-aec-erle');
    if (cardErleEl) {
      if (isIdleNoRef) {
        cardErleEl.textContent = 'Idle';
      } else if (typeof aecCustom.erle_db === 'number') {
        cardErleEl.textContent = `${aecCustom.erle_db.toFixed(1)} dB`;
      }
    }

    // Always keep canvas Gate badge fresh when gate telemetry is present
    if (metricsMap.gate) {
      const gateBadgeEl = document.getElementById('stat-gate-badge');
      if (gateBadgeEl) {
        const isBypassed = Boolean(nodeStates.gate && nodeStates.gate.bypassed);
        if (isBypassed) {
          gateBadgeEl.textContent = 'BYPASS';
        } else {
          const gCustom = metricsMap.gate.custom_metrics || {};
          const gState = typeof gCustom.gate_state === 'string' ? gCustom.gate_state.toUpperCase() : '';
          if (gState === 'OPEN' || gState === 'ATTACK') gateBadgeEl.textContent = 'OPEN';
          else if (gState === 'HOLD') gateBadgeEl.textContent = 'HOLD';
          else if (gState === 'CLOSED' || gState === 'RELEASE') gateBadgeEl.textContent = 'GATED';
        }
      }
    }

    const modal = document.getElementById('node-modal');
    if (!modal || !modal.classList.contains('open')) return false;

    if (currentNodeType === 'aec') {
      const loopDb = typeof aecCustom.loopback_dbfs === 'number' ? aecCustom.loopback_dbfs : -120.0;
      const loopActive = Boolean(aecCustom.loopback_active);
      const delayMs = typeof aecCustom.estimated_delay_ms === 'number' ? aecCustom.estimated_delay_ms : 0.0;
      const delayLocked = Boolean(aecCustom.delay_locked);
      const erleDb = typeof aecCustom.erle_db === 'number' ? aecCustom.erle_db : 0.0;
      const dtdActive = Boolean(aecCustom.dtd_active);
      const derevDb = typeof aecCustom.dereverb_reduction_db === 'number' ? aecCustom.dereverb_reduction_db : 0.0;
      const howlBins = typeof aecCustom.howl_bins_suppressed === 'number' ? aecCustom.howl_bins_suppressed : 0;

      const loopEl = document.getElementById('aec-diag-loopback');
      const loopLed = document.getElementById('aec-diag-loop-led');
      const delayEl = document.getElementById('aec-diag-delay');
      const erleEl = document.getElementById('aec-diag-erle');
      const dtdLed = document.getElementById('aec-diag-dtd');
      const howlLed = document.getElementById('aec-diag-howl');
      const derevEl = document.getElementById('aec-diag-dereverb');

      if (loopEl) loopEl.textContent = `${loopDb.toFixed(1)} dBFS`;
      if (loopLed) {
        loopLed.textContent = loopActive ? 'LOOP ACTIVE' : 'LOOP IDLE';
        loopLed.classList.toggle('is-active', loopActive);
      }
      if (delayEl) {
        delayEl.textContent = isIdleNoRef
          ? 'Idle (no speaker signal)'
          : `${delayMs.toFixed(1)} ms · ${delayLocked ? 'LOCKED' : 'SEARCHING'}`;
      }
      if (erleEl) {
        erleEl.textContent = isIdleNoRef ? '-- (Idle)' : `${erleDb.toFixed(1)} dB`;
      }
      if (dtdLed) {
        if (isIdleNoRef) {
          dtdLed.textContent = 'STANDBY (NO SPEAKER REF)';
          dtdLed.classList.remove('is-warn', 'is-active');
        } else {
          dtdLed.textContent = dtdActive ? 'VOICE PROTECTED (DOUBLE-TALK)' : 'ADAPTING FILTER';
          dtdLed.classList.toggle('is-warn', dtdActive);
          dtdLed.classList.toggle('is-active', !dtdActive && loopActive);
        }
      }
      if (howlLed) {
        howlLed.textContent = howlBins > 0 ? `NOTCHING (${howlBins})` : 'CLEAR';
        howlLed.classList.toggle('is-warn', howlBins > 0);
        howlLed.classList.toggle('is-active', howlBins === 0);
      }
      if (derevEl) derevEl.textContent = `-${derevDb.toFixed(1)} dB`;
      return true;
    }

    if (currentNodeType === 'comp') {
      const compNode = metricsMap.comp || {};
      return NodeTelemetryReadoutPresenter.updateComp(compNode.custom_metrics || {});
    }

    if (currentNodeType === 'limiter') {
      const limiterNode = metricsMap.limiter || {};
      return NodeTelemetryReadoutPresenter.updateLimiter(limiterNode.custom_metrics || {});
    }

    if (currentNodeType === 'input' || currentNodeType === 'output') {
      const m = metricsMap[currentNodeType] || {};
      const custom = m.custom_metrics || {};
      const peakDb = typeof m.peak_dbfs === 'number'
        ? m.peak_dbfs
        : (currentNodeType === 'input' ? (telemData.input_peak_dbfs ?? -120.0) : (telemData.output_peak_dbfs ?? -120.0));
      const rmsDb = typeof m.rms_dbfs === 'number'
        ? m.rms_dbfs
        : (currentNodeType === 'input' ? (telemData.input_rms_dbfs ?? -120.0) : (telemData.output_rms_dbfs ?? -120.0));

      const peakEl = document.getElementById('io-live-peak');
      const rmsEl = document.getElementById('io-live-rms');
      const barEl = document.getElementById('io-live-bar');
      const ledEl = document.getElementById('io-live-status-led');
      const dcEl = document.getElementById('io-live-dc');
      const headEl = document.getElementById('io-live-headroom');

      if (peakEl) peakEl.textContent = `${peakDb.toFixed(1)} dBFS`;
      if (rmsEl) rmsEl.textContent = `${rmsDb.toFixed(1)} dBFS`;
      if (barEl) {
        const pct = Math.max(0, Math.min(100, ((peakDb + 80.0) / 80.0) * 100));
        barEl.style.width = `${pct.toFixed(1)}%`;
      }
      if (ledEl) {
        const isClip = Boolean(custom.is_clipping);
        const capOn = Boolean(custom.cap_engaged);
        const clipCount = Number(custom.clipped_samples || 0);
        ledEl.classList.remove('is-active', 'is-warn', 'is-clip');
        if (isClip || peakDb >= -0.05) {
          ledEl.classList.add('is-clip');
          ledEl.textContent = clipCount > 0 ? `CLIPPING (${clipCount})` : 'CLIPPING';
        } else if (capOn) {
          ledEl.classList.add('is-warn');
          ledEl.textContent = 'CAP ENGAGED';
        } else {
          ledEl.classList.add('is-active');
          ledEl.textContent = 'SAFE';
        }
      }
      if (dcEl && typeof custom.dc_offset_est === 'number') {
        dcEl.textContent = custom.dc_offset_est.toFixed(6);
      }
      if (headEl && typeof custom.headroom_db === 'number') {
        headEl.textContent = `${custom.headroom_db.toFixed(1)} dB`;
      }
      return true;
    }
    return false;
  }
}

window.aecBurstPlayer = new AecEchoTestBurstPlayer();
window.phase2Bridge = new Phase2WorkstationBridge();

function handleInputMicChange(selectEl) {
  if (!selectEl) return false;
  const micName = selectEl.value;
  const opt = selectEl.options[selectEl.selectedIndex];
  const rawIdx = opt ? opt.getAttribute('data-device-index') : null;
  const deviceIdx = rawIdx !== null && !Number.isNaN(parseInt(rawIdx, 10)) ? parseInt(rawIdx, 10) : null;

  if (tempState) tempState.dev = micName;
  globalState.mic = micName;
  nodeStates.input.dev = micName;

  const badge = document.getElementById('val-input-mic-badge');
  if (badge) badge.textContent = micName.split(' ').slice(0, 3).join(' ');

  const devLabel = document.getElementById('stat-input-dev');
  if (devLabel) {
    const parts = micName.trim().split(' ');
    devLabel.textContent = parts.slice(0, 2).join(' ');
  }

  const cfgMic = document.getElementById('cfg-mic');
  if (cfgMic) {
    for (let i = 0; i < cfgMic.options.length; i++) {
      if (cfgMic.options[i].value === micName) {
        cfgMic.selectedIndex = i;
        break;
      }
    }
  }

  if (window.phase2Bridge) {
    window.phase2Bridge.syncGlobalSettings({
      mic: micName,
      input_device_index: deviceIdx,
      silent: false
    });
    if (tempState) {
      window.phase2Bridge.syncNodeParams('input', tempState, true);
    }
  }
  return true;
}

function toggleAecEchoTestBurst() {
  return window.aecBurstPlayer ? window.aecBurstPlayer.playBurst() : false;
}

function toggleLiveMonitor() {
  return window.phase2Bridge.toggleMonitor();
}

function toggleLiveRecord() {
  return window.phase2Bridge.toggleRecord();
}

function togglePopupSoloRecord() {
  return window.phase2Bridge.toggleRecord();
}

function resetAuditionToMaster() {
  return window.phase2Bridge.resetAuditionToMaster();
}

function toggleNodeMonitor(nodeType) {
  return window.phase2Bridge ? window.phase2Bridge.toggleGeneralMonitorNode(nodeType) : false;
}

function resetAllUserSettings() {
  return window.phase2Bridge.resetAllSettings();
}

function exportUserSettings() {
  return window.phase2Bridge.exportSettings();
}

function openUserSettingsImport() {
  return window.phase2Bridge.openUserSettingsImport();
}

function closeImportReport() {
  const modal = document.getElementById(SettingsTransferConstants.IDS.modal);
  if (!modal) return false;
  modal.classList.remove('open');
  return true;
}

document.addEventListener('DOMContentLoaded', () => {
  window.phase2Bridge.init();
});
