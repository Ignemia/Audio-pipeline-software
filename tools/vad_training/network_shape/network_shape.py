"""What all networks of a training process hear and answer."""

from src.dsp_nodes.formant_vad import LookbackInputs
from tools.app_log import AppLog


class NetworkShape:
    """A process trains one kind of network, so this is set once, when it starts.

    Without a word from anyone it is the usual one: 16 bands and all outputs. A specialist has a
    single answer, the output that opens, and may hear lookback inputs behind the bands.
    """

    __s_m_lookback: tuple[float, ...] = ()
    __s_m_single: bool = False

    @staticmethod
    def s_Use(lookback_ms: tuple[float, ...] = (), single: bool = False) -> bool:
        """Set the lookback times, and whether there is only one answer."""
        try:
            LookbackInputs(tuple(lookback_ms))  # refuses times that the app cannot use
            NetworkShape.__s_m_lookback = tuple(float(time) for time in lookback_ms)
            NetworkShape.__s_m_single = single
            return True
        except ValueError:
            raise
        finally:
            pass

    @staticmethod
    def s_Lookback() -> tuple[float, ...]:
        """Return the lookback times in milliseconds."""
        try:
            return NetworkShape.__s_m_lookback
        except Exception as exc:
            return AppLog.s_Handled(exc, ())
        finally:
            pass

    @staticmethod
    def s_Inputs() -> int:
        """Return how many values a network hears."""
        try:
            return LookbackInputs.s_Count(len(NetworkShape.__s_m_lookback))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsSingle() -> bool:
        """True when only the output that opens is in use."""
        try:
            return NetworkShape.__s_m_single
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
