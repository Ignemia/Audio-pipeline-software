"""Callable factory building a configured AudioNode for CLI runs."""

from collections.abc import Callable

from src.dsp_cli.node_settings import NodeSettings
from src.dsp_cli.node_settings_loader import NodeSettingsLoader
from src.dsp_core import AudioNode


class ConfiguredNodeFactory:
    """Callable that builds a fresh node at a sample rate and applies loaded settings."""

    def __init__(
        self,
        node_class: Callable[..., AudioNode],
        sample_rate: int,
        settings: NodeSettings,
    ) -> None:
        """Initialize node factory with class, sample rate, and settings."""
        try:
            self.__m_node_class: Callable[..., AudioNode] = node_class
            self.m_sample_rate: int = sample_rate
            self.__m_settings: NodeSettings = settings
        except Exception as exc:
            raise ValueError("Failed to initialize ConfiguredNodeFactory") from exc
        finally:
            pass

    def __call__(self) -> AudioNode:
        """Construct and configure one AudioNode instance."""
        try:
            node = self.__m_node_class(sample_rate=self.m_sample_rate)
            applied = NodeSettingsLoader.s_Apply(node, self.__m_settings)
            if applied.m_is_err():
                raise ValueError(applied.m_get_message())
            return node
        except Exception as exc:
            raise RuntimeError(f"ConfiguredNodeFactory invocation failed: {exc}") from exc
        finally:
            pass
