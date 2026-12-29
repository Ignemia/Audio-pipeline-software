"""PinnedModelFetcher: explicit, verified, never-implicit model download (Q2)."""

import hashlib
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from src.dsp_core import ServiceResult
from src.dsp_inference import ModelAssetCatalog, ModelAssetId, PinnedModelFetcher
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.stand_in_model_spec import StandInModelSpec

PAYLOAD = b"pretend-onnx-bytes"


class TestPinnedModelFetcher:
    """Pinned SHA-256, atomic write, offline-safe import, git-ignored destination."""

    @staticmethod
    def c_Fetch(
        opener: Callable[[str], bytes], sha: str, folder: Path
    ) -> ServiceResult[str]:
        """Fetch a stand-in for the speech model with an injected opener (no network)."""
        try:
            spec = StandInModelSpec.s_Make(
                ModelAssetId.SILERO.value, PAYLOAD, "silero_vad.onnx", sha
            )
            return PinnedModelFetcher(opener).m_fetch(spec, folder)
        except Exception:
            raise
        finally:
            pass

    def test_success_writes_verified_file(self, tmp_path: Path) -> None:
        """Matching hash -> file written under dest_dir and the result carries its path."""
        try:
            sha = hashlib.sha256(PAYLOAD).hexdigest().upper()
            res = self.c_Fetch(lambda _url: PAYLOAD, sha, tmp_path)
            assert res.m_is_ok()
            assert Path(str(res.m_get_data())).read_bytes() == PAYLOAD
        except Exception:
            raise
        finally:
            pass

    def test_hash_mismatch_and_network_error_leave_no_model(self, tmp_path: Path) -> None:
        """A wrong hash or an opener error returns an error result and installs no model."""
        try:
            pinned = hashlib.sha256(PAYLOAD).hexdigest()
            tampered = b"x" * len(PAYLOAD)
            assert self.c_Fetch(lambda _url: tampered, pinned, tmp_path).m_is_err()
            assert not (tmp_path / "silero_vad.onnx").exists()

            def boom(_url: str) -> bytes:
                """Simulate a network failure."""
                raise OSError("offline")

            offline = tmp_path / "offline"
            assert self.c_Fetch(boom, pinned, offline).m_is_err()
            assert not offline.exists() or list(offline.iterdir()) == []
        except Exception:
            raise
        finally:
            pass

    def test_a_wrong_hash_leaves_no_catalog_model_file(self, tmp_path: Path) -> None:
        """The pinned fetcher refuses other bytes for a catalog model and keeps nothing."""
        try:
            bad = PinnedModelFetcher(opener=lambda _url: b"not the pinned bytes")
            spec = ModelAssetCatalog.s_Get("dpdfnet2").m_get_data()
            assert spec is not None
            assert bad.m_fetch(spec, tmp_path / "models").m_is_err()
            assert not (tmp_path / "models" / spec.m_file_name).exists()
        except Exception:
            raise
        finally:
            pass

    def test_importing_the_module_never_touches_the_network(self) -> None:
        """Import-time network access would break CI and the no-redistribution rule.

        A fresh process, because this one has the module imported already. The audit hook also
        sees a socket whose error the module would swallow.
        """
        try:
            root = Path(__file__).resolve().parents[2]
            code = (
                "import os, sys\n"
                "sys.addaudithook(lambda name, _args: name.startswith('socket.') and os._exit(3))\n"
                f"from {K.MODULE_TOOLS_FETCHER} import ModelFetcherCli\n"
            )
            done = subprocess.run([sys.executable, "-c", code], cwd=root, timeout=120, check=False)
            assert done.returncode == 0
        except Exception:
            raise
        finally:
            pass

    def test_weights_are_git_ignored_not_redistributed(self) -> None:
        """.gitignore excludes assets/models/*.onnx and the repo tracks no .onnx weights."""
        try:
            root = Path(__file__).resolve().parents[2]
            ignore = (root / ".gitignore").read_text(encoding="utf-8")
            assert "assets/models/*.onnx" in ignore
            tracked = subprocess.run(
                ["git", "ls-files", "*.onnx"], cwd=root, capture_output=True, text=True, check=True
            )
            assert tracked.stdout == ""
        except Exception:
            raise
        finally:
            pass

    def test_catalog_path_keeps_the_licence_file_name(self, tmp_path: Path) -> None:
        """Fetched by id or by itself, the Silero licence has one name."""
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO).m_get_data()
            assert spec is not None
            path = PinnedModelFetcher.c_LicensePath(spec, tmp_path)
            assert path == tmp_path / "LICENSE-silero-vad"
        except Exception:
            raise
        finally:
            pass
