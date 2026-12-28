"""InworldRuntimeProbe asks the locator that fits this computer's chip."""

import sys

import pytest

from src.dsp_inference import (
    InferenceConstants,
    InferenceDeviceCatalog,
    InworldRuntimeProbe,
)


class TestInworldRuntimeProbe:
    """The platform is faked; nothing is installed or run."""

    @pytest.mark.parametrize(
        ("apple_chip", "command"),
        [
            (True, InferenceConstants.MLX_INSTALL_COMMAND),
            (False, InferenceConstants.INWORLD_INSTALL_COMMAND),
        ],
    )
    def test_only_an_apple_chip_asks_about_the_mlx_files(
        self, monkeypatch: pytest.MonkeyPatch, apple_chip: bool, command: str
    ) -> None:
        """An Intel Mac gets the same answer as any computer without MLX."""
        try:
            monkeypatch.setattr(sys, "platform", "darwin")
            monkeypatch.setattr(
                InferenceDeviceCatalog, "s_IsApple", staticmethod(lambda: apple_chip)
            )
            assert InworldRuntimeProbe.s_Probe()["install_command"] == command
        except Exception:
            raise
        finally:
            pass
