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

    MSG_INVALID_PARAMETER: str = "Unknown denoise parameter"
    MSG_INVALID_VALUE: str = "Invalid denoise value"
    MSG_OUT_OF_RANGE: str = "Denoise value is out of range"
    MSG_NOT_BUILT: str = "Noise removal is not built yet; audio passes through unchanged"
