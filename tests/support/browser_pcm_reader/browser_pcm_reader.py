"""Reads the monitor sound the way the browser page gets it: chunk by chunk."""

import numpy as np

from src.audio import BrowserAudioStreamService


class BrowserPcmReader:
    """Takes what a stream holds, as samples."""

    @staticmethod
    def s_ReadQueued(stream: BrowserAudioStreamService) -> np.ndarray:
        """Return the sound of all whole chunks that are queued, stale sound left out."""
        try:
            chunks: list[bytes] = []
            while stream.m_drop_stale_and_check_chunk():
                chunks.append(stream.m_read_pcm_chunk())
            return np.frombuffer(b"".join(chunks), dtype="<f4")
        except Exception:
            raise
        finally:
            pass
