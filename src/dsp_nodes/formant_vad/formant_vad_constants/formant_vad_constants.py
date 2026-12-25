"""Names, model limits and output ranges of the Formant activation VAD node."""


class FormantVadConstants:
    """Model file rules and the meaning of the fourteen network outputs."""

    DEFAULT_NAME: str = "Formant activation VAD"

    # Model file (assets/models, tracked with Git LFS).
    MODEL_FILE_NAME: str = "formant_vad.json"
    MODEL_DIR_REL: str = "assets/models"
    REPO_MARKER_FILE: str = "pyproject.toml"
    SCHEMA_VERSION: int = 3  # 1 and 2 had eleven outputs and knew no kinds of voice
    SCHEMA_LOOKBACK: int = 4  # a network that also hears what the bands did a moment ago
    MAX_FILE_BYTES: int = 1048576
    MAIN_NETWORK: str = "main"
    KEY_SCHEMA: str = "schema"
    KEY_METADATA: str = "metadata"
    KEY_NETWORKS: str = "networks"
    LFS_POINTER_PREFIX: str = "version https://git-lfs"

    # Network limits: they bound the work per 20 ms hop.
    INPUT_COUNT: int = 16
    HOP_MS: float = 20.0
    LOOKBACK_MOST_MS: float = 2000.0
    OUTPUT_COUNT: int = 14
    OPEN: int = 0  # this output opens the gate; the next ones are the kinds, as in VoiceKind
    KIND_COUNT: int = 3
    BAND_FIRST: int = 4  # base of formant 1
    MAX_NODES: int = 416  # with gates on all of them a pass takes less than half a millisecond
    MAX_LAYERS: int = 21  # twenty hidden layers and the outputs
    LOGIT_GAIN: float = 4.0
    GATED_LEAK_MAX: float = 0.99  # so that the hold gate of a neuron without memory can act
    GATE_LIMIT: float = 60.0  # of a gate's sum, far beyond "fully open"

    # Meaning of the outputs: open, speech, whisper, singing, then base and range of each
    # formant in Hz. The kinds only count while the gate is open.
    KIND_SURE: float = 0.5  # probability from which a kind is believed
    KIND_HOLD_MS: float = 200.0  # a new kind is taken over after this time
    FORMANT_COUNT: int = 5
    BASE_LIMITS_HZ: tuple[tuple[float, float], ...] = (
        (150.0, 700.0),
        (600.0, 1800.0),
        (1500.0, 3000.0),
        (2600.0, 4200.0),
        (3400.0, 5000.0),
    )
    RANGE_LIMITS_HZ: tuple[tuple[float, float], ...] = (
        (150.0, 900.0),
        (300.0, 1600.0),
        (300.0, 1500.0),
        (300.0, 1500.0),
        (300.0, 1800.0),
    )
    MAX_EDGE_HZ: float = 6000.0

    MAX_HOPS_PER_BLOCK: int = 64
    WARMUP_HOPS: int = 10
    INITIAL_SCRATCH_CAPACITY: int = 4096
    BACKEND_NAME: str = "formant"

    MSG_MODEL_OK: str = "Formant model loaded"
    MSG_MODEL_MISSING: str = "Formant model file not found"
    MSG_MODEL_POINTER: str = "Formant model is only a Git LFS pointer; run 'git lfs pull'"
    MSG_MODEL_OLD: str = (
        "Formant model knows no kinds of voice (it has eleven outputs); a new one must be trained"
    )
    MSG_MODEL_INVALID: str = "Formant model file is not valid"
