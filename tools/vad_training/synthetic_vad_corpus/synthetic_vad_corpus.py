"""Synthetic speech-like, singing-like and noise clips for pipeline smoke runs and unit tests."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.speaker_splitter import SpeakerSplitter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class SyntheticVadCorpus:
    """Harmonic bursts (speech-like), vibrato tones (singing-like) and coloured noise (negatives).

    Pipeline plumbing only: these clips say nothing about real-world accuracy.
    """

    CLIP_SECONDS: float = 4.0
    SYLLABLE_HZ: float = 3.5
    LICENCE: str = "CC0-1.0"
    SOURCE: str = "synthetic"

    def m_write(
        self, out_dir: Path, per_split: int = 2, seed: int = 3
    ) -> tuple[DatasetManifest, Path]:
        """Write voice and noise clips for all three splits; return the manifest and its path."""
        try:
            out = Path(out_dir)
            out.mkdir(parents=True, exist_ok=True)
            rng = np.random.default_rng(seed)
            manifest = DatasetManifest()
            counts = {"train": 2 * per_split, "val": per_split, "test": per_split}
            candidate = 0
            for split, wanted in counts.items():
                for _ in range(wanted):
                    candidate, speaker = self.c_NextSpeaker(candidate, split)
                    for role in (ManifestRole.SPEECH, ManifestRole.SINGING):
                        clip = self.__m_voice(role, rng)
                        self.__m_add(manifest, out, f"{role.value}_{speaker}", clip, role, speaker)
                    candidate, noise_id = self.c_NextSpeaker(candidate, split)
                    self.__m_add(
                        manifest,
                        out,
                        f"noise_{noise_id}",
                        self.__m_noise(rng),
                        ManifestRole.NOISE,
                        noise_id,
                    )
            path = out / "manifest.json"
            manifest.m_save(path)
            return manifest, path
        except Exception as exc:
            raise RuntimeError(f"Synthetic corpus failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_NextSpeaker(start: int, split: str) -> tuple[int, str]:
        """Find the next speaker id whose stable hash falls into the wanted split."""
        try:
            i = start
            while SpeakerSplitter.s_SplitOf(f"spk{i}") != split:
                i += 1
            return i + 1, f"spk{i}"
        except Exception:
            return start + 1, f"spk{start}"
        finally:
            pass

    def __m_add(
        self,
        manifest: DatasetManifest,
        out: Path,
        name: str,
        clip: np.ndarray,
        role: ManifestRole,
        speaker: str,
    ) -> bool:
        """Write one WAV file and register it."""
        try:
            path = out / f"{name}.wav"
            wavfile.write(path, VadTrainingConstants.SAMPLE_RATE, (clip * 32000.0).astype(np.int16))
            return manifest.m_add(
                ManifestEntry(str(path), self.SOURCE, self.LICENCE, role, speaker, "synthetic")
            )
        except Exception:
            return False
        finally:
            pass

    def __m_voice(self, role: ManifestRole, rng: np.random.Generator) -> np.ndarray:
        """One clip: syllable-gated harmonics (speech) or a steady vibrato tone (singing)."""
        try:
            n = int(self.CLIP_SECONDS * VadTrainingConstants.SAMPLE_RATE)
            t = np.arange(n) / VadTrainingConstants.SAMPLE_RATE
            singing = role == ManifestRole.SINGING
            f0 = rng.uniform(200.0, 450.0) if singing else rng.uniform(95.0, 220.0)
            vibrato = 6.0 * np.sin(2 * np.pi * 5.5 * t) if singing else 0.0
            phase = 2 * np.pi * np.cumsum(f0 + vibrato) / VadTrainingConstants.SAMPLE_RATE
            sig = sum(np.sin(h * phase) / h for h in range(1, 12))
            if singing:
                gate = np.ones(n)
            else:
                gate = (np.sin(2 * np.pi * self.SYLLABLE_HZ * t + rng.uniform(0, 6)) > 0.1) * 1.0
                gate *= np.clip(np.convolve(gate, np.ones(160) / 160, mode="same") * 1.5, 0, 1)
            clip = 0.35 * sig / 3.0 * gate + 0.003 * rng.standard_normal(n)
            return np.clip(clip, -1.0, 1.0).astype(np.float32)
        except Exception:
            silent_samples = int(self.CLIP_SECONDS * VadTrainingConstants.SAMPLE_RATE)
            return np.zeros(silent_samples, dtype=np.float32)
        finally:
            pass

    def __m_noise(self, rng: np.random.Generator) -> np.ndarray:
        """Brown-ish noise with a few clicks (hard negatives for a speech detector)."""
        try:
            n = int(self.CLIP_SECONDS * VadTrainingConstants.SAMPLE_RATE)
            noise = np.cumsum(rng.standard_normal(n))
            noise -= np.convolve(noise, np.ones(800) / 800, mode="same")
            noise = 0.2 * noise / (np.max(np.abs(noise)) + 1e-9)
            for at in rng.integers(0, n - 200, 5):
                noise[at : at + 120] += rng.standard_normal(120) * 0.3
            return np.clip(noise, -1.0, 1.0).astype(np.float32)
        except Exception:
            silent_samples = int(self.CLIP_SECONDS * VadTrainingConstants.SAMPLE_RATE)
            return np.zeros(silent_samples, dtype=np.float32)
        finally:
            pass
