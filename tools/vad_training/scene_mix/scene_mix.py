"""Which of the prepared scenes a network trains with."""

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind


@dataclass(frozen=True)
class SceneMix:
    """Shares of scenes, in percent, by the voice that a scene begins with; noise has no voice.

    Without shares all scenes are used as they were prepared. When a share needs more scenes than
    there are, scenes are used several times. The scenes for judging never change, so results
    stay comparable.
    """

    m_noise: float = 0.0
    m_speech: float = 0.0
    m_whisper: float = 0.0
    m_singing: float = 0.0
    m_scenes: int = 0  # how many, 0 = as many as were prepared

    NAMES = ("noise", "speech", "whisper", "singing")
    LEAST = 100
    MOST = 30_000
    SEED = 7

    def __post_init__(self) -> bool:
        """Refuse what is no mix."""
        try:
            shares = self.m_shares()
            if any(share < 0.0 or share > 100.0 for share in shares):
                raise ValueError("Shares: must be from 0 to 100 %")
            if any(shares) and abs(sum(shares) - 100.0) > 0.5:
                raise ValueError(f"Shares: together they must be 100 %, not {sum(shares):g} %")
            if self.m_scenes and not self.LEAST <= self.m_scenes <= self.MOST:
                raise ValueError(f"Scenes: must be 0, or from {self.LEAST} to {self.MOST}")
            return True
        except ValueError:
            raise
        finally:
            pass

    def m_shares(self) -> tuple[float, ...]:
        """Return the shares by VoiceKind."""
        try:
            return self.m_noise, self.m_speech, self.m_whisper, self.m_singing
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Kinds(labels: np.ndarray) -> np.ndarray:
        """Return for every scene (scenes, hops) the VoiceKind that it begins with."""
        try:
            voiced = labels > 0
            first = labels[np.arange(labels.shape[0]), voiced.argmax(axis=1)]
            return np.where(voiced.any(axis=1), first, 0).astype(np.int64)
        except Exception as exc:
            raise ValueError(f"no scenes: {exc}") from exc
        finally:
            pass

    def m_pick(self, labels: np.ndarray) -> np.ndarray | None:
        """Return the numbers of the scenes to use, or None for all of them."""
        try:
            shares, count = self.m_shares(), self.m_scenes or labels.shape[0]
            if not any(shares) and count >= labels.shape[0]:
                return None
            dice, kinds = np.random.default_rng(self.SEED), self.s_Kinds(labels)
            if not any(shares):
                return np.sort(dice.permutation(labels.shape[0])[:count])
            picked = []
            for kind, share in zip(VoiceKind, shares, strict=True):
                there = np.flatnonzero(kinds == int(kind))
                wanted = round(count * share / 100.0)
                if wanted and not there.size:
                    raise ValueError(f"no scenes with {kind.name.lower()} were prepared")
                if wanted:
                    whole, rest = divmod(wanted, there.size)
                    picked += [there] * whole + [dice.permutation(there)[:rest]]
            return np.sort(np.concatenate(picked))
        except ValueError:
            raise
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Return the values for a file."""
        try:
            return {name.removeprefix("m_"): value for name, value in asdict(self).items()}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "SceneMix":
        """Return the mix of a file; raises ValueError when it is none."""
        try:
            shares = [float(raw.get(name, 0.0)) for name in SceneMix.NAMES]
            return SceneMix(*shares, m_scenes=int(raw.get("scenes", 0)))
        except (TypeError, AttributeError) as exc:
            raise ValueError(f"not a mix: {exc}") from exc
        finally:
            pass
