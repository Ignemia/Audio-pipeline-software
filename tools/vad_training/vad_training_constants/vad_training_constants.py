"""Licence rules, audio geometry and training defaults of the ResonantVAD-CNN toolchain."""

from pathlib import Path


class VadTrainingConstants:
    """Shared literals; the runtime-side geometry lives in ResonantCnnConstants (src)."""

    SAMPLE_RATE: int = 16000
    HOP_SAMPLES: int = 320
    FRAME_SAMPLES: int = 512
    N_MELS: int = 64
    SEGMENT_FRAMES: int = 100
    SHIPPABLE_LICENSES: frozenset[str] = frozenset({"CC0-1.0", "CC-BY-4.0", "CC-BY-3.0"})
    FSD50K_SOURCE: str = "FSD50K"
    FSD50K_SINGING_CLASSES: frozenset[str] = frozenset(
        {"Singing", "Male_singing", "Female_singing", "Child_singing", "Choir", "Humming"}
    )
    FSD50K_VOICE_CLASSES: frozenset[str] = frozenset(
        {
            "Human_voice",
            "Speech",
            "Male_speech_and_man_speaking",
            "Female_speech_and_woman_speaking",
            "Child_speech_and_kid_speaking",
            "Conversation",
            "Narration_and_monologue",
            "Whispering",
            "Shout",
            "Yell",
            "Screaming",
            "Laughter",
            "Crying_and_sobbing",
            "Speech_synthesizer",
        }
    )
    TEACHER_ON: float = 0.5
    TEACHER_OFF: float = 0.35
    SILENCE_BELOW_PEAK_DB: float = 35.0
    SUNG_BELOW_PEAK_DB: float = 20.0
    NOISE_PERCENTILE: float = 10.0
    NOISE_MARGIN_DB: float = 6.0
    SILENCE_FLOOR_DB: float = -80.0
    LEVEL_POWER_FLOOR: float = 1e-12
    SNR_DB_MIN: float = -5.0
    SNR_DB_MAX: float = 30.0
    BENCHMARK_SNR_DB: tuple[float, ...] = (-5.0, 0.0, 5.0, 10.0, 20.0)
    MAX_SKIPPED_FRACTION: float = 0.5
    GAIN_DB_MAX: float = 30.0
    CLIP_DB_MAX: float = 12.0
    VAL_FRACTION: float = 0.1
    TEST_FRACTION: float = 0.1
    SPLIT_BUCKETS: int = 100
    DEFAULT_CHANNELS: int = 64
    DEFAULT_KERNEL: int = 5
    DEFAULT_DILATIONS: tuple[int, ...] = (1, 2, 4, 8)
    DEFAULT_DROPOUT: float = 0.1
    DEFAULT_LEARNING_RATE: float = 2e-3
    DEFAULT_BATCH_SIZE: int = 32
    PARAMETER_BUDGET: int = 100_000
    PARITY_TOLERANCE: float = 1e-4
    MANIFEST_KEY: str = "entries"
    # Below the repository, so a run started elsewhere writes to the same place.
    CHECKPOINT_DIR: str = str(Path(__file__).resolve().parents[3] / "data/vad/checkpoints")
    SMOKE_DIR_PREFIX: str = "vad_smoke_"
    ATTRIBUTION_TITLE: str = "# ResonantVAD-CNN training data attribution"
