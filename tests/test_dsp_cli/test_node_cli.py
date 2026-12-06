"""Tests for the offline node CLI runner and the directly runnable node entry points."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli.arguments import CliArgumentParser
from src.dsp_cli.constants import BitDepth, CliConstants, CliExitCode
from src.dsp_cli.models import AudioClip
from src.dsp_cli.runner import NodeCliRunner
from src.dsp_cli.settings_loader import NodeSettingsLoader
from src.dsp_cli.wav_file_io import WavFileIo
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from tests.golden.golden_vectors import GoldenConstants, GoldenSignalFactory, GoldenVectorSuite


class CliTestConstants:
    """Shared test geometry and package names."""

    RATE: int = 48000
    SAMPLES: int = 24000
    NODE_PACKAGES: tuple = (
        "aec",
        "compressor",
        "gate",
        "limiter",
        "mic_input",
        "virtual_output",
    )
    ROOT: Path = Path(__file__).resolve().parents[2]
    SUBPROCESS_TIMEOUT_S: int = 120
    ECHO_LEAD_DB: float = 3.0


class CliTestHelper:
    """Builds temporary WAV files and runs entry points."""

    @classmethod
    def write_wav(cls, path: Path, data: np.ndarray, rate: int = CliTestConstants.RATE) -> Path:
        wavfile.write(str(path), rate, data.astype(np.float32))
        return path

    @classmethod
    def run_entry(cls, package: str, args: list, cwd: Path) -> subprocess.CompletedProcess:
        script = CliTestConstants.ROOT / "src" / "dsp_nodes" / package / "__init__.py"
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=CliTestConstants.SUBPROCESS_TIMEOUT_S,
        )

    @classmethod
    def rms(cls, x: np.ndarray) -> float:
        return float(np.sqrt(np.mean(np.square(x.astype(np.float64)))))


class TestEntryPoints:
    """Every node package runs as a script from an unrelated working directory."""

    def test_entry_point_subprocess_all_nodes(self, tmp_path: Path) -> None:
        src_wav = CliTestHelper.write_wav(
            tmp_path / "in.wav", GoldenSignalFactory.vocal_like(CliTestConstants.SAMPLES)
        )
        for package in CliTestConstants.NODE_PACKAGES:
            out = tmp_path / f"out_{package}.wav"
            proc = CliTestHelper.run_entry(package, ["-i", str(src_wav), "-o", str(out)], tmp_path)
            assert proc.returncode == CliExitCode.OK.value, proc.stderr
            rate, data = wavfile.read(str(out))
            assert rate == CliTestConstants.RATE
            assert data.shape[0] == CliTestConstants.SAMPLES
            assert np.isfinite(data).all()

    def test_help_exits_zero(self, tmp_path: Path) -> None:
        proc = CliTestHelper.run_entry("gate", ["--help"], tmp_path)
        assert proc.returncode == CliExitCode.OK.value
        assert "--input" in proc.stdout

    def test_runner_import_graph_has_no_device_or_api(self) -> None:
        code = (
            "import sys, src.dsp_cli.runner; "
            "bad=[m for m in sys.modules if m=='sounddevice' or m.startswith('src.api')]; "
            "sys.exit(1 if bad else 0)"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(CliTestConstants.ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr


class TestCliMatchesDirectRun:
    """CLI output equals the S0 golden render of the same node and input."""

    def test_gate_cli_equals_golden(self, tmp_path: Path) -> None:
        vocal = GoldenSignalFactory.vocal_like(GoldenConstants.NODE_SAMPLES)
        in_wav = CliTestHelper.write_wav(tmp_path / "in.wav", vocal)
        out_wav = tmp_path / "out.wav"
        code = NodeCliRunner.run(
            NoiseGateNode, ["-i", str(in_wav), "-o", str(out_wav)], GateParamKeys
        )
        assert code == CliExitCode.OK.value
        _, cli_out = wavfile.read(str(out_wav))
        golden = GoldenVectorSuite.node_cases()[
            GoldenConstants.OUT_PREFIX + GoldenConstants.GATE_CASE
        ]
        usable = (GoldenConstants.NODE_SAMPLES // GoldenConstants.BLOCK) * GoldenConstants.BLOCK
        np.testing.assert_allclose(
            cli_out[:usable],
            golden[:usable],
            rtol=GoldenConstants.REL_TOL,
            atol=GoldenConstants.ABS_TOL,
        )


class TestDynamicsCliMatchesGolden:
    """comp/limiter CLI renders equal their frozen Task 12-002B golden arrays."""

    @classmethod
    def _cli_matches_golden(
        cls,
        tmp_path: Path,
        golden: dict,
        node_class: type,
        param_keys: type,
        case: str,
        params: dict,
        mode: str | None,
    ) -> bool:
        """Run one dynamics case through the offline CLI and compare it with its golden array."""
        signal = GoldenSignalFactory.dynamics_bursts(GoldenConstants.NODE_SAMPLES)
        in_wav = CliTestHelper.write_wav(tmp_path / f"{case}_in.wav", signal)
        payload = dict(params)
        if mode is not None:
            payload = {CliConstants.SETTINGS_MODE_KEY: mode, **payload}
        settings = tmp_path / f"{case}.json"
        settings.write_text(json.dumps(payload))
        out_wav = tmp_path / f"{case}_out.wav"
        code = NodeCliRunner.run(
            node_class,
            ["-i", str(in_wav), "-o", str(out_wav), "-p", str(settings)],
            param_keys,
        )
        assert code == CliExitCode.OK.value
        _, cli_out = wavfile.read(str(out_wav))
        expected = golden[GoldenConstants.OUT_PREFIX + case]
        usable = (GoldenConstants.NODE_SAMPLES // GoldenConstants.BLOCK) * GoldenConstants.BLOCK
        np.testing.assert_allclose(
            cli_out[:usable],
            expected[:usable],
            rtol=GoldenConstants.REL_TOL,
            atol=GoldenConstants.ABS_TOL,
            err_msg=case,
        )
        return True

    def test_compressor_basic_and_advanced_cli_equal_golden(self, tmp_path: Path) -> None:
        golden = GoldenVectorSuite.dynamics_cases()
        assert self._cli_matches_golden(
            tmp_path,
            golden,
            CompressorNode,
            CompressorParamKeys,
            GoldenConstants.COMP_BASIC_CASE,
            GoldenConstants.COMP_BASIC_PARAMS,
            None,
        )
        assert self._cli_matches_golden(
            tmp_path,
            golden,
            CompressorNode,
            CompressorParamKeys,
            GoldenConstants.COMP_ADV_CASE,
            GoldenConstants.COMP_ADV_PARAMS,
            NodeConfigMode.ADVANCED.value,
        )

    def test_limiter_fast_and_smooth_cli_equal_golden(self, tmp_path: Path) -> None:
        golden = GoldenVectorSuite.dynamics_cases()
        assert self._cli_matches_golden(
            tmp_path,
            golden,
            PeakLimiterNode,
            LimiterParamKeys,
            GoldenConstants.LIMITER_FAST_CASE,
            GoldenConstants.LIMITER_FAST_PARAMS,
            None,
        )
        assert self._cli_matches_golden(
            tmp_path,
            golden,
            PeakLimiterNode,
            LimiterParamKeys,
            GoldenConstants.LIMITER_SMOOTH_CASE,
            GoldenConstants.LIMITER_SMOOTH_PARAMS,
            None,
        )


class TestSettingsAndArguments:
    """Settings shapes, rejection paths, and exit codes."""

    def test_all_three_settings_shapes(self, tmp_path: Path) -> None:
        flat = tmp_path / "flat.json"
        flat.write_text(json.dumps({"mode": "adv", "thresh": -40.0}))
        nested = tmp_path / "nested.json"
        nested.write_text(json.dumps({"enabled": True, "mode": "adv", "params": {"thresh": -40.0}}))
        app = tmp_path / "app.json"
        app.write_text(
            json.dumps(
                {
                    "schema_version": 3,
                    "nodes": {"gate": {"mode": "adv", "params": {"thresh": -40.0}}},
                }
            )
        )
        for path in (flat, nested, app):
            res = NodeSettingsLoader.load(path, "gate")
            assert res.m_is_ok()
            settings = res.m_get_data()
            assert settings is not None
            assert settings.mode == "adv"
            assert settings.params == {"thresh": -40.0}

    def test_unknown_parameter_exits_settings(self, tmp_path: Path) -> None:
        in_wav = CliTestHelper.write_wav(tmp_path / "in.wav", GoldenSignalFactory.vocal_like(4096))
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps({"definitelyNotAParam": 1.0}))
        code = NodeCliRunner.run(
            NoiseGateNode,
            ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "-p", str(bad)],
            GateParamKeys,
        )
        assert code == CliExitCode.SETTINGS.value

    def test_missing_input_and_existing_output_exit_usage(self, tmp_path: Path) -> None:
        code = NodeCliRunner.run(
            NoiseGateNode,
            ["-i", str(tmp_path / "nope.wav"), "-o", str(tmp_path / "o.wav")],
            GateParamKeys,
        )
        assert code == CliExitCode.USAGE.value
        in_wav = CliTestHelper.write_wav(tmp_path / "in.wav", GoldenSignalFactory.vocal_like(4096))
        existing = CliTestHelper.write_wav(
            tmp_path / "exists.wav", GoldenSignalFactory.vocal_like(4096)
        )
        assert (
            NodeCliRunner.run(
                NoiseGateNode, ["-i", str(in_wav), "-o", str(existing)], GateParamKeys
            )
            == CliExitCode.USAGE.value
        )
        assert (
            NodeCliRunner.run(
                NoiseGateNode,
                ["-i", str(in_wav), "-o", str(existing), "--overwrite"],
                GateParamKeys,
            )
            == CliExitCode.OK.value
        )

    def test_bad_block_and_bit_depth(self, tmp_path: Path) -> None:
        in_wav = CliTestHelper.write_wav(tmp_path / "in.wav", GoldenSignalFactory.vocal_like(4096))
        res = CliArgumentParser.parse(
            "gate", ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "--block", "1"]
        )
        assert res.m_is_err()
        res = CliArgumentParser.parse(
            "gate", ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "--bit-depth", "8"]
        )
        assert res.m_is_err()

    def test_unsupported_sample_rate_exits_audio_io(self, tmp_path: Path) -> None:
        in_wav = CliTestHelper.write_wav(
            tmp_path / "in.wav", GoldenSignalFactory.vocal_like(4096), rate=4000
        )
        code = NodeCliRunner.run(
            NoiseGateNode, ["-i", str(in_wav), "-o", str(tmp_path / "o.wav")], GateParamKeys
        )
        assert code == CliExitCode.AUDIO_IO.value


class TestWavAndRenderer:
    """File format round trips, length preservation, and channel isolation."""

    def test_bit_depth_roundtrip(self, tmp_path: Path) -> None:
        sig = GoldenSignalFactory.vocal_like(2048)
        clip = AudioClip(CliTestConstants.RATE, [sig])
        tolerances = {
            BitDepth.FLOAT32: 1e-7,
            BitDepth.PCM16: 1.0 / 32000.0,
            BitDepth.PCM24: 1.0 / 8000000.0,
        }
        for depth, tol in tolerances.items():
            path = tmp_path / f"rt_{depth.value}.wav"
            assert WavFileIo.write(path, clip, depth).m_is_ok()
            back = WavFileIo.read(path)
            assert back.m_is_ok(), back.m_get_message()
            back_data = back.m_get_data()
            assert back_data is not None
            np.testing.assert_allclose(back_data.channels[0], sig, atol=tol)

    def test_length_preserved_and_stereo_independent(self, tmp_path: Path) -> None:
        left = GoldenSignalFactory.vocal_like(5000)
        right = np.zeros(5000, dtype=np.float32)
        in_wav = tmp_path / "st.wav"
        wavfile.write(str(in_wav), CliTestConstants.RATE, np.stack([left, right], axis=1))
        out_wav = tmp_path / "st_out.wav"
        assert (
            NodeCliRunner.run(
                NoiseGateNode,
                ["-i", str(in_wav), "-o", str(out_wav), "--report", str(tmp_path / "r.json")],
                GateParamKeys,
            )
            == 0
        )
        _, data = wavfile.read(str(out_wav))
        assert data.shape == (5000, 2)
        assert np.isfinite(data).all()
        report = json.loads((tmp_path / "r.json").read_text())
        assert report["channels"] == 2 and len(report["telemetry"]) == 2

    def test_silence_and_clipping_stay_finite(self, tmp_path: Path) -> None:
        for name, sig in (
            ("silence", np.zeros(3000, np.float32)),
            ("clip", np.full(3000, 1.0, np.float32)),
        ):
            in_wav = CliTestHelper.write_wav(tmp_path / f"{name}.wav", sig)
            out_wav = tmp_path / f"{name}_out.wav"
            assert (
                NodeCliRunner.run(
                    NoiseGateNode, ["-i", str(in_wav), "-o", str(out_wav)], GateParamKeys
                )
                == 0
            )
            _, data = wavfile.read(str(out_wav))
            assert np.isfinite(data).all()


class TestAecReference:
    """The reference input changes AEC behaviour as the live path does."""

    def test_reference_reduces_echo_energy(self, tmp_path: Path) -> None:
        n = 96000
        ref = GoldenSignalFactory.vocal_like(n, seed=11)
        delay = 2400
        mic = np.zeros(n, dtype=np.float32)
        mic[delay:] = 0.5 * ref[:-delay]
        ref_wav = CliTestHelper.write_wav(tmp_path / "ref.wav", ref)
        mic_wav = CliTestHelper.write_wav(tmp_path / "mic.wav", mic)
        out_with = tmp_path / "with.wav"
        out_without = tmp_path / "without.wav"
        assert (
            NodeCliRunner.run(
                EchoCancellationNode,
                ["-i", str(mic_wav), "-o", str(out_with), "-r", str(ref_wav)],
                AecParamKeys,
            )
            == 0
        )
        assert (
            NodeCliRunner.run(
                EchoCancellationNode, ["-i", str(mic_wav), "-o", str(out_without)], AecParamKeys
            )
            == 0
        )
        _, y_with = wavfile.read(str(out_with))
        _, y_without = wavfile.read(str(out_without))
        tail = slice(-24000, None)
        assert CliTestHelper.rms(y_with[tail]) < CliTestHelper.rms(y_without[tail]) / (
            10.0 ** (CliTestConstants.ECHO_LEAD_DB / 20.0)
        )
