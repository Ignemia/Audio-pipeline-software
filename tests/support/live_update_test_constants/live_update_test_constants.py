"""Stress timings, block geometry, and payloads for live API tests."""


class LiveUpdateTestConstants:
    """Stress timings, block geometry, and parameter sequences that crashed the worker before."""

    BLOCK: int = 128
    SAMPLE_RATE: int = 48000
    TONE_HZ: float = 180.0
    WHISPER_AMP: float = 0.05
    SHOUT_AMP: float = 3.0
    PHRASE_BLOCKS: int = 300
    FEED_SLEEP_S: float = 0.0005
    # One block per block time, as a sound device delivers them.
    REAL_TIME_BLOCK_S: float = BLOCK / SAMPLE_RATE
    # Fixed numbers of rounds, so that a slow PC tests as much as a fast one.
    LIMITER_ROUNDS: int = 20
    AEC_ROUNDS: int = 20
    JOIN_S: float = 3.0
    BLOCK_WAIT_S: float = 20.0
    # The longest a live change may keep the feeder waiting for room in the full input ring. A
    # normal run does not wait at all; the limit is for a loaded computer.
    MAX_ROOM_WAIT_S: float = 1.0
    LIMITER_SEQUENCE: tuple[dict[str, object], ...] = (
        {"lookahead": 0.5},
        {"lookahead": 5.0},
        {"holdMs": 5.0},
        {"holdMs": 0.0},
        {"reactionMode": "smooth"},
        {"reactionMode": "fast"},
        {"truePeak": False},
        {"truePeak": True},
    )
    AEC_SEQUENCE: tuple[dict[str, object], ...] = (
        {"tailMs": 32.0},
        {"tailMs": 256.0},
        {"tailMs": 128.0},
    )
    LIMITER_ID: str = "limiter"
    AEC_ID: str = "aec"
    VALID_CEILING_DB: float = -2.0
    INVALID_RELEASE_MS: float = 9999.0
    APP_MODE_ADV: str = "adv"
    BOOM: str = "boom"
    GATE_ID: str = "gate"
    GRAPH_EDGES_PATH: str = "/api/graph/edges"
    AUDITION_PATH: str = "/api/audition"
    CALIBRATE_PATH: str = "/api/nodes/gate/calibrate"
    SETTINGS_PATH: str = "/api/settings"
    ACTIVE_NODES_KEY: str = "active_nodes"
    EDGES_KEY: str = "edges"
    SELECTED_IDS_KEY: str = "selected_node_ids"
    CAL_DURATION_KEY: str = "duration_ms"
    CAL_DURATION_MS: float = 600.0
    GRAPH_ROUNDS: int = 24
    GHOST_NODE: str = "ghost_node"
    INPUT_NODE: str = "node-input"
    OUTPUT_NODE: str = "node-output"
    GATE_NODE: str = "node-gate"
    AEC_NODE: str = "node-aec"
    PIN_IN: str = "pin-in"
    FROM_KEY: str = "fromNode"
    TO_KEY: str = "toNode"
    TO_PIN_KEY: str = "toPin"
    MIN_EDGE_COMMANDS: int = 3
    HYDRATE_AUDITION_COMMANDS: int = 2
