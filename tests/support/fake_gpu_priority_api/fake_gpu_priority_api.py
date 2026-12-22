"""Windows GPU scheduling calls, replaced by a dictionary."""


class FakeGpuPriorityApi:
    """Same two calls as D3DKMTSet/GetProcessSchedulingPriorityClass; 0 means success."""

    ACCESS_DENIED: int = -1073741790
    NORMAL: int = 2

    def __init__(self, refuse: bool = False, ignore: bool = False) -> None:
        """refuse = Windows returns an error; ignore = it reports success and changes nothing."""
        try:
            self.m_refuse: bool = refuse
            self.m_ignore: bool = ignore
            self.m_levels: dict[int, int] = {}
            self.m_requested: list[int] = []
        except Exception:
            raise
        finally:
            pass

    def m_set(self, handle: int, level: int) -> int:
        """Store the level."""
        try:
            self.m_requested.append(level)
            if self.m_refuse:
                return self.ACCESS_DENIED
            if not self.m_ignore:
                self.m_levels[handle] = level
            return 0
        except Exception:
            raise
        finally:
            pass

    def m_get(self, handle: int) -> int:
        """Return the stored level."""
        try:
            return self.m_levels.get(handle, self.NORMAL)
        except Exception:
            raise
        finally:
            pass
