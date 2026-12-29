"""A loaded detector on its way from the control thread to the DSP thread."""

from dataclasses import dataclass

from src.dsp_core import IPreparedVoiceDetector, IVoiceModelHost


@dataclass(frozen=True, eq=False)
class PreparedVoiceModel:
    """The detector and the node it was loaded for; no detector: the loading failed."""

    m_host: IVoiceModelHost
    m_detector: IPreparedVoiceDetector | None
