"""Expected catalog facts and battery geometry for registry tests."""


class RegistryTestConstants:
    """Expected catalog facts and battery geometry."""

    RATE: int = 48000
    BLOCK: int = 128
    EXPECTED_ENTRIES: int = 12
    DEFAULT_CHAIN: tuple = (
        "input",
        "aec",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    OPTIONAL: tuple = ("speech_gate", "anc_input", "anc_filter")
    IMPLEMENTED: frozenset = frozenset(
        {"input", "aec", "gate", "hpf", "comp", "limiter", "output", "speech_gate"}
    )
    LOW_RATE: int = 16000
