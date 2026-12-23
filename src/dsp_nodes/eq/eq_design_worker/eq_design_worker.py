"""Thread that designs the newest request."""

import threading

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqDesignWorker:
    """Designs off the audio thread; requests that pile up collapse into the newest one."""

    def __init__(self, slot: EqDesignSlot) -> None:
        """Publish into slot."""
        try:
            self.__m_slot: EqDesignSlot = slot
            self.__m_pending: tuple[EqSettings, int] | None = None
            self.__m_wake: threading.Event = threading.Event()
            self.__m_stopping: bool = False
            self.__m_thread: threading.Thread | None = None
        except Exception as exc:
            raise RuntimeError("EqDesignWorker failed") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the thread."""
        try:
            if self.m_is_running():
                return ServiceResult.s_Ok(True)
            self.__m_stopping = False
            self.__m_thread = threading.Thread(
                target=self.__m_run, name=EqConstants.WORKER_NAME, daemon=True
            )
            self.__m_thread.start()
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ worker start failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Stop the thread and drop what it had not reached, so a later start cannot revive it."""
        try:
            self.__m_stopping = True
            self.__m_wake.set()
            if self.__m_thread is not None:
                self.__m_thread.join(EqConstants.WORKER_JOIN_SECONDS)
                self.__m_thread = None
            self.__m_pending = None
            self.__m_wake.clear()
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ worker stop failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the thread is alive."""
        try:
            return self.__m_thread is not None and self.__m_thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_submit(self, settings: EqSettings, sample_rate: int) -> bool:
        """Queue the newest request."""
        try:
            self.__m_pending = (settings, sample_rate)
            self.__m_wake.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_run(self) -> bool:
        """Design whenever woken until stopped."""
        try:
            while not self.__m_stopping:
                self.__m_wake.wait()
                self.__m_wake.clear()
                request, self.__m_pending = self.__m_pending, None
                if request is None or self.__m_stopping:
                    continue
                result = EqDesigner.s_Design(*request)
                design = result.m_get_data()
                if result.m_is_ok() and design is not None:
                    self.__m_slot.m_publish(design)
                else:
                    DspLog.s_Error(result.m_get_message(), EqConstants.WORKER_NAME)
            return True
        except Exception as exc:
            raise RuntimeError("EqDesignWorker loop failed") from exc
        finally:
            pass
