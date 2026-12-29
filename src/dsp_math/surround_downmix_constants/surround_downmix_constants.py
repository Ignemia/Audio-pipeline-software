"""Channel weights and limits of the mix to mono."""

from typing import ClassVar


class SurroundDownmixConstants:
    """Channel weights and limits SurroundDownmixer mixes with."""

    MONO_CHANNELS: int = 1
    STEREO_CHANNELS: int = 2
    STEREO_HALF: float = 0.5
    CHANNEL_ACTIVE_RMS: float = 1e-6
    MIN_ACTIVE_CHANNELS: int = 2  # unknown layouts: never divide by fewer than two
    # Mono weights per channel count, in Windows order: FL FR FC LFE BL BR (SL SR).
    # Modelled on the ITU-R BS.775 downmix, not equal to it: the front pair is halved and the
    # centre 0.35 is half of its 0.707; the surround 0.25 is not from the recommendation; the
    # LFE channel is left out.
    SURROUND_WEIGHTS: ClassVar[dict[int, tuple[float, ...]]] = {
        6: (0.5, 0.5, 0.35, 0.0, 0.25, 0.25),
        8: (0.5, 0.5, 0.35, 0.0, 0.25, 0.25, 0.25, 0.25),
    }
