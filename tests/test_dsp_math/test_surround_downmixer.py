"""SurroundDownmixer: what each speaker of a surround signal adds to the echo reference."""

import numpy as np
import pytest

from src.dsp_math import SurroundDownmixer

# Windows order: FL FR FC LFE BL BR (SL SR); the centre carries the speech of games and films
FRONT, CENTRE, LFE, REAR = 0.5, 0.35, 0.0, 0.25
WEIGHTS: dict[int, tuple[float, ...]] = {
    6: (FRONT, FRONT, CENTRE, LFE, REAR, REAR),
    8: (FRONT, FRONT, CENTRE, LFE, REAR, REAR, REAR, REAR),
}


class TestSurroundDownmixer:
    """One channel at a time, an unknown layout, and full scale."""

    FRAMES: int = 16
    LEVEL: float = 0.8

    @pytest.mark.parametrize(
        ("channels", "channel"),
        [(channels, channel) for channels in WEIGHTS for channel in range(channels)],
    )
    def test_each_channel_counts_with_its_own_weight(self, channels: int, channel: int) -> None:
        """A missing or exchanged weight changes what one speaker adds."""
        try:
            frames = np.zeros((self.FRAMES, channels), dtype=np.float32)
            frames[:, channel] = self.LEVEL
            mono = SurroundDownmixer.s_ToMono(frames)
            np.testing.assert_allclose(mono, self.LEVEL * WEIGHTS[channels][channel], atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("active", "divisor"), [((3,), 2), ((0, 2), 2), ((0, 1, 3), 3), ((0, 1, 2, 3), 4)]
    )
    def test_an_unknown_layout_is_divided_by_the_channels_with_sound(
        self, active: tuple[int, ...], divisor: int
    ) -> None:
        """Never by fewer than two, so that one loud channel does not pass at full level."""
        try:
            frames = np.zeros((self.FRAMES, 4), dtype=np.float32)
            frames[:, list(active)] = self.LEVEL
            mono = SurroundDownmixer.s_ToMono(frames)
            np.testing.assert_allclose(mono, self.LEVEL * len(active) / divisor, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("channels", [4, 6, 8])
    @pytest.mark.parametrize("level", [1.0, -1.0])
    def test_all_channels_at_full_scale_stay_in_range(self, channels: int, level: float) -> None:
        """The weights add up to more than one, so the sum is limited."""
        try:
            mono = SurroundDownmixer.s_ToMono(
                np.full((self.FRAMES, channels), level, dtype=np.float32)
            )
            assert mono.dtype == np.float32
            np.testing.assert_allclose(mono, level, atol=1e-6)
        except Exception:
            raise
        finally:
            pass
