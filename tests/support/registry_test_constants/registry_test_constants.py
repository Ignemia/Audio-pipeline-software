"""Expected catalog facts and battery geometry for registry tests."""


class RegistryTestConstants:
    """Expected catalog facts and battery geometry."""

    RATE: int = 48000
    BLOCK: int = 128
    EXPECTED_ENTRIES: int = 11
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
    OPTIONAL: tuple = ("anc_input", "anc_filter")
    IMPLEMENTED: frozenset = frozenset(
        {"input", "aec", "gate", "comp", "limiter", "output"}
    )
    LOW_RATE: int = 16000
