"""Parsed CLI request descriptor."""

from pathlib import Path

from src.dsp_cli.enums import BitDepth


class CliRequest:
    """Parsed, validated description of one offline run."""

    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        params_path: Path | None,
        reference_path: Path | None,
        block: int,
        bit_depth: BitDepth,
        report_path: Path | None,
        overwrite: bool,
        verbose: bool = False,
    ) -> None:
        """Initialize validated CLI request attributes."""
        try:
            self.m_input_path: Path = input_path
            self.m_output_path: Path = output_path
            self.m_params_path: Path | None = params_path
            self.m_reference_path: Path | None = reference_path
            self.m_block: int = block
            self.m_bit_depth: BitDepth = bit_depth
            self.m_report_path: Path | None = report_path
            self.m_overwrite: bool = overwrite
            self.m_verbose: bool = verbose
        except Exception as exc:
            raise ValueError("Failed to initialize CliRequest") from exc
        finally:
            pass

