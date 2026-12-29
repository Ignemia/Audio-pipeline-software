"""A watcher that fails says so; it never looks like "nothing changed"."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.diagnostics import (
    DeadlineWatcher,
    DeviceFactsWatcher,
    IProbeWatcher,
    OutputSinkWatcher,
    ProcessLoadWatcher,
    RuntimeLog,
    TelemetryTraceRecorder,
)


class TestFailingWatchers:
    """Each reader raises; the probe gets the error, the trace logs it once."""

    def test_a_watcher_that_cannot_read_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The engine status probe reports what a watcher raises."""
        try:
            monkeypatch.setattr(RuntimeLog, "s_IsEnabled", lambda _severity: True)
            broken = MagicMock(side_effect=OSError("broken"))
            load = MagicMock()
            load.m_sample = broken
            source = MagicMock()
            source.m_get_latest = broken
            load_watcher = ProcessLoadWatcher(load)
            load_watcher.m_poll()  # the first poll only takes the baseline
            watchers: list[IProbeWatcher] = [
                OutputSinkWatcher(broken),
                DeviceFactsWatcher(broken),
                DeadlineWatcher(source),
                load_watcher,
            ]
            for watcher in watchers:
                with pytest.raises(RuntimeError, match="broken"):
                    watcher.m_poll()
        except Exception:
            raise
        finally:
            pass

    def test_the_trace_logs_why_it_stays_empty_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An empty trace has its reason in the log."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda text, *_a, **_k: logged.append(text) is None
            )
            source = MagicMock()
            source.m_get_latest.side_effect = OSError("broken")
            recorder = TelemetryTraceRecorder(source, tmp_path)

            assert not recorder.m_poll_once(1)
            assert not recorder.m_poll_once(2)

            assert logged == ["The telemetry trace could not record a packet"]
        except Exception:
            raise
        finally:
            pass
