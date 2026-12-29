"""Limits, JSON keys and messages of the own and hidden equalizer presets."""

from src.dsp_nodes.eq import EqParamKeys


class EqPresetLibraryConstants:
    """Limits, JSON keys and messages of the own and hidden equalizer presets."""

    MAX_OWN: int = 50
    MIN_TITLE_CHARS: int = 1
    MAX_TITLE_CHARS: int = 40
    MAX_ID_CHARS: int = 40
    RESERVED_TITLES: tuple[str, ...] = ("Custom",)  # besides the built-in titles
    REFUSED_TITLE_CATEGORIES: tuple[str, ...] = ("Cc", "Cs")  # control and lone surrogate
    OWN_ID_PREFIX: str = "p-"
    OWN_ID_PATTERN: str = rf"[a-z0-9-]{{1,{MAX_ID_CHARS}}}"
    ACTIVE_OWN_PREFIX: str = "own:"
    # These describe one curve together: all of them fit, or none can be used.
    BAND_KEYS: tuple[str, ...] = (
        EqParamKeys.BAND_COUNT,
        EqParamKeys.FREQUENCIES,
        EqParamKeys.GAINS,
        EqParamKeys.SLOPES,
        EqParamKeys.SLOPE_MANUAL,
    )
    CURVE_KEYS: tuple[str, ...] = (*BAND_KEYS, EqParamKeys.CURVE_TYPE)

    KEY_FREQUENCIES: str = "frequencies"
    KEY_PRESETS: str = "presets"
    KEY_OWN: str = "own"
    KEY_HIDDEN: str = "hidden"
    KEY_ID: str = "id"
    KEY_TITLE: str = "title"
    KEY_NOTE: str = "note"
    KEY_CURVE: str = "curve"
    KEY_CURVES: str = "curves"
    KEY_SAVED_ID: str = "saved_id"

    MSG_LISTED: str = "Equalizer presets"
    MSG_SAVED: str = "Preset saved"
    MSG_CHANGED: str = "Preset changed"
    MSG_DELETED: str = "Preset deleted"
    MSG_UNKNOWN_ID: str = "Equalizer preset not found"
    MSG_LIST_FAILED: str = "Preset list failed"
    MSG_SAVE_FAILED: str = "Preset save failed"
    MSG_CHANGE_FAILED: str = "Preset change failed"
    MSG_DELETE_FAILED: str = "Preset delete failed"
    MSG_TITLE_TEXT: str = "The preset name must be text"
    MSG_TITLE_LENGTH: str = (
        f"The preset name must have {MIN_TITLE_CHARS} to {MAX_TITLE_CHARS} characters"
    )
    MSG_TITLE_CHARS: str = "The preset name cannot hold control characters"
    MSG_TITLE_TAKEN: str = "Another preset already has this name"
    MSG_LIMIT: str = f"You can keep at most {MAX_OWN} own presets; delete one first"
    MSG_CURVE_KEYS: str = (
        "A preset curve needs exactly bandCount, frequencies, gains, slopes, slopeManual "
        "and curveType"
    )
    MSG_ENTRY: str = "An own preset must be an object with id, title and curve"
    MSG_ID: str = (
        f"An own preset id must be 1 to {MAX_ID_CHARS} lower-case letters, digits or hyphens "
        "and not the id of a built-in preset"
    )
    MSG_DUPLICATE_ID: str = "Another own preset already has this id"
    MSG_HIDDEN_FLAG: str = "hidden must be true or false"
    MSG_FLAT_VISIBLE: str = "The Flat preset cannot be hidden"
    MSG_RENAME_BUILTIN: str = "Only your own presets can be renamed"
    MSG_DELETE_BUILTIN: str = "Built-in presets cannot be deleted; hide them instead"
    MSG_NO_CHANGE: str = "Send a new title, hidden, or both, and nothing else"
    MSG_SAVE_BODY: str = "Send a title and a curve, and nothing else"
    MSG_SECTION: str = "The preset library must be an object"
    MSG_LIST: str = "Expected a list"
    MSG_UNKNOWN_KEY: str = "Unrecognised key in the preset library"
    MSG_UNKNOWN_HIDDEN: str = "Not a built-in preset that can be hidden"
