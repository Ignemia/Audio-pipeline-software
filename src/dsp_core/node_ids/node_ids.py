"""Single definition of every node identifier string."""


class NodeIds:
    """Canonical node ids shared by the registry, graph, API, settings, and mockup."""

    INPUT: str = "input"
    AEC: str = "aec"
    GATE: str = "gate"
    DENOISE: str = "denoise"
    HPF: str = "hpf"
    COMP: str = "comp"
    EQ: str = "eq"
    LIMITER: str = "limiter"
    SPEECH_GATE: str = "speech_gate"
    FORMANT_VAD: str = "formant_vad"
    OUTPUT: str = "output"
    ANC_INPUT: str = "anc_input"
    ANC_FILTER: str = "anc_filter"
