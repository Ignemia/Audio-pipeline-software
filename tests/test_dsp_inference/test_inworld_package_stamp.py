"""The stamp of an Inworld install names its packages; older installs are not asked to redo it."""

import json
from pathlib import Path

import pytest

from src.common import FileDigest
from src.dsp_core import ServiceResult
from src.dsp_inference import InferenceConstants, InworldRuntimeLocator


class TestInworldPackageStamp:
    """A runtime folder with a stamp and weights that count as the pinned ones."""

    @staticmethod
    def c_Reason(runtime: Path, stamp: dict[str, str]) -> str:
        """Write the stamp and return why the install is not usable; "" when it is."""
        try:
            path = runtime / InferenceConstants.INWORLD_STAMP_FILE
            path.write_text(json.dumps(stamp), encoding="utf-8")
            report = InworldRuntimeLocator(str(runtime)).m_probe().m_get_data()
            assert report is not None
            return report.m_reason
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture
    def m_runtime(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """An installed environment; nothing is read from the real one."""
        try:
            locator = InworldRuntimeLocator(str(tmp_path))
            locator.m_python_path().parent.mkdir(parents=True)
            locator.m_python_path().write_bytes(b"")
            checked = ServiceResult.s_Ok(True, "")
            monkeypatch.setattr(InworldRuntimeLocator, "m_check_weights", lambda _: checked)
            return tmp_path
        except Exception:
            raise
        finally:
            pass

    def test_a_stamp_without_packages_lasts_until_a_pin_changes(
        self, m_runtime: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nobody downloads gigabytes again now; the next changed pin asks them to."""
        try:
            old = InworldRuntimeLocator.s_ExpectedStamp()
            old.pop("packages")
            baseline = InferenceConstants.INWORLD_UNRECORDED_PACKAGES
            monkeypatch.setattr(InworldRuntimeLocator, "s_PackageDigest", lambda: baseline)
            assert self.c_Reason(m_runtime, old) == ""
            changed = FileDigest.s_OfBytes(b"numpy==9")
            monkeypatch.setattr(InworldRuntimeLocator, "s_PackageDigest", lambda: changed)
            assert self.c_Reason(m_runtime, old) == InferenceConstants.MSG_INWORLD_OUTDATED
        except Exception:
            raise
        finally:
            pass

    def test_a_new_install_is_outdated_when_its_packages_changed(self, m_runtime: Path) -> None:
        """The stamp of the installer holds the pins of the lock file."""
        try:
            stamp = InworldRuntimeLocator.s_ExpectedStamp()
            assert stamp["packages"] and self.c_Reason(m_runtime, stamp) == ""
            stamp["packages"] = FileDigest.s_OfBytes(b"numpy==1")
            assert self.c_Reason(m_runtime, stamp) == InferenceConstants.MSG_INWORLD_OUTDATED
        except Exception:
            raise
        finally:
            pass
