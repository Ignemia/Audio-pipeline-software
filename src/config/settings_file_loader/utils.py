"""Notes for the user, joined for SettingsFileLoader."""


def Config_Join_Notes(*notes: str) -> str:
    """Return the sentences for the user as one text, without the empty ones."""
    try:
        return " ".join(note for note in notes if note)
    except Exception as exc:
        raise RuntimeError("Failed to join the notes for the user") from exc
    finally:
        pass
