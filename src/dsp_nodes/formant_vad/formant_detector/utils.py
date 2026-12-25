"""Model file reading scoped to FormantDetector."""

import json
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.lookback_inputs import LookbackInputs
from src.dsp_nodes.formant_vad.speech_network_weights import SpeechNetworkWeights


def Formant_Default_Model_Path() -> str:
    """Return <repo>/assets/models/formant_vad.json."""
    try:
        here = Path(__file__).resolve()
        root = next((p for p in here.parents if (p / K.REPO_MARKER_FILE).is_file()), Path.cwd())
        return str(root / K.MODEL_DIR_REL / K.MODEL_FILE_NAME)
    except Exception:
        return str(Path(K.MODEL_DIR_REL) / K.MODEL_FILE_NAME)
    finally:
        pass


def Formant_Read_Model(path: str) -> ServiceResult[dict[str, SpeechNetworkWeights]]:
    """Read and check every network of a model file."""
    try:
        file = Path(path)
        if not file.is_file():
            return ServiceResult.s_Err(f"{K.MSG_MODEL_MISSING}: {path}", StatusCode.ERROR)
        if file.stat().st_size > K.MAX_FILE_BYTES:
            return ServiceResult.s_Err(f"{K.MSG_MODEL_INVALID}: too large", StatusCode.ERROR)
        text = file.read_text(encoding="utf-8")
        if text.startswith(K.LFS_POINTER_PREFIX):
            return ServiceResult.s_Err(K.MSG_MODEL_POINTER, StatusCode.ERROR)
        document = json.loads(text)
        schema = document.get(K.KEY_SCHEMA) if isinstance(document, dict) else None
        if isinstance(schema, int) and 0 < schema < K.SCHEMA_VERSION:
            return ServiceResult.s_Err(K.MSG_MODEL_OLD, StatusCode.ERROR)
        if schema not in (K.SCHEMA_VERSION, K.SCHEMA_LOOKBACK):
            return ServiceResult.s_Err(f"{K.MSG_MODEL_INVALID}: schema", StatusCode.ERROR)
        networks: dict[str, SpeechNetworkWeights] = {}
        for name, raw in document[K.KEY_NETWORKS].items():
            result = SpeechNetworkWeights.s_FromDict(raw)
            weights = result.m_get_data()
            if result.m_is_err() or weights is None:
                message = f"network '{name}': {result.m_get_message()}"
                return ServiceResult.s_Err(message, StatusCode.ERROR)
            networks[str(name)] = weights
        main = networks.get(K.MAIN_NETWORK)
        if main is None or main.m_output_count != K.OUTPUT_COUNT:
            message = f"{K.MSG_MODEL_INVALID}: no main network with {K.OUTPUT_COUNT} outputs"
            return ServiceResult.s_Err(message, StatusCode.ERROR)
        if any(weights.m_mean.shape[0] != LookbackInputs.s_Count(len(weights.m_lookback_ms))
               for weights in networks.values()):
            message = f"{K.MSG_MODEL_INVALID}: every network needs {K.INPUT_COUNT} inputs"
            return ServiceResult.s_Err(message, StatusCode.ERROR)
        return ServiceResult.s_Ok(networks, K.MSG_MODEL_OK)
    except Exception as exc:
        return ServiceResult.s_Err(f"{K.MSG_MODEL_INVALID}: {exc}", StatusCode.ERROR)
    finally:
        pass
