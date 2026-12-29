"""Atomic files, fingerprints, checked downloads and the command line of the tools."""

import hashlib
import io
import itertools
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
from src.dsp_inference import ModelAssetLocator, ModelAssetSpec

PAYLOAD = b"one file\r\n"
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


class TestFilesAndCommands:
    """No network and no real installer."""

    def test_digest_of_file_and_bytes(self, tmp_path: Path) -> None:
        """Both agree; a missing file is an error."""
        try:
            path = tmp_path / "a.bin"
            path.write_bytes(PAYLOAD)
            read = FileDigest.s_OfFile(str(path))
            assert read.m_get_data() == FileDigest.s_OfBytes(PAYLOAD) == DIGEST.upper()
            assert FileDigest.s_OfFile(str(tmp_path / "missing")).m_is_err()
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
            read = Mock(side_effect=[ServiceResult.s_Ok("ONE"), ServiceResult.s_Ok("TWO")])
            monkeypatch.setattr(FileDigest, "s_OfFile", read)
            found = [ModelAssetLocator().m_get_sha256(str(path)).m_get_data() for _ in range(2)]
            assert found == ["ONE", "ONE"] and read.call_count == 1
            path.write_bytes(PAYLOAD + b"more")
            assert FileDigestCache.s_OfFile(str(path)).m_get_data() == "TWO"
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_model_is_not_called_a_wrong_one(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A locked file says that it cannot be read, and is read again afterwards."""
        try:
            path = tmp_path / "locked.bin"
            path.write_bytes(PAYLOAD)
            spec = ModelAssetSpec("x", "X", "locked.bin", "", DIGEST, len(PAYLOAD), "", "")
            with monkeypatch.context() as patch:
                patch.setattr("builtins.open", Mock(side_effect=PermissionError("in use")))
                refused = ModelAssetLocator().m_resolve(spec, str(path))
            assert refused.m_is_err() and FileDigest.MSG_UNREADABLE in refused.m_get_message()
            assert ModelAssetLocator().m_resolve(spec, str(path)).m_is_ok()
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

    @pytest.mark.skipif(sys.platform == "win32", reason="Windows has no permission bits")
    def test_atomic_write_keeps_the_usual_permissions(self, tmp_path: Path) -> None:
        """A new file is readable like any other one; a replaced file keeps its permissions."""
        try:
            plain = tmp_path / "plain.bin"
            plain.write_bytes(PAYLOAD)
            written = tmp_path / "written.bin"
            AtomicFileWriter.s_Write(written, PAYLOAD)
            assert written.stat().st_mode == plain.stat().st_mode
            written.chmod(0o640)
            AtomicFileWriter.s_Write(written, PAYLOAD)
            assert written.stat().st_mode & 0o777 == 0o640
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
        """Only pinned content is saved; a missing pin is an error, not a skipped check."""
        try:
            fetcher = VerifiedFileFetcher(lambda _url: PAYLOAD)
            good = tmp_path / "good.bin"
            assert fetcher.m_fetch("x", DIGEST, good).m_get_data() == str(good)
            assert good.read_bytes() == PAYLOAD
            bad = fetcher.m_fetch("x", "00", tmp_path / "bad.bin")
            assert bad.m_is_err() and VerifiedFileFetcher.MSG_HASH in bad.m_get_message()
            forgotten = fetcher.m_fetch("x", "", tmp_path / "forgotten.bin")
            assert forgotten.m_is_err()
            assert VerifiedFileFetcher.MSG_NO_PIN in forgotten.m_get_message()
            assert fetcher.m_fetch_unpinned("x", tmp_path / "licence").m_is_ok()
            assert (tmp_path / "licence").read_bytes() == PAYLOAD
            assert not (tmp_path / "bad.bin").exists()
            assert not (tmp_path / "forgotten.bin").exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_download_has_a_limit_in_size_and_time(self) -> None:
        """More than the known size, or a source that drips, ends the download."""
        try:
            read = VerifiedFileFetcher.s_ReadLimited
            assert read(io.BytesIO(PAYLOAD), len(PAYLOAD)) == PAYLOAD
            with pytest.raises(OSError, match="more than"):
                read(io.BytesIO(PAYLOAD), len(PAYLOAD) - 1)
            hours = itertools.count(0.0, 3600.0)
            with pytest.raises(OSError, match="not complete"):
                read(io.BytesIO(PAYLOAD), len(PAYLOAD), lambda: next(hours))
        except Exception:
            raise
        finally:
            pass

    def test_a_dripping_download_hears_the_cancel(self) -> None:
        """A server that sends byte after byte never fills a whole piece."""
        try:
            asked: list[bool] = []
            reply = Mock()
            reply.read1.return_value = b"x"  # what is there now
            reply.read.side_effect = AssertionError("waits for a full piece")

            def is_cancelled() -> bool:
                """The user presses Cancel after the third byte."""
                asked.append(True)
                return len(asked) > 3

            with pytest.raises(OSError, match=VerifiedFileFetcher.MSG_CANCELLED):
                VerifiedFileFetcher.s_ReadLimited(reply, 1000, is_cancelled=is_cancelled)
            assert len(asked) == 4
        except Exception:
            raise
        finally:
            pass

    def test_a_cancelled_download_is_not_saved(self, tmp_path: Path) -> None:
        """Between two pieces and after the last one, but before anything is written."""
        try:
            answers = iter([False, True])
            source = io.BytesIO(bytes(3 * VerifiedFileFetcher.CHUNK_BYTES))
            with pytest.raises(OSError, match=VerifiedFileFetcher.MSG_CANCELLED):
                VerifiedFileFetcher.s_ReadLimited(
                    source,
                    3 * VerifiedFileFetcher.CHUNK_BYTES,
                    is_cancelled=lambda: next(answers),
                )
            assert source.tell() == 2 * VerifiedFileFetcher.CHUNK_BYTES
            fetcher = VerifiedFileFetcher(lambda _url: PAYLOAD, lambda: True)
            for result in (
                fetcher.m_fetch("x", DIGEST, tmp_path / "model"),
                fetcher.m_fetch_unpinned("x", tmp_path / "licence"),
            ):
                assert VerifiedFileFetcher.MSG_CANCELLED in result.m_get_message()
            assert not list(tmp_path.iterdir())
        except Exception:
            raise
        finally:
            pass

    def test_only_old_leftovers_are_removed(self, tmp_path: Path) -> None:
        """A young one may belong to another process that is writing right now."""
        try:
            old, young, other = (
                tmp_path / name for name in (".writing-old", ".writing-young", "model.onnx")
            )
            for path in (old, young, other):
                path.write_bytes(b"x")
            for path in (old, other):
                os.utime(path, (1.0, 1.0))
            assert AtomicFileWriter.s_RemoveLeftovers(tmp_path) == 1
            assert not old.exists() and young.exists() and other.exists()
            assert AtomicFileWriter.s_RemoveLeftovers(tmp_path / "missing") == 0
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
