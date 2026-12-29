"""InworldRuntimeLocator and InworldEngine start-up: every unusable state has a clear reason."""

import ctypes
import json
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from src.common import FileDigest, FileDigestCache, RepositoryRoot
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    HopChannelParent,
    InferenceConstants,
    InworldChildProcess,
    InworldRuntimeLocator,
)
from src.dsp_inference.inworld_child_main import InworldChildMain
from src.dsp_nodes.denoise import InworldEngine
from tools.inworld_runtime import InworldRuntimeInstaller
from tools.runtime_install.runtime_install_steps import RuntimeInstallSteps

ECHO_CHILD = Path(__file__).resolve().parents[1] / "support" / "hop_child_script" / "__init__.py"


class TestInworldRuntimeLocator:
    """Fake runtime folders only; nothing is installed."""

    @staticmethod
    def c_Report(folder: Path) -> dict[str, object]:
        """Probe a folder."""
        try:
            report = InworldRuntimeLocator(str(folder)).m_probe().m_get_data()
            assert report is not None
            return report.m_to_dict()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_AddWeights(monkeypatch: pytest.MonkeyPatch, runtime: Path) -> Path:
        """Put a small weights file where the pinned one belongs and let it count as that."""
        try:
            digest = FileDigest.s_OfBytes(b"weights")
            monkeypatch.setattr(InferenceConstants, "INWORLD_WEIGHTS_SHA256", digest)
            weights = InworldRuntimeLocator(str(runtime)).m_weights_path()
            weights.parent.mkdir(parents=True)
            weights.write_bytes(b"weights")
            return weights
        except Exception:
            raise
        finally:
            pass

    def test_runtime_states(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Missing, broken, outdated and ready give the right reason."""
        try:
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            assert self.c_Report(runtime)["reason"] == InferenceConstants.MSG_INWORLD_NOT_INSTALLED
            python = InworldRuntimeLocator(str(runtime)).m_python_path()
            python.parent.mkdir(parents=True)
            python.write_bytes(b"")
            assert self.c_Report(runtime)["reason"] == InferenceConstants.MSG_INWORLD_BROKEN
            stamp = runtime / InferenceConstants.INWORLD_STAMP_FILE
            stamp.write_text(json.dumps({"torch": "1.0"}), encoding="utf-8")
            assert self.c_Report(runtime)["reason"] == InferenceConstants.MSG_INWORLD_OUTDATED
            stamp.write_text(json.dumps(InworldRuntimeLocator.s_ExpectedStamp()), encoding="utf-8")
            assert self.c_Report(runtime)["reason"] == InferenceConstants.MSG_INWORLD_BROKEN
            weights = self.c_AddWeights(monkeypatch, runtime)
            report = self.c_Report(runtime)
            assert report["installed"] is True and report["reason"] == ""
            weights.write_bytes(b"damaged weights")
            assert self.c_Report(runtime)["reason"] == InferenceConstants.MSG_INWORLD_BROKEN
            locked = ServiceResult.s_Err("locked by another program", StatusCode.ERROR, "")
            with monkeypatch.context() as patch:
                patch.setattr(FileDigestCache, "s_OfFile", lambda _path: locked)
                assert self.c_Report(runtime)["reason"] == "locked by another program"
            environment = InworldRuntimeLocator(str(runtime)).m_child_environment()
            assert environment["HF_HUB_OFFLINE"] == "1" and "PYTHONPATH" not in environment
            absent = InworldRuntimeLocator(str(tmp_path / "none"))
            missing = InworldEngine(InworldChildProcess(absent))
            assert missing.m_start().m_get_message() == InferenceConstants.MSG_INWORLD_NOT_INSTALLED
        except Exception:
            raise
        finally:
            pass

    def test_the_users_own_cache_folder_does_not_move_the_weights(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The child and the installer download where the check looks."""
        try:
            monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path / "mine"))
            monkeypatch.setenv("HUGGINGFACE_HUB_CACHE", str(tmp_path / "older"))
            environment = InworldRuntimeLocator(str(tmp_path)).m_child_environment()
            assert environment["HF_HOME"] == str(tmp_path / InferenceConstants.INWORLD_HF_DIR)
            assert "HF_HUB_CACHE" not in environment
            assert "HUGGINGFACE_HUB_CACHE" not in environment
        except Exception:
            raise
        finally:
            pass

    def test_damaged_stamp_keeps_the_install_command(self, tmp_path: Path) -> None:
        """A stamp that cannot be read means "install again", not "no NVIDIA card"."""
        try:
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            python = InworldRuntimeLocator(str(runtime)).m_python_path()
            python.parent.mkdir(parents=True)
            python.write_bytes(b"")
            (runtime / InferenceConstants.INWORLD_STAMP_FILE).write_text("{", encoding="utf-8")
            report = self.c_Report(runtime)
            assert report["reason"] == InferenceConstants.MSG_INWORLD_BROKEN
            assert report["install_command"] == InferenceConstants.INWORLD_INSTALL_COMMAND
        except Exception:
            raise
        finally:
            pass

    def test_a_retry_after_a_full_disk_checks_the_space(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The folder of a failed install does not stand for the room it still needs."""
        try:
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(shutil, "which", lambda _: "nvidia-smi")
            monkeypatch.setattr(shutil, "disk_usage", lambda _: SimpleNamespace(free=0))
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            locator = InworldRuntimeLocator(str(runtime))
            locator.m_python_path().parent.mkdir(parents=True)
            locator.m_python_path().write_bytes(b"")
            installer = InworldRuntimeInstaller(locator, lambda *_: 1)
            assert installer.m_install().m_get_message() == installer.MSG_NO_SPACE
            stamp = runtime / InferenceConstants.INWORLD_STAMP_FILE
            stamp.write_text(json.dumps(InworldRuntimeLocator.s_ExpectedStamp()), encoding="utf-8")
            self.c_AddWeights(monkeypatch, runtime)
            message = installer.m_install().m_get_message()
            assert message.startswith(RuntimeInstallSteps.MSG_STEP_FAILED)
        except Exception:
            raise
        finally:
            pass

    def test_an_install_that_does_not_start_says_so(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failed check is a start failure, not a speed check to wait for."""
        try:
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(shutil, "which", lambda _: "nvidia-smi")
            free = SimpleNamespace(free=InferenceConstants.INWORLD_REQUIRED_FREE_BYTES)
            monkeypatch.setattr(shutil, "disk_usage", lambda _: free)
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            self.c_AddWeights(monkeypatch, runtime)

            def c_Run(command: list[str], _: dict[str, str]) -> int:
                """Only the last check of the runtime fails."""
                return int(InworldChildMain.VERIFY_FLAG in command)

            installer = InworldRuntimeInstaller(
                InworldRuntimeLocator(str(runtime)), c_Run, lambda _: b"text"
            )
            message = installer.m_install().m_get_message()
            assert InferenceConstants.MSG_INWORLD_START_FAILED in message
            assert "speed" not in message
        except Exception:
            raise
        finally:
            pass

    def test_a_half_removed_runtime_is_not_installed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The app holds a file: the rest may stay, but Inworld no longer counts as installed."""
        try:
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            locator = InworldRuntimeLocator(str(runtime))
            locator.m_python_path().parent.mkdir(parents=True)
            locator.m_python_path().write_bytes(b"")
            (runtime / InferenceConstants.VENV_CONFIG_FILE).write_bytes(b"")
            stamp = runtime / InferenceConstants.INWORLD_STAMP_FILE
            stamp.write_text(json.dumps(InworldRuntimeLocator.s_ExpectedStamp()), encoding="utf-8")
            self.c_AddWeights(monkeypatch, runtime)
            assert self.c_Report(runtime)["installed"]
            monkeypatch.setattr(shutil, "rmtree", Mock(side_effect=PermissionError("torch.dll")))
            installer = InworldRuntimeInstaller(locator)
            message = installer.m_remove().m_get_message()
            assert "torch.dll" in message and message.endswith(installer.MSG_IN_USE_HINT)
            assert not self.c_Report(runtime)["installed"]
        except Exception:
            raise
        finally:
            pass

    def test_remove_only_touches_its_own_folder(self, tmp_path: Path) -> None:
        """A folder that is not a runtime is left alone."""
        try:
            foreign = tmp_path / "documents"
            foreign.mkdir()
            installer = InworldRuntimeInstaller(InworldRuntimeLocator(str(foreign)))
            assert installer.m_remove().m_is_err() and foreign.is_dir()
            steps = InworldRuntimeInstaller(
                InworldRuntimeLocator(str(tmp_path / "x"))
            ).m_get_steps()
            text = " ".join(" ".join(step) for step in steps)
            assert (
                InferenceConstants.INWORLD_COMMIT in text
                and InferenceConstants.INWORLD_WEIGHTS_REVISION in text
            )
        except Exception:
            raise
        finally:
            pass

    def test_install_pins_packages_and_keeps_licences(self, tmp_path: Path) -> None:
        """Every package is locked by checksum; LICENSE and NOTICE come from the pinned commit."""
        try:
            asked: list[str] = []

            def c_Open(url: str) -> bytes:
                """Keep the address and answer with a text."""
                asked.append(url)
                return b"text"

            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            runtime.mkdir()
            installer = InworldRuntimeInstaller(
                InworldRuntimeLocator(str(runtime)), opener=c_Open
            )
            steps = installer.m_get_steps()
            installs = [step for step in steps if "install" in step]
            assert all("--require-hashes" in step for step in installs[:-1])
            assert installs[-1][-1].endswith(f"#sha256={InferenceConstants.INWORLD_PACKAGE_SHA256}")
            lock = RepositoryRoot.s_Find() / InferenceConstants.INWORLD_LOCK_FILE
            assert any(str(lock) in step for step in installs)
            pins = lock.read_text(encoding="utf-8")
            assert f"\ntorch=={InferenceConstants.INWORLD_TORCH} " in pins
            assert f"\ntriton-windows=={InferenceConstants.INWORLD_TRITON_WINDOWS} " in pins
            assert installer.m_save_licences().m_is_ok()
            for name in InferenceConstants.INWORLD_LICENSE_FILES:
                assert (runtime / name).read_bytes() == b"text"
            assert len(asked) == 2 and all(InferenceConstants.INWORLD_COMMIT in u for u in asked)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(not HopChannelParent.s_IsSupported(), reason="named events need Windows")
    def test_engine_runs_a_child_process(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Start, pair hops into 20 ms blocks, report the delay, stop (echo child)."""
        monkeypatch.setenv("RA_HOP_SIZE", str(InferenceConstants.INWORLD_BLOCK_SAMPLES))
        child_process = InworldChildProcess(
            child_script=str(ECHO_CHILD), python_path=sys.executable, start_timeout_s=30.0
        )
        engine = InworldEngine(child_process, block_timeout_ms=1000.0)
        try:
            started = engine.m_start()
            assert started.m_is_ok(), started.m_get_message()
            assert engine.m_get_core_latency_samples() == 2944 + 480
            handle = engine.m_get_process_handle().m_get_data()  # not the venv launcher
            assert handle is not None
            child = ctypes.WinDLL("kernel32").GetProcessId(ctypes.c_void_p(handle))
            assert child not in (0, os.getpid())
            hop_out = np.zeros(480, np.float32)
            heard = []
            for value in (1.0, 2.0, 3.0, 4.0, 5.0):
                assert engine.m_process_hop(np.full(480, value, np.float32), hop_out)
                assert np.all(hop_out == hop_out[0])
                heard.append(float(hop_out[0]))
            assert heard == [0.0, 2.0, 4.0, 6.0, 8.0]
            assert engine.m_reset()
            assert engine.m_close() and not engine.m_is_alive()
            assert not engine.m_process_hop(hop_out, hop_out)
        except Exception:
            raise
        finally:
            engine.m_close()
