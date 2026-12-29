"""ResonantVadCnn on a computer without torch; runs everywhere (T-13002-05)."""

import pytest

from src.dsp_core import ServiceResult
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn


class TestResonantVadCnnWithoutTorch:
    """The message for users without torch."""

    def test_build_without_torch_is_an_error_result(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A host that cannot import torch makes m_build an ERROR (never an exception)."""
        try:
            host = OptionalModuleHost()
            monkeypatch.setattr(host, "m_is_available", lambda _name: False)
            monkeypatch.setattr(host, "m_get_module", lambda _name: ServiceResult.s_Err("no torch"))
            assert ResonantVadCnn(host).m_build().m_is_err()
        except Exception:
            raise
        finally:
            pass
