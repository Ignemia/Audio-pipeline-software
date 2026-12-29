"""OnnxExporter produces a streaming ONNX the runtime runner can load (skipped without torch)."""

import os
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.speech_gate import ResonantCnnRunner
from tools.vad_training.onnx_exporter import OnnxExporter
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.vad_training_constants import VadTrainingConstants as K

torch = pytest.importorskip("torch")
pytest.importorskip("onnx")
pytest.importorskip("onnxscript")


class TestOnnxExporterParity:
    """T-13002-06: export, parity <= 1e-4 and a real-session load through ResonantCnnRunner."""

    def test_onnx_matches_torch_and_loads_in_the_runtime_runner(self, tmp_path: Path) -> None:
        """Exporter parity gate passes and the production runner can stream the file."""
        try:
            host = OptionalModuleHost()
            model = ResonantVadCnn(host, channels=16, dilations=(1, 2))
            assert model.m_build().m_is_ok()
            ckpt = tmp_path / "ckpt.pt"
            torch.save(
                {
                    "state_dict": model.m_get_container().state_dict(),
                    "config": model.m_get_config(),
                    "val_loss": 0.0,
                },
                ckpt,
            )
            onnx_path = tmp_path / "resonant_vad_cnn.onnx"
            res = OnnxExporter(host).m_export(ckpt, onnx_path)
            assert res.m_is_ok(), res.m_get_message()
            assert (res.m_get_data() or 0.0) <= K.PARITY_TOLERANCE
            runner = ResonantCnnRunner()
            assert runner.m_load(str(onnx_path)).m_is_ok()
            out = np.zeros(2, dtype=np.float32)
            rng = np.random.default_rng(1)
            for _ in range(5):
                runner.m_infer_into((0.1 * rng.standard_normal(320)).astype(np.float32), out)
            assert np.isfinite(out).all() and 0.0 <= float(out[0]) <= 1.0
        except Exception:
            raise
        finally:
            pass

    def test_failed_parity_keeps_the_installed_model(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A bad export neither replaces the working file nor leaves a temporary one."""
        try:
            host = OptionalModuleHost()
            model = ResonantVadCnn(host, channels=8, dilations=(1,))
            assert model.m_build().m_is_ok()
            ckpt = tmp_path / "ckpt.pt"
            torch.save(
                {
                    "state_dict": model.m_get_container().state_dict(),
                    "config": model.m_get_config(),
                },
                ckpt,
            )
            installed = tmp_path / "models" / "resonant_vad_cnn.onnx"
            installed.parent.mkdir()
            installed.write_bytes(b"working model")
            exporter = OnnxExporter(host)
            monkeypatch.setattr(exporter, "m_check_parity", lambda *_a: 1.0)
            assert exporter.m_export(ckpt, installed).m_is_err()
            assert installed.read_bytes() == b"working model"
            assert [p.name for p in installed.parent.iterdir()] == [installed.name]
        except Exception:
            raise
        finally:
            pass

    def test_checkpoint_with_hidden_code_is_refused(self, tmp_path: Path) -> None:
        """KD-030: loading a checkpoint never runs a function stored inside the file."""
        try:
            marker = tmp_path / "ran"

            def reduce(_self: object) -> tuple[object, tuple[str]]:
                """Ask the unpickler to create the marker directory."""
                return (os.mkdir, (str(marker),))

            payload = type("Payload", (), {"__reduce__": reduce})()
            ckpt = tmp_path / "ckpt.pt"
            torch.save({"state_dict": {}, "config": payload}, ckpt)
            assert OnnxExporter(OptionalModuleHost()).m_load_model(ckpt).m_is_err()
            assert not marker.exists()
        except Exception:
            raise
        finally:
            pass

    def test_model_with_nan_weights_is_not_exported(self, tmp_path: Path) -> None:
        """KD-032: NaN outputs fail the parity check and keep the installed model."""
        try:
            host = OptionalModuleHost()
            model = ResonantVadCnn(host, channels=8, dilations=(1,))
            assert model.m_build().m_is_ok()
            weights = {
                key: torch.full_like(value, float("nan")) if value.is_floating_point() else value
                for key, value in model.m_get_container().state_dict().items()
            }
            ckpt = tmp_path / "ckpt.pt"
            torch.save({"state_dict": weights, "config": model.m_get_config()}, ckpt)
            installed = tmp_path / "resonant_vad_cnn.onnx"
            installed.write_bytes(b"working model")
            assert OnnxExporter(host).m_export(ckpt, installed).m_is_err()
            assert installed.read_bytes() == b"working model"
        except Exception:
            raise
        finally:
            pass
