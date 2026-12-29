"""Unit tests for RuntimeLogTailReader (backward reading, category filter, time window)."""

from pathlib import Path

import pytest

from src.diagnostics import RuntimeEventCategory, RuntimeLogTailReader


class TestRuntimeLogTailReader:
    """Tail by entry count, keep stacks whole, filter by category, window by time."""

    @staticmethod
    def c_Entries(count: int) -> str:
        """Build count log entries; every third one has a two-line stack."""
        try:
            out = []
            for i in range(count):
                cat = "NODE" if i % 2 == 0 else "API"
                out.append(
                    f"2026-12-10 12:00:{i % 60:02d}.000+0100 INFO     [t] {cat} m:1 f - entry {i}\n"
                )
                if i % 3 == 0:
                    out.append('      File "a.py", line 1, in f\n        x = 1\n')
            return "".join(out)
        except Exception:
            return ""
        finally:
            pass

    def test_tail_returns_last_entries_with_stacks(self, tmp_path: Path) -> None:
        """The last N entries are returned in order and multi-line stacks stay attached."""
        try:
            path = tmp_path / "run.log"
            path.write_text(self.c_Entries(400), encoding="utf-8")
            res = RuntimeLogTailReader.s_ReadTail(path, 5)
            assert res.m_is_ok()
            entries = res.m_get_data()
            assert entries is not None and len(entries) == 5
            last = entries[-1]
            assert last.startswith("2026-12-10 12:00:39.000+0100") and "entry 399" in last
            assert "entry 399" in entries[-1]
            stacked = [e for e in entries if "entry 396" in e]
            assert stacked and 'File "a.py"' in stacked[0]
        except Exception:
            raise
        finally:
            pass

    def test_category_filter_and_missing_file(self, tmp_path: Path) -> None:
        """Category filter keeps only matching entries; a missing file is an ERROR result."""
        try:
            path = tmp_path / "run.log"
            path.write_text(self.c_Entries(40), encoding="utf-8")
            res = RuntimeLogTailReader.s_ReadTail(path, 100, RuntimeEventCategory.API)
            entries = res.m_get_data()
            assert entries is not None and len(entries) == 20
            assert all(" API " in e.split("\n")[0] for e in entries)
            assert RuntimeLogTailReader.s_ReadTail(tmp_path / "none.log", 5).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_scan_limit_counts_skipped_entries(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A category that does not occur must not make the reader walk past its scan limit."""
        try:
            monkeypatch.setattr(RuntimeLogTailReader, "SCAN_MAX_ENTRIES", 2)
            log = tmp_path / "run-x.log"
            stamp = "2026-12-10 12:00:00.000+0000 INFO     [t]"
            log.write_text(
                f"{stamp} PROBE m:1 f - old\n{stamp} API m:1 f - a\n{stamp} API m:1 f - b\n",
                encoding="utf-8",
            )
            res = RuntimeLogTailReader.s_ReadTail(log, 5, RuntimeEventCategory.PROBE)
            assert res.m_is_ok()
            assert res.m_get_data() == []
        except Exception:
            raise
        finally:
            pass

    def test_window_selects_by_timestamp(self, tmp_path: Path) -> None:
        """s_ReadWindow returns only entries whose timestamp lies inside the window."""
        try:
            path = tmp_path / "run.log"
            path.write_text(self.c_Entries(30), encoding="utf-8")
            start = RuntimeLogTailReader.c_ParseTimestampNs("2026-12-10 12:00:10.000+0100")
            end = RuntimeLogTailReader.c_ParseTimestampNs("2026-12-10 12:00:14.999+0100")
            res = RuntimeLogTailReader.s_ReadWindow(path, start, end, 100)
            entries = res.m_get_data()
            assert entries is not None
            assert [e.split("\n")[0].split(" - ")[1] for e in entries] == [
                f"entry {i}" for i in range(10, 15)
            ]
        except Exception:
            raise
        finally:
            pass

    def test_lines_cut_at_a_block_border_stay_whole(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Read in blocks of 100 bytes, every entry comes back exactly as it was written."""
        try:
            monkeypatch.setattr(RuntimeLogTailReader, "BLOCK_BYTES", 100)
            text = self.c_Entries(40).replace("entry 7\n", "entry 7 " + "ä€" * 120 + "\n")
            path = tmp_path / "run.log"
            path.write_bytes(text.encode("utf-8"))
            entries = RuntimeLogTailReader.s_ReadTail(path, 100).m_get_data()
            assert entries is not None and len(entries) == 40
            assert "".join(entry + "\n" for entry in entries) == text
        except Exception:
            raise
        finally:
            pass

    def test_rotated_parts_are_read_for_tail_and_window(self, tmp_path: Path) -> None:
        """Entries that moved to run.log.1 are still found, in their order."""
        try:
            path = tmp_path / "run.log"
            older = self.c_Entries(30)
            newer = older[older.index("2026-12-10 12:00:20") :]
            (tmp_path / "run.log.1").write_bytes(older[: -len(newer)].encode("utf-8"))
            path.write_bytes(newer.encode("utf-8"))
            tail = RuntimeLogTailReader.s_ReadTail(path, 15).m_get_data()
            assert tail is not None
            assert [e.split("\n")[0].split(" - ")[1] for e in tail] == [
                f"entry {i}" for i in range(15, 30)
            ]
            start = RuntimeLogTailReader.c_ParseTimestampNs("2026-12-10 12:00:18.000+0100")
            end = RuntimeLogTailReader.c_ParseTimestampNs("2026-12-10 12:00:21.999+0100")
            window = RuntimeLogTailReader.s_ReadWindow(path, start, end, 100).m_get_data()
            assert window is not None
            assert [e.split("\n")[0].split(" - ")[1] for e in window] == [
                f"entry {i}" for i in range(18, 22)
            ]
        except Exception:
            raise
        finally:
            pass
