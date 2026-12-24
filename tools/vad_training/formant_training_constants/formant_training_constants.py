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
    FREE_HIDDEN_LAYERS: int = 3  # when they follow from the links; a layer plan may have more
    MAX_NEURONS: int = 160  # that evolution may grow to
    MAX_TRAINED_VALUES: int = 6000  # NEAT and HYBRID; far below 10 ms per pass
    POPULATION: int = 1024
    MINUTES_PER_SEED: float = 60.0

    # Scenes.
    SCENE_SECONDS: float = 10.0
    SCENE_HOPS: int = 500
    BATCH_SCENES: int = 128
    TRAIN_SCENES: int = 30_000
    VOICE_SHIFT: tuple[float, float] = (0.85, 1.18)  # virtual speakers, larger to smaller
    VOICE_SHIFT_PROBABILITY: float = 0.25  # more helps speech but blurs the resonances
    DEV_SCENES: int = 400
    BURN_IN_HOPS: int = 25
    SPEECH_SHARE: float = 0.28
    EVENTS_SHARE: float = 0.18
    STEADY_SHARE: float = 0.07
    WHISPER_SHARE: float = 0.26
    SINGING_SHARE: float = 0.21
    SINGING_SOURCES: dict[str, float] = {  # songs before exercises and screams
        "fsd50k": 0.30, "vocalset-songs": 0.25, "vocadito": 0.15, "emvd-clear": 0.10,
        "vocalset-exercises": 0.15, "emvd-harsh": 0.05,
    }
    # Without such scenes a network sticks to the first kind of voice that it hears.
    CHANGE_SHARE: float = 0.40  # of the scenes with a voice go on with another kind
    CHANGE_HOPS: tuple[int, int] = (150, 350)  # when: after 3 to 7 seconds
    FADE_SAMPLES: int = 160  # 10 ms, where a voice is cut off for the next one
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
    WHISPER_LABEL_ABOVE: float = 0.25  # of the way from a clip's background to its whisper
    WHISPER_CONTRAST_DB: float = 10.0  # a clip with less cannot be labelled and is left out
    WHISPER_LEVEL: float = 0.3  # of normal speech
    SINGING_LEVEL: tuple[float, float] = (0.5, 2.0)  # soft to belted, of normal speech
    SINGING_PART_SECONDS: int = 5  # songs are long: a piece begins anywhere
    GAP_FILL_HOPS: int = 10  # silences under 200 ms are part of the speech

    # Loss.
    FORMANT_LOSS_OUTPUTS: int = 10

    # Formant labels.
    LPC_ORDER: int = 20
    LPC_MAX_BANDWIDTH_HZ: float = 500.0  # formants 1 to 3
    LPC_HIGH_BANDWIDTH_HZ: float = 800.0  # formants 4 and 5 are broader
    LPC_PREEMPHASIS: float = 0.85
    # Search range of each formant, by the speaker's median pitch (lower or higher voice).
    VOICE_SPLIT_HZ: float = 165.0
    TRACK_RANGES_LOW_HZ: tuple[tuple[float, float], ...] = (
        (200.0, 1100.0),
        (800.0, 2800.0),
        (1900.0, 3300.0),
        (2800.0, 4300.0),
        (3600.0, 5500.0),
    )
    TRACK_RANGES_HIGH_HZ: tuple[tuple[float, float], ...] = (
        (200.0, 1100.0),
        (800.0, 2800.0),
        (1900.0, 3700.0),
        (3100.0, 4800.0),
        (4000.0, 6000.0),
    )
    PITCH_FRAME_SAMPLES: int = 640  # 40 ms
    PITCH_MIN_HZ: float = 60.0
    PITCH_MAX_HZ: float = 400.0
    PITCH_VOICED_CORRELATION: float = 0.45
    LABEL_LOW_PERCENTILE: float = 10.0
    LABEL_HIGH_PERCENTILE: float = 90.0
    LABEL_MARGIN_HZ: float = 50.0
    SPEAKER_UTTERANCES: int = 8


    # NEAT.
    NEAT_HIDDEN_LEAST: int = 8  # random start networks: within the acceptable size
    NEAT_HIDDEN_MOST: int = 12
    CHECKPOINT_EVERY: int = 10  # generations
    HIGH_FORMANT_FIRST: int = 3  # formants from this index start switched off
    HIGH_BAND_COUNT: int = 4  # the last input bands belong to them
    HIGH_FORMANT_ON_PROBABILITY: float = 0.10
    DEFAULT_RUN_DIR: str = "data/vad/fp1/runs"
    DATA_DIR: str = "data/vad/fp1"
    # HYBRID 5 and NEAT 5: the round's schedule ends them, not their own time
    NO_LIMIT_MINUTES: float = 10_000.0
    ENDLESS_PACE_MINUTES: float = 35.0  # over which an endless HYBRID run calms down as it learns
