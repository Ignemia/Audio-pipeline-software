"""Stateful ONNX export of the ResonantVAD-CNN with a streaming parity check against torch."""

from pathlib import Path
from typing import Any

import numpy as np

from src.common import AtomicFileWriter
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import OnnxSessionHost
from src.dsp_nodes.speech_gate import ResonantCnnConstants
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.vad_training_constants import VadTrainingConstants


class OnnxExporter:
    """features[1,64] + state_in[1,S] -> probs[1,2] + state_out[1,S] (the runtime contract)."""

    OPSET: int = 17
    PARITY_FRAMES: int = 120

    def __init__(self, host: OptionalModuleHost) -> None:
        """Bind the torch host."""
        try:
            self.__m_host: OptionalModuleHost = host
        except Exception as exc:
            raise RuntimeError("Failed to initialize OnnxExporter") from exc
        finally:
            pass

    def m_load_model(self, ckpt: Path) -> ServiceResult[ResonantVadCnn]:
        """Rebuild the architecture stored in the checkpoint and load its weights (eval mode)."""
        try:
            torch = self.__m_host.m_require("torch")
            if torch is None:
                return ServiceResult.s_Err("torch is not installed", StatusCode.ERROR)
            blob = torch.load(Path(ckpt), map_location="cpu", weights_only=True)
            settings = VadTrainingConstants
            cfg = blob[settings.CHECKPOINT_CONFIG_KEY]
            model = ResonantVadCnn(
                self.__m_host,
                int(cfg[settings.CONFIG_CHANNELS_KEY]),
                int(cfg[settings.CONFIG_KERNEL_KEY]),
                tuple(int(d) for d in cfg[settings.CONFIG_DILATIONS_KEY]),
                float(cfg[settings.CONFIG_DROPOUT_KEY]),
            )
            built = model.m_build()
            if built.m_is_err():
                return ServiceResult.s_Err(built.m_get_message(), StatusCode.ERROR)
            model.m_get_container().load_state_dict(blob[settings.CHECKPOINT_STATE_KEY])
            model.m_get_container().eval()
            return ServiceResult.s_Ok(model, "model loaded")
        except Exception as exc:
            return ServiceResult.s_Err(f"Checkpoint load failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_export(self, ckpt: Path, out: Path) -> ServiceResult[float]:
        """Export, check parity and only then replace the output file atomically."""
        temp = Path(out).with_name(f".export-{Path(out).name}")
        try:
            loaded = self.m_load_model(ckpt)
            model = loaded.m_get_data()
            if loaded.m_is_err() or model is None:
                return ServiceResult.s_Err(loaded.m_get_message(), StatusCode.ERROR)
            torch = self.__m_host.m_require("torch")
            size = model.m_get_state_size()

            wrapper = self.c_StepModule(torch, model)
            example = (torch.zeros(1, VadTrainingConstants.N_MELS), torch.zeros(1, size))
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            torch.onnx.export(
                wrapper,
                example,
                str(temp),
                input_names=[ResonantCnnConstants.INPUT_FEATURES, ResonantCnnConstants.INPUT_STATE],
                output_names=[ResonantCnnConstants.OUTPUT_PROBS, ResonantCnnConstants.OUTPUT_STATE],
                opset_version=self.OPSET,
                dynamo=True,
                external_data=False,
            )
            error = self.m_check_parity(model, temp)
            if error > VadTrainingConstants.PARITY_TOLERANCE:
                limit = VadTrainingConstants.PARITY_TOLERANCE
                msg = f"ONNX parity {error:.2e} exceeds {limit:g}"
                return ServiceResult.s_Err(msg, StatusCode.ERROR, error)
            AtomicFileWriter.s_Replace(temp, out)
            return ServiceResult.s_Ok(error, f"exported, parity {error:.2e}")
        except Exception as exc:
            return ServiceResult.s_Err(f"ONNX export failed: {exc}", StatusCode.ERROR)
        finally:
            temp.unlink(missing_ok=True)

    @staticmethod
    def c_StepModule(torch: Any, model: ResonantVadCnn) -> Any:
        """Wrap the streaming step in a torch Module (built dynamically: torch stays lazy)."""
        try:

            def forward(self: Any, features: Any, state: Any) -> tuple[Any, Any]:
                """Delegate to the model's frame step."""
                try:
                    return self.net.m_forward_step(features, state)
                finally:
                    pass

            wrapper = type("ResonantVadStep", (torch.nn.Module,), {"forward": forward})()
            wrapper.container = model.m_get_container()
            wrapper.net = model
            return wrapper.eval()
        except Exception as exc:
            raise RuntimeError(f"Step module build failed: {exc}") from exc
        finally:
            pass

    def m_check_parity(self, model: ResonantVadCnn, onnx_path: Path) -> float:
        """Stream random frames through both runtimes; max abs output or state difference.

        A value that is not finite counts as inf, so a broken model never replaces a good one.
        """
        try:
            torch = self.__m_host.m_require("torch")
            host = OnnxSessionHost()
            if host.m_load(str(onnx_path)).m_is_err():
                return float("inf")
            rng = np.random.default_rng(VadTrainingConstants.PARITY_SEED)
            size = model.m_get_state_size()
            t_state = torch.zeros(1, size)
            o_state = np.zeros((1, size), dtype=np.float32)
            worst = 0.0
            with torch.no_grad():
                for _ in range(self.PARITY_FRAMES):
                    feat = rng.standard_normal((1, VadTrainingConstants.N_MELS)).astype(np.float32)
                    probs, t_state = model.m_forward_step(torch.from_numpy(feat), t_state)
                    o_probs, o_state = host.m_run(
                        {
                            ResonantCnnConstants.INPUT_FEATURES: feat,
                            ResonantCnnConstants.INPUT_STATE: o_state,
                        }
                    )
                    for ours, theirs in ((probs, o_probs), (t_state, o_state)):
                        diff = float(np.max(np.abs(ours.numpy() - theirs), initial=0.0))
                        if not np.isfinite(diff):
                            return float("inf")
                        worst = max(worst, diff)
            return worst
        except Exception:
            return float("inf")
        finally:
            pass
