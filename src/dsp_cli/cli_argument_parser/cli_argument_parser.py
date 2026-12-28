"""Defines CLI flags and converts argv into a validated CliRequest."""

import argparse
from pathlib import Path

from src.dsp_cli.argparse_exit_error import ArgparseExitError
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.cli_request import CliRequest
from src.dsp_cli.enums import BitDepth
from src.dsp_cli.non_exiting_argument_parser import NonExitingArgumentParser
from src.dsp_core import ServiceResult, StatusCode


class CliArgumentParser:
    """Defines CLI flags and converts argv into a validated CliRequest."""

    @staticmethod
    def c_Build(prog: str) -> NonExitingArgumentParser:
        """Build argument parser with CLI flags."""
        try:
            parser = NonExitingArgumentParser(prog=prog, description=CliConstants.PROG_DESCRIPTION)
            parser.add_argument(
                *CliConstants.FLAG_INPUT, required=True, help=CliConstants.HELP_INPUT
            )
            parser.add_argument(
                *CliConstants.FLAG_OUTPUT, required=True, help=CliConstants.HELP_OUTPUT
            )
            parser.add_argument(
                *CliConstants.FLAG_PARAMS, default=None, help=CliConstants.HELP_PARAMS
            )
            parser.add_argument(
                *CliConstants.FLAG_REFERENCE, default=None, help=CliConstants.HELP_REFERENCE
            )
            parser.add_argument(
                CliConstants.FLAG_BLOCK,
                type=int,
                default=CliConstants.DEFAULT_BLOCK,
                help=CliConstants.HELP_BLOCK,
            )
            parser.add_argument(
                CliConstants.FLAG_BIT_DEPTH,
                default=CliConstants.DEFAULT_BIT_DEPTH,
                help=CliConstants.HELP_BIT_DEPTH,
            )
            parser.add_argument(
                CliConstants.FLAG_REPORT, default=None, help=CliConstants.HELP_REPORT
            )
            parser.add_argument(
                CliConstants.FLAG_OVERWRITE, action="store_true", help=CliConstants.HELP_OVERWRITE
            )
            parser.add_argument(
                CliConstants.FLAG_VERBOSE, action="store_true", help=CliConstants.HELP_VERBOSE
            )
            return parser
        except Exception as exc:
            raise RuntimeError("Failed to build CLI parser") from exc
        finally:
            pass

    @staticmethod
    def s_Parse(prog: str, argv: list[str]) -> ServiceResult[CliRequest | None]:
        """Return ServiceResult[CliRequest]; help requests give ok(None), argparse printed."""
        try:
            parser = CliArgumentParser.c_Build(prog)
            try:
                ns = parser.parse_args(argv)
            except ArgparseExitError as exc:
                if exc.m_status == 0:
                    return ServiceResult.s_Ok(None, "")  # argparse has already printed the help
                return ServiceResult.s_Err(exc.m_message, code=StatusCode.INVALID_PARAMETER)
            return CliArgumentParser.c_Validate(ns)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Validate(ns: argparse.Namespace) -> ServiceResult[CliRequest | None]:
        """Validate parsed arguments into CliRequest."""
        try:
            input_path = Path(ns.input)
            output_path = Path(ns.output)
            if not input_path.is_file():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_INPUT_MISSING}: {input_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if output_path.exists() and not ns.overwrite:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_OUTPUT_EXISTS}: {output_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not output_path.resolve().parent.is_dir():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_OUTPUT_DIR_MISSING}: {output_path.parent}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            ref_path = Path(ns.reference) if ns.reference else None
            if ref_path is not None and not ref_path.is_file():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_REFERENCE_MISSING}: {ref_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not CliConstants.MIN_BLOCK <= ns.block <= CliConstants.MAX_BLOCK:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_BLOCK_RANGE} "
                    f"[{CliConstants.MIN_BLOCK}, {CliConstants.MAX_BLOCK}]",
                    code=StatusCode.INVALID_PARAMETER,
                )
            try:
                depth = BitDepth(ns.bit_depth)
            except ValueError:
                return ServiceResult.s_Err(
                    CliConstants.MSG_BIT_DEPTH, code=StatusCode.INVALID_PARAMETER
                )
            request = CliRequest(
                input_path=input_path,
                output_path=output_path,
                params_path=Path(ns.params) if ns.params else None,
                reference_path=ref_path,
                block=ns.block,
                bit_depth=depth,
                report_path=Path(ns.report) if ns.report else None,
                overwrite=ns.overwrite,
                verbose=bool(ns.verbose),
            )
            return ServiceResult.s_Ok(request)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

