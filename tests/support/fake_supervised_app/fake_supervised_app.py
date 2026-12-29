"""What the denoise supervisor's parts take from the launcher, without audio or a window."""

from src.config import InMemorySettingsRepository, PipelineStateStoreService
from src.dsp_core import AudioNode, ServiceResult
from src.dsp_graph import AudioGraphService


class FakeSupervisedApp:
    """A real graph and settings store around one denoise node."""

    def __init__(self, node: AudioNode) -> None:
        """Register the node and start with factory settings."""
        try:
            self.m_graph: AudioGraphService = AudioGraphService()
            self.m_graph.m_register_node(node)
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository()
            )
            self.m_store.m_initialize()
            self.m_stops: int = 0
            self.m_busy_reason: str = ""
        except Exception:
            raise
        finally:
            pass

    def m_is_running(self) -> bool:
        """The app is up until it is stopped."""
        try:
            return self.m_stops == 0
        except Exception:
            raise
        finally:
            pass

    def m_get_busy_reason(self) -> str:
        """What a restart would cut off, as the test sets it."""
        try:
            return self.m_busy_reason
        except Exception:
            raise
        finally:
            pass

    def m_is_stop_requested(self) -> bool:
        """No signal arrives."""
        try:
            return False
        except Exception:
            raise
        finally:
            pass

    def m_get_graph(self) -> AudioGraphService:
        """Return the live graph."""
        try:
            return self.m_graph
        except Exception:
            raise
        finally:
            pass

    def m_get_state_store(self) -> PipelineStateStoreService:
        """Return the settings."""
        try:
            return self.m_store
        except Exception:
            raise
        finally:
            pass

    def m_stop_parts(self) -> ServiceResult[bool]:
        """Count."""
        try:
            self.m_stops += 1
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass
