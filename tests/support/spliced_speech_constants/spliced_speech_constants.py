"""Times of the speech pieces that SplicedSpeechRecording cuts out, and how they were found."""


class SplicedSpeechConstants:
    """The times come from the level curve of the clean clips, not from a detector or by hand.

    A piece starts with the first and ends with the last 5 ms frame that is at most 30 dB below
    the loud speech of its clip (95th percentile). At least 60 ms before and after it are quieter.
    These are the longest such pieces of each clip, at most five, each at least 0.6 s long.
    """

    # Clip number -> (start, end) of each piece in seconds of speaker_<n>_clean.
    PIECES_S: dict[int, tuple[tuple[float, float], ...]] = {
        1: ((2.485, 4.230), (7.745, 9.045), (9.105, 10.320), (12.685, 13.950), (14.795, 16.385)),
        2: ((3.220, 4.910), (7.170, 9.430), (10.250, 13.145), (14.990, 17.495), (18.170, 19.325)),
        3: ((2.590, 4.730), (4.815, 6.275), (8.240, 9.540), (11.705, 14.110), (17.295, 19.350)),
    }
    CLIP_S: float = 20.0
    LEVEL_FRAME_S: float = 0.005
    LOUD_PERCENTILE: float = 95.0
    BELOW_LOUD_DB: float = 30.0
    QUIET_AROUND_S: float = 0.060

    # The pause before each piece and after the last one; all longer than the gate stays open.
    PAUSES_S: tuple[float, ...] = (1.0, 0.8, 1.3, 0.9, 1.1, 1.0)
    EDGE_FADE_S: float = 0.002  # no click where a piece is cut
    NOISE_SEED: int = 24
    POWER_FLOOR: float = 1e-12
