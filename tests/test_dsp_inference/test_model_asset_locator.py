"""ModelAssetLocator / OnnxSessionHost: pinned-hash model handling without redistribution (Q2)."""

import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetLocator,
    ModelAssetSpec,
    OnnxSessionHost,
)
from src.dsp_nodes.speech_gate import SpeechGateConstants
from tests.support.speech_gate_test_constants import SpeechGateTestConstants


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

    def test_a_matching_file_is_accepted_until_its_content_changes(self, tmp_path: Path) -> None:
        """The pinned bytes are accepted; the cached fingerprint does not outlive the file."""
        try:
            model = tmp_path / "model.onnx"
            model.write_bytes(b"pinned bytes")
            digest = hashlib.sha256(b"pinned bytes").hexdigest()
            spec = ModelAssetSpec(
                "model", "model", model.name, "", digest, model.stat().st_size, "MIT", "", True
            )
            locator = ModelAssetLocator()
            accepted = locator.m_resolve(spec, str(model))
            assert accepted.m_is_ok(), accepted.m_get_message()
            assert accepted.m_get_data() == str(model.resolve())
            model.write_bytes(b"other bytes, longer")
            refused = locator.m_resolve(spec, str(model))
            assert refused.m_is_err()
            assert refused.m_get_message().startswith(InferenceConstants.MSG_MODEL_HASH)
        except Exception:
            raise
        finally:
            pass

    def test_pinned_constants_match_the_audited_model(self) -> None:
        """Locator pins the audited SHA-256 and size from the research dossier."""
        try:
            assert InferenceConstants.SILERO_SHA256.upper() == SpeechGateTestConstants.SILERO_SHA256
            audited = SpeechGateTestConstants
            assert SpeechGateConstants.SILERO_HOP_SAMPLES == audited.HOP_SILERO
            assert SpeechGateConstants.SILERO_CONTEXT_SAMPLES == audited.SILERO_CONTEXT
            assert tuple(SpeechGateConstants.SILERO_STATE_SHAPE) == audited.SILERO_STATE_SHAPE
        except Exception:
            raise
        finally:
            pass

    def test_onnx_host_rejects_a_non_model(self, tmp_path: Path) -> None:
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

    def test_src_imports_without_onnxruntime_or_torch(self) -> None:
        """C8 / D7: no module of src reaches for them on import (CI has neither).

        A fresh process imports every module and notes each look-up of the two packages, so a
        guarded or indirect import counts too.
        """
        try:
            root = Path(__file__).resolve().parents[2]
            code = (
                "import importlib, pkgutil, sys\n"
                "asked = []\n"
                "class Blocker:\n"
                "    def find_spec(self, name, path=None, target=None):\n"
                "        if name.partition('.')[0] in ('onnxruntime', 'torch'):\n"
                "            asked.append(name)\n"
                "            raise ImportError(name)\n"
                "sys.meta_path.insert(0, Blocker())\n"
                "import src\n"
                "for found in pkgutil.walk_packages(src.__path__, 'src.'):\n"
                "    importlib.import_module(found.name)\n"
                "sys.exit(f'imported on load: {asked}' if asked else 0)\n"
            )
            done = subprocess.run(
                [sys.executable, "-c", code],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            assert done.returncode == 0, done.stderr
        except Exception:
            raise
        finally:
            pass
