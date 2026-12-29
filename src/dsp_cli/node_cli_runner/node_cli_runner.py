"""Orchestrates one offline node run: parse, load, read, render, write, report."""

import sys
from collections.abc import Callable
from typing import TextIO

from src.dsp_cli.cli_argument_parser import CliArgumentParser
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.cli_dsp_log_sink import CliDspLogSink
from src.dsp_cli.cli_report_writer import CliReportWriter
from src.dsp_cli.configured_node_factory import ConfiguredNodeFactory
from src.dsp_cli.enums import CliExitCode
from src.dsp_cli.node_settings import NodeSettings
from src.dsp_cli.node_settings_loader import NodeSettingsLoader
from src.dsp_cli.offline_block_renderer import OfflineBlockRenderer
from src.dsp_cli.wav_file_io import WavFileIo
from src.dsp_core import AudioNode, DspLog, SampleRateRange


class NodeCliRunner:
    """Entry point shared by every node package's directly runnable __init__.py."""

    @staticmethod
    def c_WriteLine(stream: TextIO, line: str) -> bool:
        """Write one line; characters the stream's encoding lacks become replacement marks.

        A redirected Windows console is cp1252, so a file name in the line must not fail the run.
        """
        try:
            encoding = stream.encoding or CliConstants.ENCODING
            stream.write(line.encode(encoding, errors="replace").decode(encoding) + "\n")
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Emit(prefix: str, message: str) -> bool:
        """Write one line to stderr."""
        try:
            return NodeCliRunner.c_WriteLine(sys.stderr, f"{prefix}{message}")
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Run(node_class: type, argv: list[str], param_keys: type) -> CliExitCode:
        """Run node_class offline according to argv and return the process exit code."""
        sink_installed = False
        try:
            probe: AudioNode = node_class()
            node_id = probe.m_get_node_id()
            parsed = CliArgumentParser.s_Parse(node_id, argv)
            if parsed.m_is_err():
                if parsed.m_get_message():  # empty: argparse has printed its error
                    NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, parsed.m_get_message())
                return CliExitCode.USAGE
            request = parsed.m_get_data()
            if request is None:  # help: already printed
                return CliExitCode.OK
            sink = CliDspLogSink(verbose=request.m_verbose)
            sink_installed = DspLog.s_InstallSink(sink)
            settings_res = NodeSettingsLoader.s_Load(request.m_params_path, node_id)
            settings = settings_res.m_get_data()
            if settings_res.m_is_err() or settings is None:
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, settings_res.m_get_message())
                return CliExitCode.SETTINGS
            keys_res = NodeSettingsLoader.s_ValidateKeys(settings, param_keys)
            if keys_res.m_is_err():
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, keys_res.m_get_message())
                return CliExitCode.SETTINGS
            clip_res = WavFileIo.s_Read(request.m_input_path)
            clip = clip_res.m_get_data()
            if clip_res.m_is_err() or clip is None:
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, clip_res.m_get_message())
                return CliExitCode.AUDIO_IO
            reference = None
            if request.m_reference_path is not None:
                ref_res = WavFileIo.s_Read(request.m_reference_path)
                if ref_res.m_is_err():
                    NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, ref_res.m_get_message())
                    return CliExitCode.AUDIO_IO
                reference = ref_res.m_get_data()
            validation = NodeCliRunner.c_ValidateSettings(node_class, clip.m_sample_rate, settings)
            if validation is not None:
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, validation)
                return CliExitCode.SETTINGS
            factory = ConfiguredNodeFactory(node_class, clip.m_sample_rate, settings)
            render_res = OfflineBlockRenderer.s_Render(
                factory, clip, reference, request.m_block
            )
            result = render_res.m_get_data()
            sink.m_drain_events()
            if render_res.m_is_err() or result is None:
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, render_res.m_get_message())
                rate_ok = SampleRateRange.s_Contains(clip.m_sample_rate)
                return CliExitCode.PROCESSING if rate_ok else CliExitCode.AUDIO_IO
            for warning in result.m_warnings:
                NodeCliRunner.c_Emit(CliConstants.WARNING_PREFIX, warning)
            write_res = WavFileIo.s_Write(
                request.m_output_path, result.m_clip, request.m_bit_depth
            )
            if write_res.m_is_err():
                NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, write_res.m_get_message())
                return CliExitCode.AUDIO_IO
            if request.m_report_path is not None:
                report_res = CliReportWriter.s_WriteJson(
                    request.m_report_path, node_id, clip, result, settings
                )
                if report_res.m_is_err():
                    NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, report_res.m_get_message())
                    return CliExitCode.AUDIO_IO
            summary = CliReportWriter.s_Summarize(node_id, clip, result, request.m_output_path)
            NodeCliRunner.c_WriteLine(sys.stdout, summary)
            return CliExitCode.OK
        except Exception as exc:
            NodeCliRunner.c_Emit(CliConstants.ERROR_PREFIX, str(exc))
            return CliExitCode.PROCESSING
        finally:
            if sink_installed:
                DspLog.s_InstallSink(None)

    @staticmethod
    def c_ValidateSettings(
        node_class: Callable[..., AudioNode],
        sample_rate: int,
        settings: NodeSettings,
    ) -> str | None:
        """Dry-run settings on a throwaway node; return None when valid."""
        try:
            if not SampleRateRange.s_Contains(sample_rate):
                return None
            res = NodeSettingsLoader.s_Apply(node_class(sample_rate=sample_rate), settings)
            return res.m_get_message() if res.m_is_err() else None
        except Exception as exc:
            return str(exc)
        finally:
            pass
