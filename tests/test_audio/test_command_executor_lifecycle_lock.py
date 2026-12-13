"""Inline commands are serialized with engine lifecycle mutations (M12 review item 3)."""

import threading

from src.audio import WorkerCommandExecutor
from src.dsp_core import ServiceResult
from tests.support.review_fix_constants import ReviewFixConstants as C


class TestCommandExecutorLifecycleLock:
    """With no worker attached, node state still has exactly one writer."""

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

    def test_attach_waits_for_in_flight_inline_command(self) -> None:
        """Verify m_attach_worker cannot hand ownership over mid inline command."""
        try:
            executor = WorkerCommandExecutor()
            started, release = threading.Event(), threading.Event()
            results: list[bool] = []
            inline = self.c_StartBlockingInline(executor, started, release, results)
            worker = threading.Thread(target=release.wait, daemon=True)
            attacher = threading.Thread(
                target=executor.m_attach_worker, args=(worker,), daemon=True
            )
            attacher.start()
            attacher.join(C.BLOCKED_WAIT_S)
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

    def test_run_exclusive_waits_for_in_flight_inline_command(self) -> None:
        """Verify a lifecycle reallocation never overlaps an inline node mutation."""
        try:
            executor = WorkerCommandExecutor()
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
            lifecycle.join(C.BLOCKED_WAIT_S)
            assert lifecycle.is_alive() and order == []
            release.set()
            lifecycle.join(C.RELEASE_WAIT_S)
            inline.join(C.RELEASE_WAIT_S)
            assert order == ["realloc"] and results == [True]
        except Exception:
            raise
        finally:
            pass
