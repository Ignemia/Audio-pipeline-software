"""Orchestrates one offline node run: parse, load settings, read audio, render, write, report."""

import sys
from collections.abc import Callable

from src.dsp_cli.arguments import CliArgumentParser
from src.dsp_cli.constants import CliConstants, CliExitCode
from src.dsp_cli.models import NodeSettings
from src.dsp_cli.offline_block_renderer import OfflineBlockRenderer
from src.dsp_cli.report_writer import CliReportWriter
from src.dsp_cli.settings_loader import NodeSettingsLoader
from src.dsp_cli.wav_file_io import WavFileIo
from src.dsp_core import AudioNode, DspBaseConstants


class ConfiguredNodeFactory:
    """Callable that builds a fresh node at a sample rate and applies the loaded settings."""

    def __init__(
        self, node_class: Callable[..., AudioNode], sample_rate: int, settings: NodeSettings
    ) -> None:
        self._node_class: Callable[..., AudioNode] = node_class
        self.m_sample_rate: int = sample_rate
        self._settings: NodeSettings = settings

    def __call__(self) -> AudioNode:
        node = self._node_class(sample_rate=self.m_sample_rate)
        NodeSettingsLoader.apply(node, self._settings)
        return node


class NodeCliRunner:
    """Entry point shared by every node package's directly runnable __init__.py."""

    @classmethod
    def _emit(cls, prefix: str, message: str) -> bool:
        """Write one line to stderr."""
        sys.stderr.write(f"{prefix}{message}\n")
        return True

    @classmethod
    def run(cls, node_class: type, argv: list, param_keys: type) -> int:
        """Run node_class offline according to argv and return a process exit code."""
        probe: AudioNode = node_class()
        node_id = probe.m_get_node_id()
        parsed = CliArgumentParser.parse(node_id, argv)
        if parsed.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, parsed.m_get_message())
            return CliExitCode.USAGE.value
        request = parsed.m_get_data()
        if request is None:
            sys.stdout.write(parsed.m_get_message())
            return CliExitCode.OK.value

        settings_res = NodeSettingsLoader.load(request.params_path, node_id)
        if settings_res.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, settings_res.m_get_message())
            return CliExitCode.SETTINGS.value
        settings = settings_res.m_get_data()
        if settings is None:
            cls._emit(CliConstants.ERROR_PREFIX, settings_res.m_get_message())
            return CliExitCode.SETTINGS.value
        keys_res = NodeSettingsLoader.validate_keys(settings, param_keys)
        if keys_res.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, keys_res.m_get_message())
            return CliExitCode.SETTINGS.value

        clip_res = WavFileIo.read(request.input_path)
        if clip_res.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, clip_res.m_get_message())
            return CliExitCode.AUDIO_IO.value
        clip = clip_res.m_get_data()
        if clip is None:
            cls._emit(CliConstants.ERROR_PREFIX, clip_res.m_get_message())
            return CliExitCode.AUDIO_IO.value
        reference = None
        if request.reference_path is not None:
            ref_res = WavFileIo.read(request.reference_path)
            if ref_res.m_is_err():
                cls._emit(CliConstants.ERROR_PREFIX, ref_res.m_get_message())
                return CliExitCode.AUDIO_IO.value
            reference = ref_res.m_get_data()

        validation = cls._validate_settings(node_class, clip.sample_rate, settings)
        if validation is not None:
            cls._emit(CliConstants.ERROR_PREFIX, validation)
            return CliExitCode.SETTINGS.value

        factory = ConfiguredNodeFactory(node_class, clip.sample_rate, settings)
        render_res = OfflineBlockRenderer.render(factory, clip, reference, request.block)
        if render_res.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, render_res.m_get_message())
            rate_ok = (
                DspBaseConstants.MIN_SAMPLE_RATE
                <= clip.sample_rate
                <= DspBaseConstants.MAX_SAMPLE_RATE
            )
            return CliExitCode.PROCESSING.value if rate_ok else CliExitCode.AUDIO_IO.value
        result = render_res.m_get_data()
        if result is None:
            cls._emit(CliConstants.ERROR_PREFIX, render_res.m_get_message())
            return CliExitCode.PROCESSING.value
        for warning in result.warnings:
            cls._emit(CliConstants.WARNING_PREFIX, warning)

        write_res = WavFileIo.write(request.output_path, result.clip, request.bit_depth)
        if write_res.m_is_err():
            cls._emit(CliConstants.ERROR_PREFIX, write_res.m_get_message())
            return CliExitCode.AUDIO_IO.value
        if request.report_path is not None:
            report_res = CliReportWriter.write_json(
                request.report_path, node_id, clip, result, settings
            )
            if report_res.m_is_err():
                cls._emit(CliConstants.ERROR_PREFIX, report_res.m_get_message())
                return CliExitCode.AUDIO_IO.value
        sys.stdout.write(
            CliReportWriter.summarize(node_id, clip, result, request.output_path) + "\n"
        )
        return CliExitCode.OK.value

    @classmethod
    def _validate_settings(
        cls, node_class: Callable[..., AudioNode], sample_rate: int, settings: NodeSettings
    ) -> str | None:
        """Dry-run settings on a throwaway node so bad keys fail before heavy processing; None when
        valid.
        """
        if not DspBaseConstants.MIN_SAMPLE_RATE <= sample_rate <= DspBaseConstants.MAX_SAMPLE_RATE:
            return None
        res = NodeSettingsLoader.apply(node_class(sample_rate=sample_rate), settings)
        return res.m_get_message() if res.m_is_err() else None
