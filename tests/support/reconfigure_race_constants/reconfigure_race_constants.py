"""Constants for the plan 12-003 engine and loopback race probes."""

from typing import ClassVar


class ReconfigureRaceConstants:
    """Probe durations, payloads, and thresholds (T-M12-003-03 / -04)."""

    BLOCK: int = 128
    SAMPLE_RATE: int = 48000
    TONE_HZ: float = 220.0
    AMP: float = 0.3
    FEED_SLEEP_S: float = 0.001
    WARMUP_S: float = 0.3
    SETTLE_S: float = 2.0
    POLL_S: float = 0.01
    JOIN_S: float = 3.0
    RECONFIGURE_CYCLES: int = 8
    HTTP_OK: int = 200
    GLOBAL_PATH: str = "/api/global"
    LOOPBACK_PATH: str = "/api/audio/loopback"
    CALIBRATE_PATH: str = "/api/nodes/gate/calibrate"
    GATE_NODE_PATH: str = "/api/nodes/gate"
    BUFFERS: ClassVar[tuple[int, ...]] = (256, 128, 64)
    CAL_DURATION_MS: float = 600.0
    LOOPBACK_DEVICE: str = "{mock-render-usb}"
    PROBE_S: float = 2.0
    READ_COUNT: int = 128
    READ_CAPACITY: int = 512
    MAX_ABS: float = 1.0
    RATES: ClassVar[tuple[tuple[int, int], ...]] = ((44100, 256), (48000, 128))
