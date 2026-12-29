"""Ranges, defaults, limits and messages of the AI denoise node."""

import math
from typing import ClassVar

from src.dsp_core import DspBaseConstants, DspLog, TimeUnitConstants
from src.dsp_inference import InferenceConstants, InferenceDeviceKey
from src.dsp_nodes.denoise.denoise_model_facts import DenoiseModelFacts
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoisePresetId


class DenoiseConstants:
    """Single home of the denoise numbers (see docs/plans/m16_ai_denoise_plan.md, section 5)."""

    DEFAULT_NAME: str = "AI Denoise"
    MIN_LIMIT_DB: float = 6.0
    MAX_LIMIT_DB: float = 60.0
    DEFAULT_LIMIT_DB: float = 28.0
    MIN_STABILITY_MS: float = 0.0
    MAX_STABILITY_MS: float = 40.0
    DEFAULT_STABILITY_MS: float = 20.0  # KD-073: a block may be late by this much
    PRESET_LIMITS_DB: ClassVar[dict[DenoisePresetId, float]] = {
        DenoisePresetId.NATURAL: 12.0,
        DenoisePresetId.BALANCED: DEFAULT_LIMIT_DB,
        DenoisePresetId.STRONG: 42.0,
        DenoisePresetId.MAXIMUM: MAX_LIMIT_DB,
    }
    DEVICE_PATTERN: str = (
        f"({'|'.join(InferenceDeviceKey)}"
        + rf"|{InferenceConstants.KEY_CARD_PREFIX}[\w().\-]{{1,80}})"
    )
    PRESET_MATCH_TOLERANCE_DB: float = 0.5

    LEGACY_ADAPTER_KEY: str = "adapter"
    FASTENHANCER_WINDOW: int = 1024
    FASTENHANCER_S_HOP: int = 512
    FASTENHANCER_M_HOP: int = 320
    DPDFNET_CORE_LATENCY_SAMPLES: int = 2400
    INWORLD_STREAM_DELAY_SAMPLES: int = 2944  # its process reports the same once it runs
    # One row per model, in display order.
    MODELS: ClassVar[dict[DenoiseEngineId, DenoiseModelFacts]] = {
        DenoiseEngineId.INWORLD: DenoiseModelFacts(
            "Inworld",
            INWORLD_STREAM_DELAY_SAMPLES + InferenceConstants.HOP_SAMPLES,  # works on hop pairs
            is_demanding=True,
        ),
        DenoiseEngineId.DPDFNET_8: DenoiseModelFacts(
            InferenceConstants.DPDFNET8_NAME,
            DPDFNET_CORE_LATENCY_SAMPLES,
            is_processor_only=True,
        ),
        DenoiseEngineId.DPDFNET_2: DenoiseModelFacts(
            InferenceConstants.DPDFNET2_NAME,
            DPDFNET_CORE_LATENCY_SAMPLES,
            is_processor_only=True,
        ),
        DenoiseEngineId.FASTENHANCER_S: DenoiseModelFacts(
            InferenceConstants.FASTENHANCER_S_NAME,
            # The overlap plus the silence that bridges the model's hop and the app's.
            FASTENHANCER_WINDOW - math.gcd(InferenceConstants.HOP_SAMPLES, FASTENHANCER_S_HOP),
            hop_samples=FASTENHANCER_S_HOP,
        ),
        DenoiseEngineId.FASTENHANCER_M: DenoiseModelFacts(
            InferenceConstants.FASTENHANCER_M_NAME,
            FASTENHANCER_WINDOW - math.gcd(InferenceConstants.HOP_SAMPLES, FASTENHANCER_M_HOP),
            is_demanding=True,
            hop_samples=FASTENHANCER_M_HOP,
        ),
    }
    ENGINE_NAMES: ClassVar[dict[str, str]] = {
        engine: facts.m_name for engine, facts in MODELS.items()
    }
    DEMANDING_ENGINES: tuple[str, ...] = tuple(
        engine.value for engine, facts in MODELS.items() if facts.m_is_demanding
    )
    NAME_THE_PROCESSOR: str = "the processor"

    WARMUP_HOPS: int = 30
    MLX_THREAD_NAME: str = "denoise-mlx"
    HOP_MS: float = (
        TimeUnitConstants.MS_PER_SEC
        * InferenceConstants.HOP_SAMPLES
        / InferenceConstants.SAMPLE_RATE
    )
    SPEED_CHECK_HOPS: int = 100
    SPEED_CHECK_ATTEMPTS: int = 3
    SPEED_CHECK_LEVEL_DB: float = -40.0
    SPEED_CHECK_PERCENTILE: float = 95.0
    SPEED_CHECK_MAX_FAILED: int = 5
    # The whole hop (user decision, 2026-12-22); large blocks may leave less (DenoiseSpeedBudget).
    SPEED_LIMIT_P95_MS: float = HOP_MS
    OUTPUT_CHECK_HOPS: int = 100
    OUTPUT_CHECK_HARMONICS: int = 20
    OUTPUT_CHECK_LEVELS_DB: tuple[float, ...] = (-20.0, -55.0)
    OUTPUT_CHECK_MIN_SNR_DB: float = 20.0
    OUTPUT_CHECK_MIN_POWER: float = 1e-12
    # The voice-like test sound of the output check: a gliding tone in syllables, plus hiss.
    OUTPUT_CHECK_PITCH_HZ: float = 120.0
    OUTPUT_CHECK_PITCH_SWING_HZ: float = 40.0
    OUTPUT_CHECK_GLIDE_HZ: float = 1.5
    OUTPUT_CHECK_SYLLABLE_HZ: float = 4.0
    OUTPUT_CHECK_HISS_LEVEL: float = 0.01
    OUTPUT_CHECK_ERROR_FLOOR: float = 1e-30
    MAX_BLOCK_SAMPLES: int = 16384
    RING_CAPACITY: int = 65536
    RATE_MARGIN_SAMPLES: int = 8
    # Longest run of host samples that one model hop becomes, in hops of samples.
    MAX_HOPS_PER_MODEL_HOP: int = math.ceil(
        DspBaseConstants.MAX_SAMPLE_RATE / InferenceConstants.SAMPLE_RATE
    )
    LATE_WINDOW_HOPS: int = 200  # two seconds
    BUSY_PERCENTILE: float = 75.0  # Inworld computes on every second hop only
    MAX_RESTARTS: int = 3
    RESTART_WINDOW_S: float = 60.0
    WORKER_IDLE_S: float = 0.001
    WORKER_JOIN_S: float = 2.0
    WORKER_THREAD_NAME: str = "ra-denoise"
    LOADER_THREAD_NAME: str = "ra-denoise-load"
    LOG_COMPONENT: str = "denoise"
    LOG_SLOT: int = DspLog.s_RegisterComponent(LOG_COMPONENT)  # real-time failure events
    MSG_RESTARTING: str = "The noise removal model stopped; starting it again"
    MSG_WORKER_FAILED: str = "The noise removal thread hit an error"
    LOADER_IDLE_S: float = 0.05
    LOADER_STOP_WAIT_S: float = 0.2
    PREVIEW_COPIES: int = 2  # the graph keeps one heard and one fading-out copy
    REDUCTION_SMOOTH: float = 0.9
    # Asleep while the speech gate is closed: the last words plus this long are played first.
    SLEEP_MARGIN_MS: float = 20.0
    # Also forget the learned room noise. False keeps it, if sentence starts sound worse.
    CLEAR_MODEL_MEMORY: bool = True
    MIN_POWER: float = 1e-10

    MSG_WRONG_MODEL: str = "This file is not the expected model"
    MSG_BAD_START_STATE: str = "The start state of the model could not be built"
    MSG_WARMUP_FAILED: str = "The model produced invalid audio during start-up"
    MSG_NO_MODEL: str = "No noise removal model is installed"
    MSG_INWORLD_CARD: str = "Inworld needs an NVIDIA card"
    MSG_REPLACED: str = "{requested} is not downloaded or does not run there"
    MSG_USED: str = "{choice} is used instead"
    MSG_NOT_USABLE: str = "{choice} could not be used: {reason}"
    MSG_PROCESSOR_ONLY: str = "DPDFNet runs on the processor, because it would fill a graphics card"
    MSG_DEVICE_GONE: str = "The chosen device is not in this computer"
    MSG_NO_CARD_MODEL: str = "No model for this device is downloaded yet"
    MSG_TOO_SLOW: str = "it needs {ms:.1f} ms, more than the {limit:.1f} ms there are"
    MSG_UNSTABLE: str = "it fails while running"
    MSG_STAYS_OFF: str = "Noise removal stays off"
    MSG_WRONG_OUTPUT: str = "it changes the sound differently from the processor"
    MSG_WAITING: str = "Noise removal starts as soon as audio runs through it"
    MSG_LOADING: str = "Loading the noise removal model"
    MSG_STILL_RUNNING: str = "Stop the worker first"
    MSG_SWITCH_IN_FAILED: str = "The noise removal model is loaded but could not be switched in"
    MSG_NO_DELAY_LINE: str = "The delay line of noise removal could not be sized"
    MSG_LOADER_NOT_STARTED: str = "The thread that loads noise removal did not start"
    MSG_PREVIEWS_NOT_STARTED: str = "The preview copies of noise removal did not start"
    MSG_PREVIEWS_NOT_STOPPED: str = "The preview copies of noise removal did not stop"
    MSG_RATE_REFUSED: str = "Noise removal could not take over the new sample rate"
    MSG_NOT_STORED: str = "The noise removal setting could not be stored"
    MSG_OFF: str = "Noise removal is off"
    MSG_CRASHED: str = "The noise removal model keeps failing"
    MSG_INVALID_PARAMETER: str = "Noise removal does not have this setting"
    MSG_INVALID_VALUE: str = "Noise removal cannot use this value"
    MSG_OUT_OF_RANGE: str = "The value for noise removal is too low or too high"
    MSG_NOT_BUILT: str = "AI Denoise is not part of this pipeline"
