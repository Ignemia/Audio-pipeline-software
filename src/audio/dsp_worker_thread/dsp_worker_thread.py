"""The thread that processes the blocks and applies queued commands between them."""

import threading
import time

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.dsp_error_tracker import DspErrorTracker
from src.audio.engine_block_processor import EngineBlockProcessor
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import DspLog, ServiceResult
from src.dsp_graph import AudioPipelineService
from src.win32 import AudioThreadPriority


class DspWorkerThread:
    """Starts, stops and gives up the DSP worker, of which there is never more than one.

    The engine calls m_start, m_request_stop and m_retire under its lifecycle lock.
    """

    def __init__(
        self,
        executor: WorkerCommandExecutor,
        pipeline: AudioPipelineService,
        processor: EngineBlockProcessor,
        errors: DspErrorTracker,
    ) -> None:
        """Bind the command queue, the nodes with threads of their own and the block work."""
        try:
            self.__m_executor: WorkerCommandExecutor = executor
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_processor: EngineBlockProcessor = processor
            self.__m_errors: DspErrorTracker = errors
            self.__m_thread: threading.Thread | None = None
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_blocks_processed: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DspWorkerThread: {exc}") from exc
        finally:
            pass

    def m_get_thread(self) -> threading.Thread | None:
        """Return the worker, also one that is stuck; None once it was retired."""
        try:
            return self.__m_thread
        except Exception:
            return None
        finally:
            pass

    def m_get_blocks_processed(self) -> int:
        """Return the number of processed blocks since the app started."""
        try:
            return self.__m_blocks_processed
        except Exception:
            return 0
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while a worker still exists and may be mid-block."""
        try:
            return self.__m_thread is not None and self.__m_thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Hand the filters to a new worker and start it; raises when that is impossible.

        Only while m_is_alive is False. After a failure m_retire cleans up.
        """
        try:
            self.__m_thread = None
            self.__m_stop_event.clear()
            worker = threading.Thread(
                target=self.__m_run_at_audio_priority,
                name=AudioEngineConstants.WORKER_THREAD_NAME,
                daemon=True,
            )
            self.__m_thread = worker
            if not self.__m_executor.m_attach_worker(worker):
                raise RuntimeError(AudioEngineConstants.MSG_WORKER_NOT_ATTACHED)
            self.__m_pipeline.m_start_async_workers()
            worker.start()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_request_stop(self) -> bool:
        """Tell the worker to end after its block, without waiting."""
        try:
            self.__m_stop_event.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_retire(self) -> bool:
        """Join the stopping worker, detach it and stop node workers; False if it is stuck.

        A stuck worker stays attached, so node state keeps a single writer: it detaches
        itself (and drains the queue) when its block finishes. The node workers' stop is
        queued for that moment, so a held push-to-talk key is released without a retry.
        """
        try:
            worker = self.__m_thread
            if worker is not None and worker.is_alive():
                worker.join(timeout=AudioEngineConstants.STOP_JOIN_TIMEOUT_S)
            if self.m_is_alive():
                self.__m_executor.m_post(
                    lambda: ServiceResult.s_Ok(self.__m_pipeline.m_stop_async_workers())
                )
                return False
            if worker is not None:
                self.__m_executor.m_detach_worker(worker)
            self.__m_executor.m_run_exclusive(self.__m_pipeline.m_stop_async_workers)
            self.__m_thread = None
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed retiring DSP worker: {exc}") from exc
        finally:
            pass

    def __m_run_at_audio_priority(self) -> int:
        """Run the loop in Windows' "Pro Audio" class, so that a game cannot starve it.

        The thread works on at normal priority when Windows refuses, and on other systems.
        """
        priority: AudioThreadPriority | None = None
        try:
            priority = AudioThreadPriority()
            raised = priority.m_raise()
            if raised.m_is_err():
                RuntimeLog.s_Warning(raised.m_get_message(), RuntimeEventCategory.ENGINE)
            return self.__m_dsp_worker_loop()
        except Exception:
            return 0
        finally:
            if priority is not None:
                priority.m_restore()

    def __m_dsp_worker_loop(self) -> int:
        """Apply queued node commands between blocks, then pull and process mic blocks."""
        try:
            this_worker = threading.current_thread()
            DspLog.s_MarkRealtimeThread()
            while (
                not self.__m_stop_event.is_set()
                and self.__m_executor.m_is_attached_worker(this_worker)
            ):
                self.__m_executor.m_drain()
                if not self.__m_processor.m_has_block():
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
                    continue
                try:
                    self.__m_processor.m_process_block()
                    self.__m_blocks_processed += 1
                    self.__m_errors.m_note_good_block()
                except Exception as exc:
                    self.__m_errors.m_record(exc)
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
            return self.__m_blocks_processed
        except Exception as exc:
            self.__m_errors.m_record(exc)  # the probe logs it: this thread writes no log
            return self.__m_blocks_processed
        finally:
            DspLog.s_UnmarkRealtimeThread()
            self.__m_executor.m_detach_worker(threading.current_thread())
