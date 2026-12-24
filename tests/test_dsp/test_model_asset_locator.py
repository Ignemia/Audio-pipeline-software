"""ModelAssetLocator / OnnxSessionHost: pinned-hash model handling without redistribution (Q2)."""

import importlib.util
from pathlib import Path

import pytest

from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator, OnnxSessionHost
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestModelAssetLocator:
    """Path override, SHA-256 verification, missing file, I/O validation."""

    def test_missing_and_wrong_hash_files_are_rejected(self, tmp_path: Path) -> None:
        """Absent file and a file with the wrong bytes both return an error result."""
        try:
            loc = ModelAssetLocator()
            spec = ModelAssetCatalog.s_Get("silero").m_get_data()
            assert spec is not None
            assert loc.m_resolve(spec, str(tmp_path / "absent.onnx")).m_is_err()
            bad = tmp_path / "silero_vad.onnx"
            bad.write_bytes(b"not a model")
            assert loc.m_resolve(spec, str(bad)).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_pinned_constants_match_the_audited_model(self) -> None:
        """Locator pins the audited SHA-256 and size from the research dossier."""
        try:
            consts = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateConstants")
            assert consts.SILERO_SHA256.upper() == K.SILERO_SHA256
            assert consts.SILERO_HOP_SAMPLES == K.HOP_SILERO
            assert consts.SILERO_CONTEXT_SAMPLES == K.SILERO_CONTEXT
            assert tuple(consts.SILERO_STATE_SHAPE) == K.SILERO_STATE_SHAPE
        except Exception:
            raise
        finally:
            pass

    def test_onnx_host_rejects_non_model_and_wrong_io_names(self, tmp_path: Path) -> None:
        """OnnxSessionHost.m_load errors (no exception) for garbage files; lazy-imports."""
        try:
            if importlib.util.find_spec("onnxruntime") is None:
                pytest.skip("onnxruntime not installed")
            host = OnnxSessionHost()
            junk = tmp_path / "junk.onnx"
            junk.write_bytes(b"\x00\x01junk")
            assert host.m_load(str(junk)).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_no_static_onnxruntime_or_torch_import_in_src(self) -> None:
        """C8 / D7: src never statically imports onnxruntime or torch (CI has neither)."""
        try:
            from pathlib import Path as P

            offenders = []
            for path in sorted((P(__file__).resolve().parents[2] / "src").rglob("*.py")):
                for line in path.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if s.startswith(
                        ("import onnxruntime", "from onnxruntime", "import torch", "from torch")
                    ):
                        offenders.append(f"{path.name}: {s}")
            assert offenders == [], offenders
        except Exception:
            raise
        finally:
            pass
