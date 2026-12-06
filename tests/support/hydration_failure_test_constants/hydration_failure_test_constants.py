"""HTTP codes, timings, and stub messages for settings hydration failure tests."""


class HydrationFailureTestConstants:
    """HTTP codes, timings, and stub messages used by the hydration failure tests."""

    HTTP_OK: int = 200
    HTTP_INTERNAL_ERROR: int = 500
    SHORT_TIMEOUT_S: float = 0.05
    STUB_FAILURE: str = "stub executor refused the command"
    BLOCKER_JOIN_S: float = 2.0
    MIN_HYDRATION_TIMEOUT_MULTIPLE: float = 4.0
