"""Inline commands are serialized with engine lifecycle mutations (M12 review item 3)."""

import threading
import time
from unittest.mock import Mock

import pytest

from src.audio import (
    DspErrorTracker,
    DspWorkerThread,
    EngineBlockProcessor,
    WorkerCommandExecutor,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService
from tests.support.review_fix_constants import ReviewFixConstants as C
from tests.support.wait_reporting_lock import WaitReportingLock


class TestCommandExecutorLifecycleLock:
    """With no worker attached, node state still has exactly one writer."""

    @staticmethod
    def c_WatchedExecutor(
        monkeypatch: pytest.MonkeyPatch,
    ) -> tuple[WorkerCommandExecutor, WaitReportingLock]:
        """An executor whose inline lock tells when a thread has to wait for it."""
        try:
            executor, lock = WorkerCommandExecutor(), WaitReportingLock()
            monkeypatch.setattr(executor, "_WorkerCommandExecutor__m_inline_lock", lock)
            return executor, lock
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_StartBlockingInline(
        executor: WorkerCommandExecutor,
        started: threading.Event,
        release: threading.Event,
        results: list[bool],
    ) -> threading.Thread:
        """Run an inline command on a helper thread that holds until ``release`` is set."""
        try:

            def command() -> ServiceResult[bool]:
                """Signal start, then block like a slow node reallocation."""
                try:
                    started.set()
                    return ServiceResult.s_Ok(release.wait(C.RELEASE_WAIT_S))
                except Exception:
                    raise
                finally:
                    pass

            def submit() -> None:
                """Submit the command through the inline path."""
                try:
                    results.append(executor.m_execute(command).m_is_ok())
                except Exception:
                    raise
                finally:
                    pass

            thread = threading.Thread(target=submit, daemon=True)
            thread.start()
            assert started.wait(C.RELEASE_WAIT_S)
            return thread
        except Exception:
            raise
        finally:
            pass

    def test_attach_waits_for_in_flight_inline_command(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify m_attach_worker cannot hand ownership over mid inline command."""
        try:
            executor, lock = self.c_WatchedExecutor(monkeypatch)
            started, release = threading.Event(), threading.Event()
            results: list[bool] = []
            inline = self.c_StartBlockingInline(executor, started, release, results)
            worker = threading.Thread(target=release.wait, daemon=True)
            attacher = threading.Thread(
                target=executor.m_attach_worker, args=(worker,), daemon=True
            )
            attacher.start()
            assert lock.m_waiting.wait(C.RELEASE_WAIT_S)
            assert attacher.is_alive() and not executor.m_is_attached()
            release.set()
            attacher.join(C.RELEASE_WAIT_S)
            inline.join(C.RELEASE_WAIT_S)
            assert not attacher.is_alive() and executor.m_is_attached()
            assert results == [True]
        except Exception:
            raise
        finally:
            pass

    def test_run_exclusive_waits_for_in_flight_inline_command(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify a lifecycle reallocation never overlaps an inline node mutation."""
        try:
            executor, lock = self.c_WatchedExecutor(monkeypatch)
            started, release = threading.Event(), threading.Event()
            results: list[bool] = []
            inline = self.c_StartBlockingInline(executor, started, release, results)
            order: list[str] = []
            lifecycle = threading.Thread(
                target=executor.m_run_exclusive,
                args=(lambda: order.append("realloc"),),
                daemon=True,
            )
            lifecycle.start()
            assert lock.m_waiting.wait(C.RELEASE_WAIT_S)
            assert lifecycle.is_alive() and order == []
            release.set()
            lifecycle.join(C.RELEASE_WAIT_S)
            inline.join(C.RELEASE_WAIT_S)
            assert order == ["realloc"] and results == [True]
        except Exception:
            raise
        finally:
            pass

    def test_detaching_worker_leaves_the_next_workers_queue_alone(self) -> None:
        """Verify a self-detach that waited for the lock does not drain for the new worker."""
        try:
            executor = WorkerCommandExecutor()
            go, ran_on = threading.Event(), []
            old = threading.Thread(
                target=lambda: (go.wait(C.RELEASE_WAIT_S), executor.m_detach_worker(old)),
                daemon=True,
            )
            new = threading.Thread(target=go.wait, daemon=True)
            executor.m_attach_worker(old)
            old.start()

            def command() -> ServiceResult[bool]:
                """Record the draining thread."""
                try:
                    ran_on.append(threading.current_thread())
                    return ServiceResult.s_Ok(True)
                except Exception:
                    raise
                finally:
                    pass

            submitter = threading.Thread(
                target=lambda: executor.m_execute(command, C.RELEASE_WAIT_S), daemon=True
            )

            def hand_over() -> bool:
                """Under the inline lock: let old detach, attach new, queue one command."""
                try:
                    go.set()
                    deadline = time.monotonic() + C.RELEASE_WAIT_S
                    while executor.m_is_attached() and time.monotonic() < deadline:
                        time.sleep(C.POLL_S)
                    executor.m_attach_worker(new)
                    submitter.start()
                    while executor.m_get_queue().empty() and time.monotonic() < deadline:
                        time.sleep(C.POLL_S)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            assert executor.m_run_exclusive(hand_over)
            old.join(C.RELEASE_WAIT_S)
            assert not old.is_alive() and ran_on == []
            assert executor.m_drain() == 1
            submitter.join(C.RELEASE_WAIT_S)
            assert ran_on == [threading.current_thread()]
        except Exception:
            raise
        finally:
            pass

    def test_retiring_a_worker_stops_node_workers_under_the_inline_lock(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify node worker shutdown never overlaps an in-flight inline command."""
        try:
            executor, lock = self.c_WatchedExecutor(monkeypatch)
            started, release = threading.Event(), threading.Event()
            results: list[bool] = []
            inline = self.c_StartBlockingInline(executor, started, release, results)
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            worker = DspWorkerThread(
                executor, pipeline, Mock(spec=EngineBlockProcessor), DspErrorTracker(pipeline)
            )
            retire = threading.Thread(target=worker.m_retire, daemon=True)
            retire.start()
            assert lock.m_waiting.wait(C.RELEASE_WAIT_S)
            assert retire.is_alive()
            release.set()
            retire.join(C.RELEASE_WAIT_S)
            inline.join(C.RELEASE_WAIT_S)
            assert not retire.is_alive() and results == [True]
        except Exception:
            raise
        finally:
            pass
