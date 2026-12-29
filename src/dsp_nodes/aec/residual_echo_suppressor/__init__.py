"""Suppression of the echo that the adaptive filter leaves over."""

from src.dsp_nodes.aec.residual_echo_suppressor.residual_echo_suppressor import (
    ResidualEchoSuppressor,
)

__all__ = ["ResidualEchoSuppressor"]
