"""Inworld on a Mac with a scripted model: true delay, one thread, late blocks, checked files."""

import hashlib
import threading
from pathlib import Path

import numpy as np
import pytest

from src.dsp_inference import InferenceConstants, MlxHopHandler, MlxRuntimeLocator
from src.dsp_nodes.denoise import MlxInworldEngine
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_mlx_model import FakeMlxModel
from tests.support.stub_mlx_runtime_locator import StubMlxRuntimeLocator
from tools.inworld_runtime.mlx_runtime_installer import MlxRuntimeInstaller


class TestMlxInworldEngine:
    """No MLX and no Mac needed."""

    def m_make(self, timeout_ms: float = 5000.0) -> tuple[MlxInworldEngine, FakeMlxModel]:
        """Return a started engine and its model."""
        try:
            model = FakeMlxModel()
            handler = MlxHopHandler(StubMlxRuntimeLocator(), lambda _: model.m_as_module())
            engine = MlxInworldEngine(handler, timeout_ms)
            started = engine.m_start()
            assert started.m_is_ok(), started.m_get_message()
            return engine, model
        except Exception:
            raise
        finally:
            pass

    def test_delay_is_exact_and_one_thread_does_the_work(self) -> None:
        """The voice comes out unchanged after the reported delay, also after a reset."""
        try:
            engine, model = self.m_make()
            noise = (
                np.random.default_rng(4).standard_normal(60 * DenoiseHarness.HOP).astype(np.float32)
                * 0.1
            )
            delay = engine.m_get_core_latency_samples()
            for _ in range(2):
                out = np.zeros_like(noise)
                for start in range(0, noise.size, DenoiseHarness.HOP):
                    assert engine.m_process_hop(
                        noise[start : start + DenoiseHarness.HOP],
                        out[start : start + DenoiseHarness.HOP],
                    )
                assert np.array_equal(out[delay:], noise[:-delay])
                assert engine.m_reset()
            assert len(model.m_threads) == 1 and threading.get_ident() not in model.m_threads
            assert engine.m_close() and not engine.m_is_alive()
        except Exception:
            raise
        finally:
            pass

    def test_late_block_is_silence_and_the_delay_stays(self) -> None:
        """A blocked model never holds the worker longer than the time limit."""
        try:
            engine, model = self.m_make(timeout_ms=1000.0)
            tone, out = DenoiseHarness.s_Tone(0.01), np.ones(DenoiseHarness.HOP, np.float32)
            assert engine.m_process_hop(tone, out)
            model.m_gate.clear()
            assert not engine.m_process_hop(tone, out) and not out.any()
            model.m_gate.set()
            assert engine.m_is_alive() and engine.m_reset()
            assert engine.m_process_hop(tone, out) and engine.m_process_hop(tone, out)
            engine.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_changed_files_are_never_run(self, tmp_path: Path) -> None:
        """The program file is code from the internet: a wrong hash stops everything."""
        try:
            missing = MlxRuntimeLocator(str(tmp_path), has_mlx=True)
            assert missing.m_check_files().m_is_err()
            for name, _ in InferenceConstants.MLX_FILES:
                (tmp_path / name).write_text("something else", encoding="utf-8")
            handler = MlxHopHandler(missing, lambda _: FakeMlxModel().m_as_module())
            assert handler.m_warm_up().m_is_err()
            report = missing.m_probe().m_get_data()
            assert report is not None
            assert report.m_installed is False and report.m_reason
        except Exception:
            raise
        finally:
            pass

    def test_verify_agrees_with_the_app_about_the_mlx_package(self, tmp_path: Path) -> None:
        """Good files without the package are not an installation, and verify says why."""
        try:
            without = StubMlxRuntimeLocator(str(tmp_path), has_mlx=False)
            refused = MlxRuntimeInstaller(without, lambda _: 0).m_verify()
            assert refused.m_is_err()
            assert refused.m_get_message() == InferenceConstants.MSG_INWORLD_NOT_INSTALLED
            complete = StubMlxRuntimeLocator(str(tmp_path), has_mlx=True)
            verified = MlxRuntimeInstaller(complete, lambda _: 0).m_verify()
            assert verified.m_is_ok() and verified.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_installer_saves_the_licences_beside_the_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The licence texts have no pin and are saved all the same."""
        try:
            digest = hashlib.sha256(b"text").hexdigest()
            monkeypatch.setattr(InferenceConstants, "MLX_FILES", (("model.bin", digest),))
            folder = tmp_path / InferenceConstants.MLX_DIR
            locator = MlxRuntimeLocator(str(folder))
            installer = MlxRuntimeInstaller(locator, lambda _: 0, lambda _: b"text")
            installed = installer.m_install()
            assert installed.m_is_ok(), installed.m_get_message()
            for name in InferenceConstants.MLX_LICENSE_FILES:
                assert (folder / name).read_bytes() == b"text"
        except Exception:
            raise
        finally:
            pass

    def test_installer_keeps_only_matching_files(self, tmp_path: Path) -> None:
        """Wrong bytes from the server are refused, and only this folder is ever removed."""
        try:
            folder = tmp_path / InferenceConstants.MLX_DIR
            locator = MlxRuntimeLocator(str(folder))
            installer = MlxRuntimeInstaller(locator, lambda _: 0, lambda _: b"wrong")
            assert installer.m_install().m_is_err()
            assert not (folder / InferenceConstants.MLX_CODE_FILE).exists()
            assert installer.m_remove().m_is_ok() and not folder.exists()
            other = MlxRuntimeInstaller(MlxRuntimeLocator(str(tmp_path)), lambda _: 0)
            assert other.m_remove().m_is_err() and tmp_path.is_dir()
        except Exception:
            raise
        finally:
            pass
