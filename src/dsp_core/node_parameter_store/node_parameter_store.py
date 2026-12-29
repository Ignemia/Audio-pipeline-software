"""Parameter values of one node and the version that tells its copies about a change."""


class NodeParameterStore:
    """Holds the values, counts the changes and joins the changes of a batch into one.

    AudioNode owns it. Each setter reports its change; while a batch is open only the end of
    the outermost one counts.
    """

    def __init__(self) -> None:
        """Start without values, at version 0 and outside a batch."""
        try:
            self.m_values: dict[str, object] = {}
            self.__m_version: int = 0
            self.__m_batch_depth: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize NodeParameterStore") from exc
        finally:
            pass

    def m_get_version(self) -> int:
        """Return the number of the last change."""
        try:
            return self.__m_version
        except Exception:
            return 0
        finally:
            pass

    def m_set_version(self, version: int) -> int:
        """Take the version of another store: this one now holds the same values."""
        try:
            self.__m_version = version
            return self.__m_version
        except Exception:
            return self.__m_version
        finally:
            pass

    def m_count_change(self) -> bool:
        """Count one change; False inside a batch, whose end counts for all of them."""
        try:
            if self.__m_batch_depth > 0:
                return False
            self.__m_version += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_begin_batch(self) -> bool:
        """Open a batch; True for the outermost one."""
        try:
            self.__m_batch_depth += 1
            return self.__m_batch_depth == 1
        except Exception:
            return False
        finally:
            pass

    def m_end_batch(self) -> bool:
        """Close a batch; True when it was the outermost one, whose change is now to be counted."""
        try:
            self.__m_batch_depth = max(0, self.__m_batch_depth - 1)
            return self.__m_batch_depth == 0
        except Exception:
            return False
        finally:
            pass

    def m_copy_values(self) -> dict[str, object]:
        """Return a shallow copy of all values."""
        try:
            return dict(self.m_values)
        except Exception:
            return {}
        finally:
            pass

    def m_prune_to(self, target: dict[str, object]) -> bool:
        """Remove the values that target does not have; True when there were some."""
        try:
            obsolete = [key for key in self.m_values if key not in target]
            for key in obsolete:
                self.m_values.pop(key, None)
            return bool(obsolete)
        except Exception:
            return False
        finally:
            pass

    def m_find_changes(self, target: dict[str, object]) -> dict[str, object]:
        """Return the values of target that are missing or different here."""
        try:
            return {
                key: value
                for key, value in target.items()
                if key not in self.m_values or self.m_values[key] != value
            }
        except Exception:
            return {}
        finally:
            pass
