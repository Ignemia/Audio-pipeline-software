"""Expected catalog facts and battery geometry for registry tests."""


class RegistryTestConstants:
    """Expected catalog facts and battery geometry."""

    RATE: int = 48000
    BLOCK: int = 128
    EXPECTED_ENTRIES: int = 13
    DEFAULT_CHAIN: tuple = (
        "input",
        "gate",
        "aec",
        "denoise",
        "hpf",
        "speech_gate",
        "eq",
        "limiter",
        "comp",
        "output",
    )
    OPTIONAL: tuple = ("formant_vad", "anc_input", "anc_filter")
    IMPLEMENTED: frozenset = frozenset(
        {
            "input",
            "aec",
            "gate",
            "hpf",
            "comp",
            "limiter",
            "output",
            "speech_gate",
            "formant_vad",
        }
    )
    LOW_RATE: int = 16000
