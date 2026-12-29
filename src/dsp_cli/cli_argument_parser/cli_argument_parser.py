"""Defines CLI flags and converts argv into a validated CliRequest."""

import argparse
from pathlib import Path

from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.cli_request import CliRequest
from src.dsp_cli.enums import BitDepth, CliExitCode
from src.dsp_core import ServiceResult, StatusCode


class CliArgumentParser:
    """Defines CLI flags and converts argv into a validated CliRequest."""

    @staticmethod
    def c_Build(prog: str) -> argparse.ArgumentParser:
        """Build argument parser with CLI flags."""
        try:
            parser = argparse.ArgumentParser(prog=prog, description=CliConstants.PROG_DESCRIPTION)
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
        """Return the request, or ok without one after a help request.

        argparse prints the help and its own errors (with the usage line), so a failure of its
        parsing carries no message.
        """
        try:
            parser = CliArgumentParser.c_Build(prog)
            try:
                arguments = parser.parse_args(argv)
            except SystemExit as exc:
                if exc.code == CliExitCode.OK:
                    return ServiceResult.s_Ok(None)
                return ServiceResult.s_Err("", code=StatusCode.INVALID_PARAMETER)
            return CliArgumentParser.c_Validate(arguments)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Validate(arguments: argparse.Namespace) -> ServiceResult[CliRequest | None]:
        """Validate parsed arguments into CliRequest."""
        try:
            input_path = Path(arguments.input)
            output_path = Path(arguments.output)
            if not input_path.is_file():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_INPUT_MISSING}: {input_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if output_path.exists() and not arguments.overwrite:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_OUTPUT_EXISTS}: {output_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not output_path.resolve().parent.is_dir():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_OUTPUT_DIR_MISSING}: {output_path.parent}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            ref_path = Path(arguments.reference) if arguments.reference else None
            if ref_path is not None and not ref_path.is_file():
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_REFERENCE_MISSING}: {ref_path}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            if not CliConstants.MIN_BLOCK <= arguments.block <= CliConstants.MAX_BLOCK:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_BLOCK_RANGE} "
                    f"[{CliConstants.MIN_BLOCK}, {CliConstants.MAX_BLOCK}]",
                    code=StatusCode.INVALID_PARAMETER,
                )
            try:
                depth = BitDepth(arguments.bit_depth)
            except ValueError:
                return ServiceResult.s_Err(
                    CliConstants.MSG_BIT_DEPTH, code=StatusCode.INVALID_PARAMETER
                )
            params_path = Path(arguments.params) if arguments.params else None
            report_path = Path(arguments.report) if arguments.report else None
            if report_path is not None:
                checked = CliArgumentParser.c_ValidateReport(
                    report_path,
                    (input_path, output_path, params_path, ref_path),
                    arguments.overwrite,
                )
                if checked.m_is_err():
                    return checked.m_as_error()
            request = CliRequest(
                m_input_path=input_path,
                m_output_path=output_path,
                m_params_path=params_path,
                m_reference_path=ref_path,
                m_block=arguments.block,
                m_bit_depth=depth,
                m_report_path=report_path,
                m_verbose=bool(arguments.verbose),
            )
            return ServiceResult.s_Ok(request)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_ValidateReport(
        report_path: Path, run_paths: tuple[Path | None, ...], overwrite: bool
    ) -> ServiceResult[bool]:
        """Refuse a report that would replace a file of this run, or that cannot be written."""
        try:
            resolved = report_path.resolve()
            if any(path is not None and path.resolve() == resolved for path in run_paths):
                problem = CliConstants.MSG_REPORT_CLASH
            elif report_path.exists() and not overwrite:
                problem = CliConstants.MSG_OUTPUT_EXISTS
            elif not resolved.parent.is_dir():
                problem = CliConstants.MSG_OUTPUT_DIR_MISSING
            else:
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(
                f"{problem}: {report_path}", code=StatusCode.INVALID_PARAMETER, data=False
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass
