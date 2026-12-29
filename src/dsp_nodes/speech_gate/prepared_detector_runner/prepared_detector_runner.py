"""The runner a speech gate built off the DSP thread, with the settings it was built for."""

from dataclasses import dataclass

from src.dsp_core import IPreparedVoiceDetector
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


@dataclass(frozen=True, eq=False)
class PreparedDetectorRunner(IPreparedVoiceDetector):
    """m_runner is None when the requested detector already runs."""

    m_backend: VadBackendId
    m_model_path: str
    m_runner: VadModelRunner | None
