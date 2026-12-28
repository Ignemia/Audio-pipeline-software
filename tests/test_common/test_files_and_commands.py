"""Atomic files, fingerprints, checked downloads and the command line of the tools."""

import hashlib
import os
import sys
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from src.common import (
    AtomicFileWriter,
    FileDigest,
    FileDigestCache,
    ServiceActionCli,
    VerifiedFileFetcher,
    VisibleCommandRunner,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetLocator

PAYLOAD = b"one file\r\n"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


class TestFilesAndCommands:
    """No network and no real installer."""

    def test_digest_of_file_and_bytes(self, tmp_path: Path) -> None:
        """Both agree; a missing file gives nothing."""
        try:
            path = tmp_path / "a.bin"
            path.write_bytes(PAYLOAD)
            assert FileDigest.s_OfFile(str(path)) == FileDigest.s_OfBytes(PAYLOAD) == DIGEST.upper()
            assert FileDigest.s_OfFile(str(tmp_path / "missing")) == ""
        except Exception:
            raise
        finally:
            pass

    def test_cache_hashes_an_unchanged_file_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every locator shares the answer; a changed file is read again."""
        try:
            path = tmp_path / "model.bin"
            path.write_bytes(PAYLOAD)
            read = Mock(side_effect=["ONE", "TWO"])
            monkeypatch.setattr(FileDigest, "s_OfFile", read)
            found = [ModelAssetLocator().m_get_sha256(str(path)) for _ in range(2)]
            assert found == ["ONE", "ONE"] and read.call_count == 1
            path.write_bytes(PAYLOAD + b"more")
            assert FileDigestCache.s_OfFile(str(path)) == "TWO"
        except Exception:
            raise
        finally:
            pass

    def test_atomic_write_replaces_or_keeps(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failed replacement leaves the old content and no leftover file."""
        try:
            path = tmp_path / "new" / "a.bin"
            assert AtomicFileWriter.s_Write(path, b"old")
            attempts: list[int] = []
            real = os.replace

            def _busy(source: Any, target: Any) -> None:
                """Refuse every time but the last allowed one."""
                try:
                    attempts.append(1)
                    if len(attempts) < AtomicFileWriter.REPLACE_ATTEMPTS:
                        raise PermissionError("in use")
                    real(source, target)
                finally:
                    pass

            monkeypatch.setattr(os, "replace", _busy)
            assert AtomicFileWriter.s_Write(path, PAYLOAD)
            assert path.read_bytes() == PAYLOAD
            assert len(attempts) == AtomicFileWriter.REPLACE_ATTEMPTS
            monkeypatch.setattr(os, "replace", self.c_Refuse)
            with pytest.raises(PermissionError):
                AtomicFileWriter.s_Write(path, b"never")
            assert path.read_bytes() == PAYLOAD
            assert [item.name for item in path.parent.iterdir()] == ["a.bin"]
        except Exception:
            raise
        finally:
            pass

    def test_atomic_write_leaves_no_file_when_interrupted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A write stopped by something else than an OSError cleans up and passes it on."""
        try:
            path = tmp_path / "a.bin"
            path.write_bytes(PAYLOAD)
            monkeypatch.setattr(os, "fsync", Mock(side_effect=MemoryError("too large")))
            with pytest.raises(MemoryError):
                AtomicFileWriter.s_Write(path, b"never")
            assert path.read_bytes() == PAYLOAD
            assert [item.name for item in tmp_path.iterdir()] == ["a.bin"]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Refuse(source: Any, target: Any) -> bool:
        """Stand in for os.replace on a locked file."""
        try:
            raise PermissionError(f"{source} -> {target}")
        except PermissionError:
            raise
        finally:
            pass

    def test_fetch_checks_the_pin(self, tmp_path: Path) -> None:
        """Only the pinned content is saved; an empty pin accepts anything."""
        try:
            fetcher = VerifiedFileFetcher(lambda _url: PAYLOAD)
            good = tmp_path / "good.bin"
            assert fetcher.m_fetch("x", DIGEST, good).m_get_data() == str(good)
            assert good.read_bytes() == PAYLOAD
            bad = fetcher.m_fetch("x", "00", tmp_path / "bad.bin")
            assert bad.m_is_err() and VerifiedFileFetcher.MSG_HASH in bad.m_get_message()
            assert fetcher.m_fetch("x", "", tmp_path / "licence").m_is_ok()
            assert not (tmp_path / "bad.bin").exists()
        except Exception:
            raise
        finally:
            pass

    def test_action_cli(self, capsys: pytest.CaptureFixture[str]) -> None:
        """One known action runs; anything else shows the usage; a crash is a failure."""
        try:
            actions = {
                "good": lambda: ServiceResult.s_Ok(True, "done"),
                "bad": lambda: ServiceResult.s_Err("broken", StatusCode.ERROR, False),
            }
            assert ServiceActionCli.s_Main(["good"], "tool", actions) == 0
            assert ServiceActionCli.s_Main(["bad"], "tool", actions) == 1
            shown = capsys.readouterr()
            assert "done" in shown.out and "broken" in shown.out
            for argv in ([], ["other"], ["good", "bad"]):
                assert ServiceActionCli.s_Main(argv, "tool", actions) == 1
            assert "usage: tool good | bad" in capsys.readouterr().err
            crashing = {"crash": Mock(side_effect=RuntimeError("boom"))}
            assert ServiceActionCli.s_Main(["crash"], "tool", crashing) == 1
            assert "tool failed: boom" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass

    def test_command_runner(self) -> None:
        """The exit code comes back; a missing program is an ordinary failure."""
        try:
            assert VisibleCommandRunner.s_Run([sys.executable, "-c", "raise SystemExit(3)"]) == 3
            assert VisibleCommandRunner.s_Run(["ra-no-such-program"]) == 1
        except Exception:
            raise
        finally:
            pass
