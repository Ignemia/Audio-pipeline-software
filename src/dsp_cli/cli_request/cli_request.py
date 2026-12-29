"""Parsed CLI request descriptor."""

from dataclasses import dataclass
from pathlib import Path

from src.dsp_cli.enums import BitDepth


@dataclass(frozen=True)
class CliRequest:
    """Parsed, validated description of one offline run."""

    m_input_path: Path
    m_output_path: Path
    m_params_path: Path | None
    m_reference_path: Path | None
    m_block: int
    m_bit_depth: BitDepth
    m_report_path: Path | None
    m_verbose: bool = False
