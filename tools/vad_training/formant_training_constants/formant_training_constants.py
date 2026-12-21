"""Budgets, data mix and loss weights of the formant network training (plan FP1-TRAIN)."""

from src.dsp_math import FormantBandConstants


class FormantTrainingConstants:
    """One home for every number the formant training tools use."""

    SAMPLE_RATE: int = FormantBandConstants.SAMPLE_RATE
    HOP_SAMPLES: int = FormantBandConstants.HOP_SAMPLES
    FRAME_SAMPLES: int = FormantBandConstants.FRAME_SAMPLES
    BAND_COUNT: int = len(FormantBandConstants.BAND_EDGES_HZ)

    # Budgets (main runs).
    SEEDS: tuple[int, ...] = (0, 1, 2, 3, 4)
    MAX_TRAINED_VALUES: int = 800
    POPULATION: int = 1000
    MINUTES_PER_SEED: float = 60.0

    # Scenes.
    SCENE_SECONDS: float = 10.0
    SCENE_HOPS: int = 500
    BATCH_SCENES: int = 128
    TRAIN_SCENES: int = 4000
    DEV_SCENES: int = 300
    BURN_IN_HOPS: int = 25
    SPEECH_SHARE: float = 0.50
    EVENTS_SHARE: float = 0.25
    STEADY_SHARE: float = 0.15
    WHISPER_SHARE: float = 0.10
    SNR_DB_MIN: float = -5.0
    SNR_DB_MAX: float = 30.0
    NOISE_PROBABILITY: float = 0.75
    ROOM_PROBABILITY: float = 0.3
    BAND_LIMIT_PROBABILITY: float = 0.15
    FLOOR_DB_MIN: float = -60.0
    FLOOR_DB_MAX: float = -40.0
    GAIN_DB_MIN: float = -22.0
    GAIN_DB_MAX: float = 10.0
    SPEECH_RMS: float = 0.1
    EVENT_PEAK: float = 0.4
    EVENT_PEAK_DB_MIN: float = -22.0
    EVENT_PEAK_DB_MAX: float = 8.0
    WHISPER_LABEL_BELOW_DB: float = 25.0
    GAP_FILL_HOPS: int = 10  # silences under 200 ms are part of the speech

    # Loss.
    OPEN_PENALTY: float = 0.5
    BAND_LOSS_WEIGHT: float = 0.3
    FORMANT_LOSS_OUTPUTS: int = 6

    # Formant labels.
    LPC_ORDER: int = 18
    LPC_MAX_BANDWIDTH_HZ: float = 500.0
    LPC_PREEMPHASIS: float = 0.9
    TRACK_RANGES_HZ: tuple[tuple[float, float], ...] = (
        (200.0, 1100.0),
        (800.0, 2800.0),
        (1900.0, 3900.0),
    )
    LABEL_LOW_PERCENTILE: float = 10.0
    LABEL_HIGH_PERCENTILE: float = 90.0
    LABEL_MARGIN_HZ: float = 50.0
    SPEAKER_UTTERANCES: int = 8

    # NEAT.
    NEAT_HIDDEN_START: int = 2
    DEFAULT_RUN_DIR: str = "data/vad/fp1/runs"
    DATA_DIR: str = "data/vad/fp1"
