"""Finds the local training data and seals the test set; scoped to FormantTrainingCli."""

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.formant_scene_mixer.utils import (
    SONGS,
    WHISPERS,
    Formant_Default_Loader,
    Formant_Split_Of,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.speaker_band_labeler import SpeakerBandLabeler
from tools.vad_training.word_alignment_reader import WordAlignmentReader

CC_BY_4: str = "CC-BY-4.0"
ALIGNMENT_PARTS: tuple[str, ...] = ("train-clean-100", "dev-clean", "test-clean")
AMBIENT_LABELS: frozenset[str] = frozenset(
    {"Rain", "Wind", "Mechanical_fan", "Traffic_noise_and_roadway_noise", "Engine", "Fire",
     "Stream"}
)
WHISPER_LABEL: str = "Whispering"
SINGING_LABEL: str = "Singing"
WHISPER_SOURCE: str = "source.json"  # {"name", "licence", "author"} of one set of recordings
VOICE_LABELS: frozenset[str] = frozenset(
    {"Human_voice", "Speech", SINGING_LABEL, "Male_speech_and_man_speaking",
     "Female_speech_and_woman_speaking", "Child_speech_and_kid_speaking"}
)


def Formant_Licence_Of(url: str) -> str:
    """Map a Creative Commons licence address to the manifest's licence name."""
    try:
        if "publicdomain/zero" in url:
            return "CC0-1.0"
        if "licenses/by/3.0" in url:
            return "CC-BY-3.0"
        if "licenses/by/" in url:
            return CC_BY_4
        return "other"
    except Exception as exc:
        return AppLog.s_Handled(exc, "other")
    finally:
        pass


def Formant_Librispeech_Entries(data_dir: Path) -> list[ManifestEntry]:
    """One entry per extracted utterance, grouped by speaker."""
    try:
        entries = []
        for part in ("train", "dev", "test"):
            for path in sorted((data_dir / "librispeech" / part).glob("*/*.flac")):
                entries.append(
                    ManifestEntry(
                        path.as_posix(), "librispeech", CC_BY_4, ManifestRole.SPEECH,
                        f"libri-{path.parent.name}", "", VocalStyle.NORMAL,
                    )
                )
        return entries
    except Exception as exc:
        raise RuntimeError(f"LibriSpeech scan failed: {exc}") from exc
    finally:
        pass


def Formant_Fsd50k_Entries(data_dir: Path) -> list[ManifestEntry]:
    """Whispers, singing, ambient noise, object sounds and music, with each clip's licence."""
    try:
        root = data_dir / "fsd50k"
        picked = {p["id"] for p in json.loads((root / "picked.json").read_text())}
        music = {p["id"] for p in json.loads((root / "picked_music.json").read_text())}
        excluded: set[str] = set()
        esc_table = data_dir / "esc50/ESC-50-master/meta/esc50.csv"
        if esc_table.is_file():
            with open(esc_table, encoding="utf-8") as handle:
                excluded = {row["src_file"] for row in csv.DictReader(handle)}
        entries = []
        for split in ("dev", "eval"):
            info = json.loads(
                (root / f"{split}_clips_info_FSD50K.json").read_text(encoding="utf-8")
            )
            with open(root / f"{split}.csv", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            for row in rows:
                name = row["fname"]
                path = root / split / f"{name}.wav"
                if not path.is_file() or name in excluded:
                    continue
                labels = set(row["labels"].split(","))
                licence = Formant_Licence_Of(info[name]["license"])
                role, style = None, VocalStyle.UNSPECIFIED
                if WHISPER_LABEL in labels:
                    role, style = ManifestRole.SPEECH, VocalStyle.WHISPER
                elif SINGING_LABEL in labels:
                    role = ManifestRole.SINGING
                elif labels & VOICE_LABELS:
                    continue
                elif name in music:
                    role = ManifestRole.MUSIC
                elif labels & AMBIENT_LABELS:
                    role = ManifestRole.NOISE
                elif name in picked:
                    role = ManifestRole.EVENT
                if role is not None:
                    uploader = info[name].get("uploader", "")
                    author = f"{uploader} (Freesound {name})"
                    voice = role in (ManifestRole.SPEECH, ManifestRole.SINGING)
                    speaker = f"freesound-{uploader}" if voice else ""
                    entries.append(
                        ManifestEntry(
                            path.as_posix(), "fsd50k", licence, role, speaker, author, style
                        )
                    )
        return entries
    except Exception as exc:
        raise RuntimeError(f"FSD50K scan failed: {exc}") from exc
    finally:
        pass


def Formant_Whisper_Entries(data_dir: Path) -> list[ManifestEntry]:
    """Whispers and singing under <folder>/<source>/<train or dev>/<speaker>/, whole speakers.

    Sources of one set, such as vocalset-songs and vocalset-exercises, share their singers.
    """
    try:
        entries = []
        notes = [note for folder in (WHISPERS, SONGS)
                 for note in sorted((data_dir / folder).glob(f"*/{WHISPER_SOURCE}"))]
        for note in notes:
            sung = note.parent.parent.name == SONGS
            role = ManifestRole.SINGING if sung else ManifestRole.SPEECH
            style = VocalStyle.UNSPECIFIED if sung else VocalStyle.WHISPER
            people = note.parent.name.split("-")[0]
            about = json.loads(note.read_text(encoding="utf-8"))
            for path in sorted(note.parent.glob("*/*/*.flac")):
                entries.append(
                    ManifestEntry(
                        path.as_posix(), about["name"], about["licence"], role,
                        f"{people}-{path.parent.name}", about["author"], style,
                    )
                )
        return entries
    except Exception as exc:
        raise RuntimeError(f"whisper scan failed: {exc}") from exc
    finally:
        pass


def Formant_Collect_Entries(data_dir: Path) -> list[ManifestEntry]:
    """Every non-sealed clip the tools may use."""
    try:
        entries = Formant_Librispeech_Entries(data_dir) + Formant_Fsd50k_Entries(data_dir)
        entries += Formant_Whisper_Entries(data_dir)
        for path in sorted((data_dir / "musan/noise").rglob("*.wav")):
            entries.append(
                ManifestEntry(path.as_posix(), "musan", CC_BY_4, ManifestRole.NOISE)
            )
        return [e for e in entries if Formant_Split_Of(e.m_path) != "sealed"]
    except Exception as exc:
        raise RuntimeError(f"data scan failed: {exc}") from exc
    finally:
        pass


def Formant_Collect_Responses(data_dir: Path) -> list[str]:
    """Room response files."""
    try:
        return sorted(path.as_posix() for path in (data_dir / "rirs").rglob("*.wav"))
    except Exception as exc:
        return AppLog.s_Handled(exc, [])
    finally:
        pass


def Formant_Load_Words(data_dir: Path) -> dict[str, list[tuple[float, float]]]:
    """Word times of every LibriSpeech utterance used, cached as JSON."""
    try:
        cache = data_dir / "librispeech/words.json"
        if cache.is_file():
            return json.loads(cache.read_text())
        reader, words = WordAlignmentReader(), {}
        with zipfile.ZipFile(data_dir / "dl/librispeech_alignments.zip") as archive:
            for name in archive.namelist():
                if name.endswith(".TextGrid") and any(p in name for p in ALIGNMENT_PARTS):
                    text = archive.read(name).decode("utf-8", "ignore")
                    words[Path(name).stem] = reader.m_read(text)
        cache.write_text(json.dumps(words))
        return words
    except Exception as exc:
        raise RuntimeError(f"alignments unreadable: {exc}") from exc
    finally:
        pass


def Formant_Speaker_Bands(
    entries: list[ManifestEntry], words: dict[str, list[tuple[float, float]]]
) -> dict[str, np.ndarray]:
    """Target bands of every speaker from a few of their clean utterances."""
    try:
        by_speaker: dict[str, list[ManifestEntry]] = {}
        for entry in entries:
            if entry.m_source == "librispeech":
                by_speaker.setdefault(entry.m_speaker_id, []).append(entry)
        labeler, reader = SpeakerBandLabeler(), WordAlignmentReader()
        bands = {}
        for speaker, clips in sorted(by_speaker.items()):
            material = []
            for entry in clips[: K.SPEAKER_UTTERANCES]:
                audio = Formant_Default_Loader(entry.m_path)
                spans = words.get(Path(entry.m_path).stem, [])
                marks = reader.m_label_frames(spans, audio.shape[0] // K.HOP_SAMPLES)
                material.append((audio, marks))
            result = labeler.m_label(labeler.m_tracks(material))
            data = result.m_get_data()
            if result.m_is_ok() and data is not None:
                bands[speaker] = data
        return bands
    except Exception as exc:
        raise RuntimeError(f"speaker labelling failed: {exc}") from exc
    finally:
        pass


def Formant_Seal(data_dir: Path) -> int:
    """Record the sealed test files with their SHA-256 so later changes are visible."""
    try:
        files = sorted(p for p in (data_dir / "sealed").rglob("*") if p.is_file())
        listing = {}
        for path in files:
            digest = hashlib.sha256()
            with open(path, "rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
            listing[path.relative_to(data_dir).as_posix()] = digest.hexdigest()
        (data_dir / "sealed_manifest.json").write_text(json.dumps(listing, indent=0))
        return len(listing)
    except Exception as exc:
        raise RuntimeError(f"sealing failed: {exc}") from exc
    finally:
        pass
