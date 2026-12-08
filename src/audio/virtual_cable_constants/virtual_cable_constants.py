"""Name patterns that identify virtual audio cables and virtual inputs (Task 21-002A)."""


class VirtualCableConstants:
    """Case-insensitive name patterns for auto-detected virtual inputs (playback endpoints).

    Only endpoints whose audio reappears as a virtual microphone match. Mixer sinks the user
    listens through (SteelSeries Sonar Chat/Gaming/Media, Steam Streaming Speakers) are real
    listening outputs: they stay out of this list and stay valid AEC loopback references.
    """

    NAME_PATTERNS: tuple[str, ...] = (
        r"\bCABLE(-[A-D])? Input\b",
        r"\bVoiceMeeter( Aux| VAIO3)? Input\b",
        r"VB-Audio",
        r"\bVirtual Cable\b",
        r"\bVirtual Audio Cable\b",
        r"\bVirtual Mic(rophone)?\b",
        r"\bSonar - Microphone\b",
        r"\bSteam Streaming Microphone\b",
    )
    LEGACY_DEFAULT_DEST: str = "VB-Cable In"
    MAX_USER_FLAGGED: int = 16
