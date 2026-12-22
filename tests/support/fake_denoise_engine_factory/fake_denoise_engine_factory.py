"""DenoiseEngineFactory stand-in: hands out one scripted engine and records the requests."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.denoise import DenoiseEngineId
from tests.support.fake_denoise_engine import FakeDenoiseEngine


class FakeDenoiseEngineFactory:
    """Same methods as DenoiseEngineFactory (plan section 14.5); engine None = nothing installed."""

    def __init__(
        self,
        engine: FakeDenoiseEngine | None,
        automatic: DenoiseEngineId = DenoiseEngineId.DPDFNET_8,
    ) -> None:
        """Keep the engine and what Automatic resolves to."""
        try:
            self.m_engine: FakeDenoiseEngine | None = engine
            self.m_automatic: DenoiseEngineId = automatic
            self.m_selected: list[str] = []
            self.m_created: list[DenoiseEngineId] = []
            self.m_adapters: list[int] = []
        except Exception:
            raise
        finally:
            pass

    def m_select(self, requested: str, adapter: str) -> ServiceResult[DenoiseEngineId]:
        """Resolve "auto" to the scripted engine."""
        try:
            self.m_selected.append(f"{requested}@{adapter}")
            if self.m_engine is None:
                return ServiceResult.s_Err("no model installed", StatusCode.ERROR)
            if requested == DenoiseEngineId.AUTO.value:
                return ServiceResult.s_Ok(self.m_automatic, "")
            return ServiceResult.s_Ok(DenoiseEngineId(requested), "")
        except Exception:
            raise
        finally:
            pass

    def m_get_adapter_index(self, adapter: str) -> int:
        """Return the adapter number."""
        try:
            return int(adapter) if adapter.isdigit() else 0
        except Exception:
            raise
        finally:
            pass

    def m_create(
        self, engine_id: DenoiseEngineId, adapter_index: int
    ) -> ServiceResult[FakeDenoiseEngine]:
        """Hand out the scripted engine."""
        try:
            self.m_created.append(engine_id)
            self.m_adapters.append(adapter_index)
            if self.m_engine is None:
                return ServiceResult.s_Err("no model installed", StatusCode.ERROR)
            return ServiceResult.s_Ok(self.m_engine, "")
        except Exception:
            raise
        finally:
            pass
