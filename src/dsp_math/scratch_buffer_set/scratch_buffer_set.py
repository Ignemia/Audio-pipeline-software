"""Named work arrays that are created once and grow together."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.scratch_buffer import ScratchBuffer


class ScratchBufferSet:
    """Every array attribute of a subclass belongs to the set and grows with it."""

    FILLS: ClassVar[Mapping[str, float]] = MappingProxyType({})  # new memory that is not zero

    def __init__(self, capacity: int) -> None:
        """Note the length the subclass allocates its arrays with."""
        try:
            self.__m_capacity: int = max(1, capacity)
        except Exception as exc:
            raise RuntimeError("Failed to initialize ScratchBufferSet") from exc
        finally:
            pass

    def m_get_capacity(self) -> int:
        """Return the block length every array of the set holds."""
        try:
            return self.__m_capacity
        except Exception:
            return 0
        finally:
            pass

    def m_ensure(self, sample_count: int) -> bool:
        """Grow all arrays of the set when sample_count exceeds the current length."""
        try:
            if sample_count <= self.__m_capacity:
                return True
            for name, array in list(vars(self).items()):
                if isinstance(array, np.ndarray):
                    fill = self.FILLS.get(name, DspConstants.ZERO)
                    setattr(self, name, ScratchBuffer.s_Ensure(array, sample_count, fill))
            self.__m_capacity = sample_count
            return True
        except Exception:
            return False
        finally:
            pass
