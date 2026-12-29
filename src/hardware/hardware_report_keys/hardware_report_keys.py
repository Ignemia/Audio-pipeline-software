"""Keys of the answer of GET /api/hardware."""


class HardwareReportKeys:
    """Read by hardwareApi.ts of the page."""

    STATE: str = "state"
    TIER: str = "tier"
    PROCESSOR: str = "processor"
    GRAPHICS: str = "graphics"
    GRAPHICS_RATING: str = "graphics_rating"
    MEMORY_RATING: str = "memory_rating"
    FITS: str = "fits"
    WARNINGS: str = "warnings"

    # the processor; a graphics card has the name too
    NAME: str = "name"
    CORES: str = "cores"
    FAST_CORES: str = "fast_cores"
    THREADS: str = "threads"
    RATING: str = "rating"

    # a graphics card; the computer has the memory too
    KEY: str = "key"
    MEMORY_MB: str = "memory_mb"
    USED_BY_GAMES: str = "used_by_games"

    # how a model fits; a warning has model, device and basis too
    MODEL: str = "model"
    DEVICE: str = "device"
    FIT: str = "fit"
    BASIS: str = "basis"
    P95_MS: str = "p95_ms"  # also a number of a warning, as the next two

    LIMIT_MS: str = "limit_ms"
    MEMORY_GB: str = "memory_gb"

    # a warning
    ID: str = "id"
    NODE_ID: str = "node_id"
    NUMBERS: str = "numbers"
