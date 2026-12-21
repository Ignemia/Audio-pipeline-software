"""Synthetic clips, manifests and vowels for the formant training tool tests."""

import numpy as np

from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.manifest_entry import ManifestEntry

RATE: int = 16000


class FormantTrainingFixtures:
    """Everything in memory, so the tests run without any downloaded data."""

    @staticmethod
    def s_Vowel(
        formants: tuple[float, ...], pitch_hz: float, seconds: float
    ) -> np.ndarray:
        """Return a glottal pulse train through one resonator per formant."""
        try:
            count = int(seconds * RATE)
            source = np.zeros(count)
            source[:: int(RATE / pitch_hz)] = 1.0
            out = source
            widths = (60.0, 90.0, 120.0, 175.0, 250.0)[: len(formants)]
            for frequency, bandwidth in zip(formants, widths, strict=True):
                radius = np.exp(-np.pi * bandwidth / RATE)
                angle = 2.0 * np.pi * frequency / RATE
                feedback_1, feedback_2 = 2.0 * radius * np.cos(angle), -(radius**2)
                filtered = np.zeros(count)
                for index in range(count):
                    previous = filtered[index - 1] if index >= 1 else 0.0
                    earlier = filtered[index - 2] if index >= 2 else 0.0
                    filtered[index] = out[index] + feedback_1 * previous + feedback_2 * earlier
                out = filtered
            return (0.3 * out / np.max(np.abs(out))).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Clips() -> dict[str, np.ndarray]:
        """Return path -> audio for speech, noise, music, events, whisper and a sealed clip."""
        try:
            rng = np.random.default_rng(7)
            time_axis = np.arange(3 * RATE) / RATE
            clips: dict[str, np.ndarray] = {}
            for speaker in ("a", "b"):
                for number in range(2):
                    path = f"data/librispeech/train/{speaker}/{speaker}-{number}.flac"
                    tone = 0.2 * np.sin(2 * np.pi * (300 + 40 * number) * time_axis)
                    clips[path] = tone.astype(np.float32)
            clips["data/librispeech/dev/c/c-0.flac"] = clips["data/librispeech/train/a/a-0.flac"]
            clips["data/musan/noise/train_noise_0.wav"] = (
                0.1 * rng.standard_normal(12 * RATE)
            ).astype(np.float32)
            burst = np.zeros(RATE, dtype=np.float32)
            burst[:800] = 0.5 * rng.standard_normal(800)
            clips["data/fsd50k/dev/11.wav"] = burst
            clips["data/fsd50k/dev/12.wav"] = burst[::-1].copy()
            clips["data/fsd50k/dev/13.wav"] = (0.05 * rng.standard_normal(2 * RATE)).astype(
                np.float32
            )
            clips["data/sealed/fsd50k/99.wav"] = burst
            return clips
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Entries() -> list[ManifestEntry]:
        """Return manifest rows for the synthetic clips, plus a non-releasable whisper."""
        try:
            entries = []
            for path in FormantTrainingFixtures.s_Clips():
                if "librispeech" in path:
                    speaker = path.split("/")[-2]
                    entries.append(
                        ManifestEntry(
                            path, "librispeech", "CC-BY-4.0", ManifestRole.SPEECH,
                            f"libri-{speaker}", "", VocalStyle.NORMAL,
                        )
                    )
                elif "musan" in path:
                    entries.append(ManifestEntry(path, "musan", "CC-BY-4.0", ManifestRole.NOISE))
                elif path.endswith("13.wav"):
                    entries.append(ManifestEntry(path, "fsd50k", "CC0-1.0", ManifestRole.MUSIC))
                else:
                    entries.append(ManifestEntry(path, "fsd50k", "CC0-1.0", ManifestRole.EVENT))
            entries.append(
                ManifestEntry(
                    "data/fsd50k/dev/14.wav", "fsd50k", "other", ManifestRole.EVENT
                )
            )
            return entries
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Words() -> dict[str, list[tuple[float, float]]]:
        """Return word times: the whole of every speech clip."""
        try:
            return {name: [(0.0, 3.0)] for name in ("a-0", "a-1", "b-0", "b-1", "c-0")}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Bands() -> dict[str, np.ndarray]:
        """Return fixed target bands per speaker."""
        try:
            bands = np.array(
                [[300.0, 300.0], [1200.0, 800.0], [2400.0, 700.0], [3400.0, 600.0], [4300.0, 700.0]]
            )
            return {"libri-a": bands, "libri-b": bands * 1.05, "libri-c": bands}
        except Exception:
            raise
        finally:
            pass
