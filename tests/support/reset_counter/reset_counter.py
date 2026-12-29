"""Method call counter helper for verifying no-reset update paths."""


class ResetCounter:
    """Counts m_reset()/m_clear_parameters() and other wrapped calls on a node and its engines."""

    def __init__(self) -> None:
        """Initialize an empty recorded-call log."""
        try:
            self.m_calls: list[str] = []
        except Exception:
            raise
        finally:
            pass

    def m_wrap(self, target: object, label: str, attr: str) -> bool:
        """Wrap ``target.<attr>`` so each invocation appends ``label`` to ``m_calls``."""
        try:
            original = getattr(target, attr)

            def counted(*args: object, **kwargs: object) -> object:
                """Record invocation label before forwarding to the wrapped method."""
                try:
                    self.m_calls.append(label)
                    return original(*args, **kwargs)
                except Exception:
                    raise
                finally:
                    pass

            setattr(target, attr, counted)
            return True
        except Exception:
            raise
        finally:
            pass
