"""Synthetic speech-like, singing-like and noise clips for pipeline smoke runs and unit tests."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import DatasetSplit, ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.speaker_splitter import SpeakerSplitter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class SyntheticVadCorpus:
    """Harmonic bursts (speech-like), vibrato tones (singing-like) and coloured noise (negatives).

    Pipeline plumbing only: these clips say nothing about real-world accuracy.
    """

    LICENCE: str = "CC0-1.0"
    SOURCE: str = "synthetic"

    def m_write(self, out_dir: Path, per_split: int = 2) -> DatasetManifest:
        """Write voice and noise clips for all three splits and manifest.json."""
        try:
            out = Path(out_dir)
            out.mkdir(parents=True, exist_ok=True)
            rng = np.random.default_rng(VadTrainingConstants.SYNTH_SEED)
            manifest = DatasetManifest()
            counts = {
                DatasetSplit.TRAIN: 2 * per_split,
                DatasetSplit.VALIDATION: per_split,
                DatasetSplit.TEST: per_split,
            }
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
            manifest.m_save(out / "manifest.json")
            return manifest
        except Exception as exc:
            raise RuntimeError(f"Synthetic corpus failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_NextSpeaker(start: int, split: DatasetSplit) -> tuple[int, str]:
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
            recipe = VadTrainingConstants
            path = out / f"{name}.wav"
            samples = (clip * recipe.SYNTH_PCM_SCALE).astype(np.int16)
            wavfile.write(path, recipe.SAMPLE_RATE, samples)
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
            recipe = VadTrainingConstants
            n = int(recipe.SYNTH_CLIP_SECONDS * recipe.SAMPLE_RATE)
            t = np.arange(n) / recipe.SAMPLE_RATE
            singing = role == ManifestRole.SINGING
            sung, spoken = recipe.SYNTH_SUNG_F0_HZ, recipe.SYNTH_SPOKEN_F0_HZ
            f0 = rng.uniform(*(sung if singing else spoken))
            swing = np.sin(2 * np.pi * recipe.SYNTH_VIBRATO_RATE_HZ * t)
            vibrato = recipe.SYNTH_VIBRATO_DEPTH_HZ * swing if singing else 0.0
            phase = 2 * np.pi * np.cumsum(f0 + vibrato) / recipe.SAMPLE_RATE
            sig = sum(np.sin(h * phase) / h for h in range(1, recipe.SYNTH_HARMONICS + 1))
            if singing:
                gate = np.ones(n)
            else:
                offset = rng.uniform(0, recipe.SYNTH_SYLLABLE_PHASE_MAX)
                syllables = np.sin(2 * np.pi * recipe.SYNTH_SYLLABLE_HZ * t + offset)
                gate = (syllables > recipe.SYNTH_SYLLABLE_THRESHOLD) * 1.0
                ramp = recipe.SYNTH_GATE_RAMP_SAMPLES
                edges = np.convolve(gate, np.ones(ramp) / ramp, mode="same")
                gate *= np.clip(edges * recipe.SYNTH_GATE_RAMP_GAIN, 0, 1)
            voice = recipe.SYNTH_VOICE_GAIN * sig / recipe.SYNTH_HARMONIC_NORM * gate
            clip = voice + recipe.SYNTH_HISS_GAIN * rng.standard_normal(n)
            return np.clip(clip, -1.0, 1.0).astype(np.float32)
        except Exception:
            seconds = VadTrainingConstants.SYNTH_CLIP_SECONDS
            return np.zeros(int(seconds * VadTrainingConstants.SAMPLE_RATE), dtype=np.float32)
        finally:
            pass

    def __m_noise(self, rng: np.random.Generator) -> np.ndarray:
        """Brown-ish noise with a few clicks (hard negatives for a speech detector)."""
        try:
            recipe = VadTrainingConstants
            n = int(recipe.SYNTH_CLIP_SECONDS * recipe.SAMPLE_RATE)
            noise = np.cumsum(rng.standard_normal(n))
            drift = recipe.SYNTH_DRIFT_SAMPLES
            noise -= np.convolve(noise, np.ones(drift) / drift, mode="same")
            loudest = np.max(np.abs(noise)) + recipe.SYNTH_NOISE_FLOOR
            noise = recipe.SYNTH_NOISE_PEAK * noise / loudest
            length = recipe.SYNTH_NOISE_CLICK_SAMPLES
            last = n - recipe.SYNTH_NOISE_CLICK_MARGIN
            for at in rng.integers(0, last, recipe.SYNTH_NOISE_CLICKS):
                click = rng.standard_normal(length)
                noise[at : at + length] += click * recipe.SYNTH_NOISE_CLICK_GAIN
            return np.clip(noise, -1.0, 1.0).astype(np.float32)
        except Exception:
            seconds = VadTrainingConstants.SYNTH_CLIP_SECONDS
            return np.zeros(int(seconds * VadTrainingConstants.SAMPLE_RATE), dtype=np.float32)
        finally:
            pass
