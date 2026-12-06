"""Stream factory allowing controlled device failure injection for rollback tests."""

from collections.abc import Callable

import numpy as np

from src.audio import IAudioStreamFactory, IManagedAudioStream
from src.dsp_core import ServiceResult, StatusCode
from tests.support.mock_managed_stream import MockManagedStream


class MockAudioStreamFactory(IAudioStreamFactory):
    """Stream factory allowing controlled device failure injection for rollback tests."""

    def __init__(self) -> None:
        """Initialize failure index set and stream tracking counters."""
        try:
            self.m_fail_device_indices: set[int] = set()
            self.m_last_stream: MockManagedStream | None = None
            self.m_open_count: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Open mock managed stream or return injected failure for configured indices."""
        try:
            _ = (sample_rate, block_size)
            self.m_open_count += 1
            if device_index is not None and device_index in self.m_fail_device_indices:
                return ServiceResult.s_Err(
                    f"Simulated mic open error for index {device_index}", StatusCode.ERROR
                )
            stream = MockManagedStream(callback)
            self.m_last_stream = stream
            return ServiceResult.s_Ok(stream, "Mock stream opened")
        except Exception:
            raise
        finally:
            pass
