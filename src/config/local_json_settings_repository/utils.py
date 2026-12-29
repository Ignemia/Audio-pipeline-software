"""Atomic text write, copy notes and equalizer check for LocalJsonSettingsRepository."""

from pathlib import Path

from src.common import AtomicFileWriter
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeIds, ServiceResult
from src.dsp_nodes.eq import EqParameterRules


def Config_Describe_Copy(kept: ServiceResult[str], made: str, failed: str) -> str:
    """Return the sentence for the user about a copy of the settings file."""
    try:
        name = kept.m_get_data()
        if kept.m_is_err() or name is None:
            return failed
        return made.format(name=name)
    except Exception:
        return failed
    finally:
        pass


def Config_Join_Notes(*notes: str) -> str:
    """Return the sentences for the user as one text, without the empty ones."""
    try:
        return " ".join(note for note in notes if note)
    except Exception as exc:
        raise RuntimeError("Failed to join the notes for the user") from exc
    finally:
        pass


def Config_Is_Eq_Usable(document: UserSettingsDocument) -> bool:
    """Return False when the eq node would refuse the saved equalizer values."""
    try:
        equalizer = document.m_get_nodes().get(NodeIds.EQ)
        if equalizer is None:
            return True
        return EqParameterRules.c_CheckConsistency(equalizer.m_get_params()).m_is_ok()
    except Exception:
        return False
    finally:
        pass


def Config_Write_Atomic_Text(temp_path: Path, target_path: Path, payload_text: str) -> bool:
    """Write text to temp_path, which then replaces target_path in one step."""
    try:
        payload = payload_text.encode(StorageConstants.UTF8_ENCODING)
        return AtomicFileWriter.s_Write(target_path, payload, temp_path)
    except OSError:
        raise
    finally:
        pass

