"""SileroModelFetcher: explicit, verified, never-implicit model download (Q2)."""

import hashlib
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.dsp_inference import ModelAssetCatalog, ModelAssetId, PinnedModelFetcher
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tools.model_fetcher import SileroModelFetcher

PAYLOAD = b"pretend-onnx-bytes"


class TestSileroModelFetcher:
    """Pinned SHA-256, atomic write, offline-safe import, git-ignored destination."""

    @staticmethod
    def c_Make(opener: Callable[[str], bytes], sha: str) -> Any:
        """Build a fetcher with an injected opener (no network)."""
        try:
            return SileroModelFetcher(
                url="https://example.invalid/silero_vad.onnx", expected_sha256=sha, opener=opener
            )
        except Exception:
            raise
        finally:
            pass

    def test_success_writes_verified_file(self, tmp_path: Path) -> None:
        """Matching hash -> file written under dest_dir and the result carries its path."""
        try:
            sha = hashlib.sha256(PAYLOAD).hexdigest().upper()
            res = self.c_Make(lambda _url: PAYLOAD, sha).m_fetch(tmp_path)
            assert res.m_is_ok()
            assert Path(str(res.m_get_data())).read_bytes() == PAYLOAD
        except Exception:
            raise
        finally:
            pass

    def test_hash_mismatch_and_network_error_leave_no_file(self, tmp_path: Path) -> None:
        """A wrong hash or an opener error returns an error result and writes nothing."""
        try:
            bad = self.c_Make(lambda _url: b"tampered", hashlib.sha256(PAYLOAD).hexdigest())
            assert bad.m_fetch(tmp_path).m_is_err()

            def boom(_url: str) -> bytes:
                """Simulate a network failure."""
                raise OSError("offline")

            assert (
                self.c_Make(boom, hashlib.sha256(PAYLOAD).hexdigest()).m_fetch(tmp_path).m_is_err()
            )
            assert list(tmp_path.iterdir()) == []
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
                f"from {K.MODULE_TOOLS_FETCHER} import SileroModelFetcher\n"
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
