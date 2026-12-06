"""Direct unit tests for the CLI collaborators and error branches (OfflineBlockRenderer, report,
loader, runner).
"""

import json
from pathlib import Path

import numpy as np

from src.dsp_cli.arguments import (
    ArgparseExitError,
    CliArgumentParser,
    NonExitingArgumentParser,
)
from src.dsp_cli.constants import BitDepth, CliConstants, CliExitCode
from src.dsp_cli.models import AudioClip, LevelSummary, NodeSettings, RenderResult
from src.dsp_cli.offline_block_renderer import OfflineBlockRenderer
from src.dsp_cli.report_writer import CliReportWriter
from src.dsp_cli.runner import ConfiguredNodeFactory, NodeCliRunner
from src.dsp_cli.settings_loader import NodeSettingsLoader
from src.dsp_cli.wav_file_io import WavFileIo
from src.dsp_core import AudioNode, DspBaseConstants, NodeImplementationStatus
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.sample_audio import SampleAudio, SampleAudioConstants


class CliUnitConstants:
    """Geometry for CLI unit tests."""

    BLOCK: int = 128
    ODD_FRAMES: int = 1000
    SECONDS: float = 0.5
    LOW_RATE: int = 4000
    BAD_RATE_REF: int = 44100


class NanNode(AudioNode):
    """Test node that emits NaN to exercise the renderer's non-finite guard."""

    def __init__(
        self,
        node_id: str = "nan",
        name: str = "nan",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        return np.full_like(audio_buffer, np.nan)


class UnitFactory:
    """Callable node factories for renderer tests."""

    def __init__(self, node_class: type) -> None:
        self._node_class: type = node_class

    def __call__(self) -> AudioNode:
        return self._node_class(
            node_id="probe", name="probe", sample_rate=SampleAudioConstants.RATE
        )


class TestOfflineBlockRenderer:
    """Renderer behaviour independent of the command line."""

    def test_length_preserved_for_non_block_multiple(self) -> None:
        clip = AudioClip(
            SampleAudioConstants.RATE, [SampleAudio.seconds(0.5)[: CliUnitConstants.ODD_FRAMES]]
        )
        res = OfflineBlockRenderer.render(
            UnitFactory(PassthroughAudioNode), clip, None, CliUnitConstants.BLOCK
        )
        assert res.m_is_ok()
        res_data = res.m_get_data()
        assert res_data is not None
        out = res_data.clip
        assert out.get_frames() == CliUnitConstants.ODD_FRAMES and out.get_channel_count() == 1
        np.testing.assert_allclose(out.channels[0], clip.channels[0], atol=1e-7)

    def test_channels_are_independent_node_instances(self) -> None:
        left = SampleAudio.seconds(CliUnitConstants.SECONDS)
        right = np.zeros_like(left)
        res = OfflineBlockRenderer.render(
            UnitFactory(PassthroughAudioNode),
            AudioClip(SampleAudioConstants.RATE, [left, right]),
            None,
            CliUnitConstants.BLOCK,
        )
        result = res.m_get_data()
        assert result is not None
        assert len(result.telemetry) == 2
        assert float(np.max(np.abs(result.clip.channels[1]))) == 0.0

    def test_reference_rate_mismatch_and_unsupported_rate_are_errors(self) -> None:
        clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(0.1)])
        bad_ref = AudioClip(CliUnitConstants.BAD_RATE_REF, [SampleAudio.seconds(0.1)])
        assert OfflineBlockRenderer.render(
            UnitFactory(PassthroughAudioNode), clip, bad_ref, CliUnitConstants.BLOCK
        ).m_is_err()
        low = AudioClip(CliUnitConstants.LOW_RATE, [SampleAudio.seconds(0.1)])
        assert OfflineBlockRenderer.render(
            UnitFactory(PassthroughAudioNode), low, None, CliUnitConstants.BLOCK
        ).m_is_err()

    def test_non_finite_output_is_an_error(self) -> None:
        clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(0.1)])
        res = OfflineBlockRenderer.render(UnitFactory(NanNode), clip, None, CliUnitConstants.BLOCK)
        assert res.m_is_err() and res.m_get_message() == CliConstants.MSG_NON_FINITE

    def test_warnings_for_missing_unused_reference_and_bypass(self) -> None:
        clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(0.1)])
        ref = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(0.1)])
        missing = OfflineBlockRenderer.render(
            UnitFactory(EchoCancellationNode), clip, None, CliUnitConstants.BLOCK
        ).m_get_data()
        assert missing is not None
        assert CliConstants.MSG_REF_MISSING_WARNING in missing.warnings
        unused = OfflineBlockRenderer.render(
            UnitFactory(PassthroughAudioNode), clip, ref, CliUnitConstants.BLOCK
        ).m_get_data()
        assert unused is not None
        assert CliConstants.MSG_REF_UNUSED_WARNING in unused.warnings
        factory = ConfiguredNodeFactory(
            PassthroughAudioNode, SampleAudioConstants.RATE, NodeSettings(False, None, {})
        )
        bypassed = OfflineBlockRenderer.render(
            _NamedFactory(factory), clip, None, CliUnitConstants.BLOCK
        ).m_get_data()
        assert bypassed is not None
        assert CliConstants.MSG_BYPASSED_WARNING in bypassed.warnings


class _NamedFactory:
    """Adapts ConfiguredNodeFactory (which needs node_id/name) for PassthroughAudioNode."""

    def __init__(self, inner: ConfiguredNodeFactory) -> None:
        self._inner: ConfiguredNodeFactory = inner

    def __call__(self) -> AudioNode:
        node = PassthroughAudioNode(
            node_id="probe", name="probe", sample_rate=SampleAudioConstants.RATE
        )
        NodeSettingsLoader.apply(node, self._inner._settings)
        return node


class TestConfiguredNodeFactory:
    """Factory applies settings to a fresh instance each call."""

    def test_fresh_instances_with_settings_applied(self) -> None:
        settings = NodeSettings(True, "adv", {GateParamKeys.THRESH: -40.0})
        factory = ConfiguredNodeFactory(NoiseGateNode, SampleAudioConstants.RATE, settings)
        first, second = factory(), factory()
        assert first is not second
        assert first.m_get_all_parameters()[GateParamKeys.THRESH] == -40.0
        assert first.m_get_sample_rate() == SampleAudioConstants.RATE


class TestReportWriter:
    """Summary line and JSON report."""

    def _result(self) -> tuple:
        clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(CliUnitConstants.SECONDS)])
        return clip, RenderResult(clip, [{"node_id": "probe"}], ["a warning"])

    def test_measure_and_summary(self, tmp_path: Path) -> None:
        clip, result = self._result()
        level = CliReportWriter.measure(clip)
        assert (
            isinstance(level, LevelSummary)
            and level.peak_dbfs <= 0.0
            and level.rms_dbfs <= level.peak_dbfs
        )
        line = CliReportWriter.summarize("gate", clip, result, tmp_path / "out.wav")
        assert line.startswith("gate:") and "out.wav" in line and "48000 Hz" in line

    def test_json_report_fields_and_unwritable_path(self, tmp_path: Path) -> None:
        clip, result = self._result()
        settings = NodeSettings(True, "adv", {"a": 1})
        path = tmp_path / "report.json"
        assert CliReportWriter.write_json(path, "gate", clip, result, settings).m_is_ok()
        data = json.loads(path.read_text())
        assert (
            data["node"] == "gate"
            and data["warnings"] == ["a warning"]
            and data["settings"]["mode"] == "adv"
        )
        assert {"input", "output", "telemetry", "frames", "channels"} <= set(data)
        assert CliReportWriter.write_json(tmp_path, "gate", clip, result, settings).m_is_err()


class TestArgumentParserInternals:
    """Non-exiting parser behaviour."""

    def test_error_and_exit_raise_instead_of_terminating(self) -> None:
        parser = NonExitingArgumentParser(prog="p")
        parser.add_argument("--x", required=True)
        try:
            parser.parse_args([])
        except ArgparseExitError as exc:
            assert exc.status == CliExitCode.USAGE.value
        else:
            raise AssertionError("expected ArgparseExitError")
        assert CliArgumentParser.parse("gate", ["--help"]).m_get_data() is None
        assert CliArgumentParser.parse("gate", []).m_is_err()

    def test_validation_errors(self, tmp_path: Path) -> None:
        wav = SampleAudio.write_wav(tmp_path / "in.wav", SampleAudio.seconds(0.1))
        missing_dir = tmp_path / "nope" / "out.wav"
        assert CliArgumentParser.parse("gate", ["-i", str(wav), "-o", str(missing_dir)]).m_is_err()
        assert CliArgumentParser.parse(
            "gate",
            ["-i", str(wav), "-o", str(tmp_path / "o.wav"), "-r", str(tmp_path / "ghost.wav")],
        ).m_is_err()
        ok = CliArgumentParser.parse(
            "gate", ["-i", str(wav), "-o", str(tmp_path / "o.wav"), "--bit-depth", "24"]
        )
        ok_data = ok.m_get_data()
        assert ok_data is not None
        assert ok_data.bit_depth == BitDepth.PCM24


class TestSettingsLoaderErrors:
    """Settings file failure modes."""

    def test_unreadable_non_object_missing_node_and_bad_mode(self, tmp_path: Path) -> None:
        garbage = tmp_path / "g.json"
        garbage.write_text("{not json")
        assert NodeSettingsLoader.load(garbage, "gate").m_is_err()
        listy = tmp_path / "l.json"
        listy.write_text("[1, 2]")
        assert NodeSettingsLoader.load(listy, "gate").m_is_err()
        app = tmp_path / "a.json"
        app.write_text(json.dumps({"nodes": {"aec": {}}}))
        assert NodeSettingsLoader.load(app, "gate").m_is_err()
        badmode = tmp_path / "m.json"
        badmode.write_text(json.dumps({"mode": "turbo"}))
        assert NodeSettingsLoader.load(badmode, "gate").m_is_err()
        assert NodeSettingsLoader.load(tmp_path / "ghost.json", "gate").m_is_err()

    def test_bypass_flag_and_validate_keys(self, tmp_path: Path) -> None:
        p = tmp_path / "b.json"
        p.write_text(json.dumps({"bypassed": True, "params": {AecParamKeys.STEP_SIZE: 0.5}}))
        settings = NodeSettingsLoader.load(p, "aec").m_get_data()
        assert settings is not None
        assert settings.enabled is False
        assert NodeSettingsLoader.validate_keys(settings, AecParamKeys).m_is_ok()
        settings.params["nope"] = 1
        res = NodeSettingsLoader.validate_keys(settings, AecParamKeys)
        assert res.m_is_err() and "stepSize" in res.m_get_message()


class TestWavFileIoErrors:
    """WAV read/write failures."""

    def test_missing_and_garbage_files_error(self, tmp_path: Path) -> None:
        assert WavFileIo.read(tmp_path / "ghost.wav").m_is_err()
        bad = tmp_path / "bad.wav"
        bad.write_bytes(b"not a wav at all")
        assert WavFileIo.read(bad).m_is_err()

    def test_write_to_directory_errors_and_depths_write(self, tmp_path: Path) -> None:
        clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.seconds(0.1)])
        assert WavFileIo.write(tmp_path, clip, BitDepth.FLOAT32).m_is_err()
        for depth in BitDepth:
            assert WavFileIo.write(tmp_path / f"{depth.value}.wav", clip, depth).m_is_ok()


class TestRunnerErrorExitCodes:
    """Every runner failure branch maps to its documented exit code."""

    def _args(self, tmp_path: Path, extra: list) -> list:
        wav = SampleAudio.write_wav(tmp_path / "in.wav", SampleAudio.seconds(0.2))
        return ["-i", str(wav), "-o", str(tmp_path / "out.wav"), *extra]

    def test_codes(self, tmp_path: Path) -> None:
        bad_json = tmp_path / "s.json"
        bad_json.write_text("{")
        assert (
            NodeCliRunner.run(
                NoiseGateNode, self._args(tmp_path, ["-p", str(bad_json)]), GateParamKeys
            )
            == CliExitCode.SETTINGS.value
        )
        bad_value = tmp_path / "v.json"
        bad_value.write_text(json.dumps({GateParamKeys.THRESH: 999.0}))
        assert (
            NodeCliRunner.run(
                NoiseGateNode, self._args(tmp_path, ["-p", str(bad_value)]), GateParamKeys
            )
            == CliExitCode.SETTINGS.value
        )
        garbage = tmp_path / "garbage.wav"
        garbage.write_bytes(b"xx")
        args = ["-i", str(garbage), "-o", str(tmp_path / "o2.wav")]
        assert NodeCliRunner.run(NoiseGateNode, args, GateParamKeys) == CliExitCode.AUDIO_IO.value
        ref = SampleAudio.write_wav(tmp_path / "ref.wav", SampleAudio.seconds(0.2))
        bad_ref = tmp_path / "badref.wav"
        bad_ref.write_bytes(b"xx")
        assert (
            NodeCliRunner.run(
                EchoCancellationNode,
                self._args(tmp_path, ["-r", str(bad_ref), "--overwrite"]),
                AecParamKeys,
            )
            == CliExitCode.AUDIO_IO.value
        )
        report_dir = tmp_path / "rdir"
        report_dir.mkdir()
        assert (
            NodeCliRunner.run(
                NoiseGateNode,
                self._args(tmp_path, ["--report", str(report_dir), "--overwrite"]),
                GateParamKeys,
            )
            == CliExitCode.AUDIO_IO.value
        )
        assert (
            NodeCliRunner.run(
                EchoCancellationNode,
                self._args(tmp_path, ["-r", str(ref), "--overwrite"]),
                AecParamKeys,
            )
            == CliExitCode.OK.value
        )
        assert NodeCliRunner.run(NoiseGateNode, ["--help"], GateParamKeys) == CliExitCode.OK.value
