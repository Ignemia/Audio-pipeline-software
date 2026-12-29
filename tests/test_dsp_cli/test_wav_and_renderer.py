"""Tests for WAV format roundtrips, length preservation, and stereo processing."""

import json
from pathlib import Path
from unittest.mock import Mock

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import AudioClip, BitDepth, NodeCliRunner, OfflineBlockRenderer, WavFileIo
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.golden import GoldenSignalFactory
from tests.support.cli_test_constants import CliTestConstants
from tests.support.cli_test_helper import CliTestHelper


class TestWavAndRenderer:
    """File format round trips, length preservation, and channel isolation."""

    def test_bit_depth_roundtrip(self, tmp_path: Path) -> None:
        """Verify float32, PCM16, and PCM24 WAV roundtrip precision within tolerance."""
        try:
            sig = GoldenSignalFactory.s_VocalLike(2048)
            clip = AudioClip(CliTestConstants.RATE, [sig])
            tolerances = {
                BitDepth.FLOAT32: 1e-7,
                BitDepth.PCM16: 1.0 / 32000.0,
                BitDepth.PCM24: 1.0 / 8000000.0,
            }
            for depth, tol in tolerances.items():
                path = tmp_path / f"rt_{depth.value}.wav"
                assert WavFileIo.s_Write(path, clip, depth).m_is_ok()
                back = WavFileIo.s_Read(path)
                assert back.m_is_ok(), back.m_get_message()
                back_data = back.m_get_data()
                assert back_data is not None
                np.testing.assert_allclose(back_data.m_channels[0], sig, atol=tol)
        except Exception:
            raise
        finally:
            pass

    def test_length_preserved_and_stereo_independent(self, tmp_path: Path) -> None:
        """A silent right channel stays silent and the left one renders as a mono file does."""
        try:
            left = GoldenSignalFactory.s_VocalLike(5000)
            right = np.zeros(5000, dtype=np.float32)
            in_wav = tmp_path / "st.wav"
            wavfile.write(str(in_wav), CliTestConstants.RATE, np.stack([left, right], axis=1))
            out_wav = tmp_path / "st_out.wav"
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode,
                    ["-i", str(in_wav), "-o", str(out_wav), "--report", str(tmp_path / "r.json")],
                    GateParamKeys,
                )
                == 0
            )
            _, data = wavfile.read(str(out_wav))
            assert data.shape == (5000, 2)
            assert not data[:, 1].any()
            mono_in = CliTestHelper.s_WriteWav(tmp_path / "mono.wav", left)
            mono_out = tmp_path / "mono_out.wav"
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode, ["-i", str(mono_in), "-o", str(mono_out)], GateParamKeys
                )
                == 0
            )
            _, mono = wavfile.read(str(mono_out))
            assert np.abs(mono).max() > 0.0
            np.testing.assert_array_equal(data[:, 0], mono)
            report = json.loads((tmp_path / "r.json").read_text())
            assert report["channels"] == 2 and len(report["telemetry"]) == 2
        except Exception:
            raise
        finally:
            pass

    def test_silence_and_clipping_stay_finite(self, tmp_path: Path) -> None:
        """Verify silence and full-scale WAV inputs stay finite after CLI processing."""
        try:
            for name, sig in (
                ("silence", np.zeros(3000, np.float32)),
                ("clip", np.full(3000, 1.0, np.float32)),
            ):
                in_wav = CliTestHelper.s_WriteWav(tmp_path / f"{name}.wav", sig)
                out_wav = tmp_path / f"{name}_out.wav"
                assert (
                    NodeCliRunner.s_Run(
                        NoiseGateNode, ["-i", str(in_wav), "-o", str(out_wav)], GateParamKeys
                    )
                    == 0
                )
                _, data = wavfile.read(str(out_wav))
                assert np.isfinite(data).all()
        except Exception:
            raise
        finally:
            pass

    def test_a_reference_that_cannot_be_mixed_down_is_an_error(self) -> None:
        """Silence in its place would end the run as if all was well."""
        try:
            rate = CliTestConstants.RATE
            clip = AudioClip(rate, [np.zeros(512, dtype=np.float32)])
            uneven = [np.zeros(512, dtype=np.float32), np.zeros(511, dtype=np.float32)]
            result = OfflineBlockRenderer.s_Render(
                EchoCancellationNode, clip, AudioClip(rate, uneven), 128
            )
            assert result.m_is_err() and "mixed down" in result.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_silent_reference_blocks_carry_no_signal(self) -> None:
        """As in the app, silence and the padding after a short reference are flagged quiet."""
        try:
            node = EchoCancellationNode()
            bound = Mock(return_value=True)
            node.m_set_reference_buffer = bound
            mic = np.zeros(384, dtype=np.float32)
            reference = np.zeros(384, dtype=np.float32)
            reference[128:256] = 0.5
            assert OfflineBlockRenderer.c_RenderChannel(node, mic, reference, 128).m_is_ok()
            flags = [call.kwargs["has_signal"] for call in bound.call_args_list]
            assert flags == [False, True, False]
        except Exception:
            raise
        finally:
            pass
