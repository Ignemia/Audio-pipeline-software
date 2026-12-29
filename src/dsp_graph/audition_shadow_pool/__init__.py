"""Node copies with their own state, so auditioning leaves the master untouched."""

from .audition_shadow_pool import AuditionShadowPool

__all__ = ["AuditionShadowPool"]

