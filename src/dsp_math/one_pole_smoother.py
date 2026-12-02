"""Single implementation of the one-pole exponential blend used by every smoothing site."""


from src.dsp_math.constants import DspConstants


class OnePoleSmoother:
    """Stateless one-pole blend: y = alpha * previous + (1 - alpha) * new, for scalars and arrays."""

    @classmethod
    def blend(cls, previous: object, new: object, alpha: object) -> object:
        """Return alpha * previous + (1 - alpha) * new with the same operation order as the legacy inline code."""
        return alpha * previous + (DspConstants.UNITY - alpha) * new
