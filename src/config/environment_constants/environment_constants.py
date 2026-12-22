"""CLI flags, config/recording isolation paths, labels, and validation messages."""

from src.config.enums import RuntimeEnvironmentMode
from src.dsp_core import NodeIds


class EnvironmentConstants:
    """CLI flags, config/recording isolation paths, labels, and validation messages."""

    CLI_FLAG_TEST_ENV: str = "--test-env"
    CLI_FLAG_IMPLEMENTED_ONLY: str = "--implemented-only"
    DEFAULT_MODE: RuntimeEnvironmentMode = RuntimeEnvironmentMode.FULL_WORKSTATION
    MIN_CHAIN_NODES: int = 2
    # Offered under + Add Filter; never put into the implemented-only default chain (M16 D12).
    OPT_IN_NODES: tuple[str, ...] = (NodeIds.DENOISE,)
    TEST_ENV_CONFIG_SUBDIR: str = "test_env"
    TEST_ENV_RECORDINGS_SUBDIR: str = "test_env"

    LABEL_FULL_WORKSTATION: str = "Full Workstation"
    LABEL_IMPLEMENTED_ONLY: str = "Implemented-Only Test Env"

    MSG_NODE_LOCKED_PREFIX: str = (
        "Node is not usable in implemented-only testing environment "
        "because it is not yet implemented"
    )
    MSG_EDGE_LOCKED: str = (
        "Graph edge references a node that is locked in implemented-only testing environment"
    )
    MSG_AUDITION_LOCKED: str = (
        "Audition target references a node that is locked in implemented-only testing environment"
    )
    MSG_ENV_USABLE: str = "Node is usable in active runtime environment"

