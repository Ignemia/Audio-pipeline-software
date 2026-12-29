"""What the app knows about one denoise model: a row of DenoiseConstants.MODELS."""


class DenoiseModelFacts:
    """Read only; the engines take the hop and the delay from here too."""

    def __init__(
        self,
        name: str,
        core_latency_samples: int,
        is_demanding: bool = False,
        is_processor_only: bool = False,
        hop_samples: int = 0,
    ) -> None:
        """core_latency_samples: the model's own delay at 48 kHz, without waiting for blocks.

        hop_samples is the frame step of a FastEnhancer model, 0 for the other families.
        """
        try:
            self.m_name: str = name
            self.m_core_latency_samples: int = core_latency_samples
            self.m_is_demanding: bool = is_demanding
            self.m_is_processor_only: bool = is_processor_only
            self.m_hop_samples: int = hop_samples
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseModelFacts") from exc
        finally:
            pass
