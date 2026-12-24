"""The preview copies of one denoise node, built and started away from the audio thread."""

from collections.abc import Callable

from src.dsp_core import AudioNode, IAsyncWorkerNode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


class DenoisePreviewCopies:
    """The graph asks for a copy on the audio thread and keeps it for the whole session.

    So the copies exist before audio runs, and every audio start and stop reaches them here.
    """

    def __init__(self, build: Callable[[], AudioNode]) -> None:
        """build returns one new copy of the node; nothing is built yet."""
        try:
            self.__m_build: Callable[[], AudioNode] = build
            self.__m_copies: list[AudioNode] = []
            self.__m_taken: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoisePreviewCopies") from exc
        finally:
            pass

    def m_start(self, sample_rate: int) -> bool:
        """Audio starts: build the missing copies and put every copy on its threads."""
        try:
            while len(self.__m_copies) < DenoiseConstants.PREVIEW_COPIES:
                self.__m_copies.append(self.__m_build())
            for copy in self.__m_copies:
                if copy.m_get_sample_rate() != sample_rate:
                    copy.m_set_sample_rate(sample_rate)
                if isinstance(copy, IAsyncWorkerNode):
                    copy.m_start_async_worker()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Audio stops: join the threads of every copy and unload its model."""
        try:
            for copy in self.__m_copies:
                if isinstance(copy, IAsyncWorkerNode):
                    copy.m_stop_async_worker()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_take(self) -> AudioNode:
        """Return a copy nobody has yet; it is built here only when audio never started."""
        try:
            if self.__m_taken >= len(self.__m_copies):
                self.__m_copies.append(self.__m_build())
            copy = self.__m_copies[self.__m_taken]
            self.__m_taken += 1
            return copy
        except Exception as exc:
            raise RuntimeError(f"No denoise preview copy: {exc}") from exc
        finally:
            pass
