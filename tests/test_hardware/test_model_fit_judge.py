"""ModelFitJudge: the guess for graphics cards, before any speed was measured."""

import pytest

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise import DenoiseEngineId
from src.hardware import FigureBasis, ModelFit
from src.hardware.model_fit_judge import ModelFitJudge


class TestModelFitJudge:
    """One scripted card per row; no speed check has run."""

    @pytest.mark.parametrize(
        ("model", "memory_mb", "is_game_card", "fit"),
        [
            pytest.param(DenoiseEngineId.INWORLD, 12288, False, ModelFit.GOOD, id="free-card"),
            pytest.param(DenoiseEngineId.INWORLD, 12288, True, ModelFit.TIGHT, id="game-card"),
            pytest.param(DenoiseEngineId.INWORLD, 4096, False, ModelFit.TIGHT, id="small-card"),
            pytest.param(DenoiseEngineId.INWORLD, 5900, False, ModelFit.GOOD, id="6gb-card"),
            pytest.param(DenoiseEngineId.FASTENHANCER_S, 1024, True, ModelFit.GOOD, id="built-in"),
            pytest.param(
                DenoiseEngineId.FASTENHANCER_M, 1024, True, ModelFit.TIGHT, id="built-in-larger"
            ),
        ],
    )
    def test_guess_for_a_graphics_card(
        self, model: DenoiseEngineId, memory_mb: int, is_game_card: bool, fit: ModelFit
    ) -> None:
        """Inworld wants a large NVIDIA card of its own, the small model runs anywhere."""
        try:
            card = InferenceDeviceInfo(
                InferenceDevice.DIRECTML,
                "gpu-card",
                "NVIDIA card",
                GpuVendor.NVIDIA,
                memory_mb,
                is_game_card=is_game_card,
            )
            result = ModelFitJudge.s_Judge(model, card, 8, ())
            assert (result.m_fit, result.m_basis) == (fit, FigureBasis.GUESSED)
        except Exception:
            raise
        finally:
            pass

    def test_nothing_is_guessed_for_an_npu(self) -> None:
        """Nobody has run a model there yet."""
        try:
            npu = InferenceDeviceInfo(InferenceDevice.NPU, "npu", "NPU")
            result = ModelFitJudge.s_Judge(DenoiseEngineId.DPDFNET_2, npu, 8, ())
            assert (result.m_fit, result.m_basis) == (ModelFit.UNKNOWN, FigureBasis.NONE)
        except Exception:
            raise
        finally:
            pass
