"""Meter values of one processed compressor block."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CompressorBlockReading:
    """Levels and gains of one block; reduction and lift are positive amounts in dB."""

    m_input_dbfs: float
    m_output_dbfs: float
    m_max_gain_reduction_db: float
    m_max_upward_db: float
    m_makeup_db: float
    m_total_gain_db: float
    m_momentary_lufs: float
