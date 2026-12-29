"""Constants for AudioEngine command path and fault-containment tests."""


class EngineCommandTestConstants:
    """Block geometry, timings, and probe-node identifiers."""

    BLOCK: int = 128
    COMMANDS: int = 150
    INJECT_BLOCKS: int = 12
    FAILING_BLOCKS: int = 3
    WAIT_S: float = 5.0
    # For the DSP worker to get through a few blocks; long only when something is wrong.
    WORKER_WAIT_S: float = 20.0
    POLL_S: float = 0.002
    FEED_SLEEP_S: float = 0.0005
    COMMAND_TIMEOUT_S: float = 3.0
    PROBE_ID: str = "comp"
    PROBE_NAME: str = "Probe"
    ERROR_PREFIX: str = "RuntimeError: probe failure"
    ERROR_MESSAGE: str = "probe failure\nsecond line " + "x" * 400
    TONE_HZ: float = 180.0
    TONE_AMP: float = 0.3
    SAMPLE_RATE: int = 48000
    SHORT_JOIN_S: float = 0.05
    GATE_WAIT_S: float = 10.0
