"""Reads and writes the committed golden-vector archive."""

from pathlib import Path
from typing import Any, cast

import numpy as np

from tests.golden.golden_constants import GoldenConstants
from tests.golden.golden_vector_suite import GoldenVectorSuite


class GoldenVectorStore:
    """Reads and writes the committed golden-vector archive."""

    @staticmethod
    def s_Path() -> Path:
        """Absolute path of the archive next to tests/golden/."""
        try:
            return Path(__file__).resolve().parents[1] / GoldenConstants.STORE_FILE
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Record() -> int:
        """Regenerate and overwrite the archive; return number of cases stored."""
        try:
            cases = cast(dict[str, Any], GoldenVectorSuite.s_AllCases())
            np.savez_compressed(GoldenVectorStore.s_Path(), **cases)
            return len(cases)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AppendMissing() -> tuple[int, int]:
        """Merge only cases the archive lacks, copying stored arrays through unchanged."""
        try:
            stored = GoldenVectorStore.s_Load()
            fresh = GoldenVectorSuite.s_AllCases()
            added = {key: array for key, array in fresh.items() if key not in stored}
            if added:
                merged: dict[str, Any] = dict(stored)
                merged.update(added)
                np.savez_compressed(GoldenVectorStore.s_Path(), **merged)
            return len(added), len(stored) + len(added)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Load() -> dict[str, np.ndarray]:
        """Load the archive into a plain dict."""
        try:
            with np.load(GoldenVectorStore.s_Path()) as data:
                return {key: data[key] for key in data.files}
        except Exception:
            raise
        finally:
            pass
