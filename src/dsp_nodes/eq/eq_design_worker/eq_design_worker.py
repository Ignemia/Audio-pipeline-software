# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Thread that designs the newest request."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesignWorker:
    """Thread that designs the newest request."""

    def __init__(self, slot: EqDesignSlot) -> None:
        """Publish into slot."""
        try:
            self.__m_slot: EqDesignSlot = slot
        except Exception as exc:
            raise RuntimeError("Failed to initialize EqDesignWorker") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread."""
        try:
            return ServiceResult.s_Err("EQ worker is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ worker is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Stop the thread."""
        try:
            return ServiceResult.s_Err("EQ worker is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ worker is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread is alive."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_submit(self, settings: EqSettings, sample_rate: int) -> bool:
        """Queue the newest request."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
