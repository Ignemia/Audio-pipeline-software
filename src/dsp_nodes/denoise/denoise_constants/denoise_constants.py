"""Ranges, defaults, hardware name tables and messages of the AI denoise node."""


class DenoiseConstants:
    """Single home of the denoise numbers (plan section 5)."""

    DEFAULT_NAME: str = "AI Denoise"
    MIN_LIMIT_DB: float = 6.0
    MAX_LIMIT_DB: float = 60.0
    DEFAULT_LIMIT_DB: float = 28.0
    MIN_STABILITY_MS: float = 0.0
    MAX_STABILITY_MS: float = 40.0
    DEFAULT_STABILITY_MS: float = 0.0
    ADAPTER_AUTO: str = "auto"
    MAX_ADAPTER_INDEX: int = 15
    PRESET_MATCH_TOLERANCE_DB: float = 0.5

    LEGACY_OFF_MODEL: str = "Off"
    ENTRY_VRAM_MB: int = 4096
    LAPTOP_MARKER: str = "Laptop"
    HIGH_NVIDIA_NAMES: tuple[str, ...] = (
        "RTX 5090",
        "RTX 5080",
        "RTX 5070",
        "RTX 5060 Ti",
        "RTX 4090",
        "RTX 4080",
        "RTX 4070",
        "RTX 3090",
        "RTX 3080",
    )
    HIGH_AMD_NAMES: tuple[str, ...] = ("RX 9070", "RX 7900")

    WARMUP_HOPS: int = 30
    DPDFNET_CORE_LATENCY_SAMPLES: int = 2400
    # A hop takes about 6 of its 10 ms on an RTX 4070 Ti: 10% came late without this, none with.
    DPDFNET_8_HEADROOM_SAMPLES: int = 480
    PROCESSOR_INDEX: int = -1  # in place of a graphics adapter: run on the CPU
    MAX_BLOCK_SAMPLES: int = 16384
    INITIAL_BLOCK_SAMPLES: int = 2048
    RING_CAPACITY: int = 65536
    RATE_MARGIN_SAMPLES: int = 8
    LATE_WINDOW_HOPS: int = 200
    BUSY_PERCENTILE: float = 75.0
    MAX_RESTARTS: int = 3
    RESTART_WINDOW_S: float = 60.0
    WORKER_IDLE_S: float = 0.001
    WORKER_JOIN_S: float = 2.0
    WORKER_THREAD_NAME: str = "ra-denoise"
    LOADER_THREAD_NAME: str = "ra-denoise-load"
    FADE_MS: float = 10.0
    LIMIT_SMOOTH_MS: float = 20.0
    REDUCTION_SMOOTH: float = 0.9
    # Asleep while the speech gate is closed: the last words plus this long are played first.
    SLEEP_MARGIN_MS: float = 20.0
    # Also forget the learned room noise. False keeps it, if sentence starts sound worse.
    CLEAR_MODEL_MEMORY: bool = True
    MIN_POWER: float = 1e-10

    MSG_WRONG_MODEL: str = "This file is not a DPDFNet model"
    MSG_WARMUP_FAILED: str = "The model produced invalid audio during start-up"
    MSG_NO_MODEL: str = "No noise removal model is installed"
    MSG_INWORLD_CARD: str = "Inworld needs a high-end NVIDIA card"
    MSG_REPLACED: str = "{requested} cannot run here, so {engine} is used"
    MSG_WAITING: str = "Noise removal starts as soon as audio runs through it"
    MSG_PREVIEW_NO_MODEL: str = "Previews need a downloaded DPDFNet model"
    MSG_LOADING: str = "Loading the noise removal model"
    MSG_STILL_RUNNING: str = "Stop the worker first"
    MSG_CRASHED: str = "The noise removal model keeps failing"
    MSG_INVALID_PARAMETER: str = "Unknown denoise parameter"
    MSG_INVALID_VALUE: str = "Invalid denoise value"
    MSG_OUT_OF_RANGE: str = "Denoise value is out of range"
    MSG_NOT_BUILT: str = "AI Denoise is not part of this pipeline"
