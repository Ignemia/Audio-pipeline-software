"""Licence rules, audio geometry and training defaults of the ResonantVAD-CNN toolchain."""

from pathlib import Path

from src.dsp_nodes.speech_gate import ResonantCnnConstants


class VadTrainingConstants:
    """Shared literals; the model contract is the one of the runtime (ResonantCnnConstants)."""

    SAMPLE_RATE: int = ResonantCnnConstants.SAMPLE_RATE
    HOP_SAMPLES: int = ResonantCnnConstants.HOP_SAMPLES
    FRAME_SAMPLES: int = ResonantCnnConstants.FRAME_SAMPLES
    N_MELS: int = ResonantCnnConstants.N_MELS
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
    DEFAULT_SEED: int = 20261217  # trainer and dataset draw from the same seed
    PARITY_SEED: int = 11
    DEFAULT_EPOCHS: int = 30
    ITEMS_PER_ENTRY: int = 1
    SMOKE_EPOCHS: int = 2
    SMOKE_ITEMS_PER_ENTRY: int = 2
    SMOKE_BATCH_SIZE: int = 4
    EXIT_OK: int = 0
    EXIT_FAILED: int = 1
    EXIT_USAGE: int = 2
    EXIT_NOT_ACCEPTED: int = 3
    PARAMETER_BUDGET: int = ResonantCnnConstants.PARAMETER_BUDGET
    PARITY_TOLERANCE: float = ResonantCnnConstants.PARITY_TOLERANCE
    # Augmentation: the chance of each step and its strength.
    PITCH_PROBABILITY: float = 0.3
    WHISPER_PROBABILITY: float = 0.2
    RIR_PROBABILITY: float = 0.3
    BAND_LIMIT_PROBABILITY: float = 0.2
    CLICK_PROBABILITY: float = 0.3
    CLIP_PROBABILITY: float = 0.2
    REFERENCE_PEAK: float = 0.5
    GAIN_DB_UP_MAX: float = 6.0
    RT60_MIN_S: float = 0.1
    RT60_MAX_S: float = 0.8
    DRR_MIN_DB: float = 0.0
    DRR_MAX_DB: float = 15.0
    T60_NEPERS: float = 6.9  # 60 dB of decay, as a multiple of the time constant
    BAND_LIMIT_MIN_HZ: float = 3400.0
    CLICK_COUNT_MIN: int = 1
    CLICK_COUNT_MAX: int = 4
    CLICK_MIN_S: float = 0.005
    CLICK_MAX_S: float = 0.018
    CLICK_DECAY_PARTS: float = 4.0  # the click decays with a time constant of length / this
    CLICK_PEAK_MIN: float = 0.2  # loudness of a click, as a multiple of the clip's peak
    CLICK_PEAK_MAX: float = 1.0
    SEMITONE_MAX: float = 4.0
    ENVELOPE_WINDOW_S: float = 0.02
    WHISPER_PEAK_RATIO: float = 0.3  # peak of the whisper against the peak of the clip
    AUGMENT_FLOOR: float = 1e-12  # keeps divisions by a silent clip or excerpt finite
    MIN_NOISE_PEAK: float = 1e-3
    NOISE_DRAWS: int = 20
    # Synthetic corpus of smoke runs and tests.
    SYNTH_SEED: int = 3
    SYNTH_CLIP_SECONDS: float = 4.0
    SYNTH_PCM_SCALE: float = 32000.0
    SYNTH_SPOKEN_F0_HZ: tuple[float, float] = (95.0, 220.0)
    SYNTH_SUNG_F0_HZ: tuple[float, float] = (200.0, 450.0)
    SYNTH_VIBRATO_DEPTH_HZ: float = 6.0
    SYNTH_VIBRATO_RATE_HZ: float = 5.5
    SYNTH_HARMONICS: int = 11
    SYNTH_HARMONIC_NORM: float = 3.0  # brings the sum of the harmonics below 1
    SYNTH_VOICE_GAIN: float = 0.35
    SYNTH_HISS_GAIN: float = 0.003
    SYNTH_SYLLABLE_HZ: float = 3.5
    SYNTH_SYLLABLE_PHASE_MAX: float = 6.0
    SYNTH_SYLLABLE_THRESHOLD: float = 0.1
    SYNTH_GATE_RAMP_SAMPLES: int = 160
    SYNTH_GATE_RAMP_GAIN: float = 1.5
    SYNTH_DRIFT_SAMPLES: int = 800  # moving mean taken out of the brown noise
    SYNTH_NOISE_PEAK: float = 0.2
    SYNTH_NOISE_CLICKS: int = 5
    SYNTH_NOISE_CLICK_SAMPLES: int = 120
    SYNTH_NOISE_CLICK_MARGIN: int = 200  # no click starts this close to the end
    SYNTH_NOISE_CLICK_GAIN: float = 0.3
    SYNTH_NOISE_FLOOR: float = 1e-9
    MANIFEST_KEY: str = "entries"
    # Names shared by the writer and the reader of a file or report.
    CHECKPOINT_FILE_NAME: str = "ckpt_best.pt"
    CHECKPOINT_STATE_KEY: str = "state_dict"
    CHECKPOINT_CONFIG_KEY: str = "config"
    CONFIG_CHANNELS_KEY: str = "channels"
    CONFIG_KERNEL_KEY: str = "kernel"
    CONFIG_DILATIONS_KEY: str = "dilations"
    CONFIG_DROPOUT_KEY: str = "dropout"
    REPORT_F1_KEY: str = "f1"
    REPORT_STYLE_PREFIX: str = "style_"
    BENCHMARK_MODEL_KEY: str = "resonant_cnn"
    BENCHMARK_REFERENCE_KEY: str = "silero"
    # Below the repository, so a run started elsewhere writes to the same place.
    CHECKPOINT_DIR: str = str(Path(__file__).resolve().parents[3] / "data/vad/checkpoints")
    SMOKE_DIR_PREFIX: str = "vad_smoke_"
    ATTRIBUTION_TITLE: str = "# ResonantVAD-CNN training data attribution"
