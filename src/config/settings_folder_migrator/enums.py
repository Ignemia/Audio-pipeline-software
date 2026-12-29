"""Enumerations of the settings folder move."""

from enum import Enum


class FolderMovePlan(Enum):
    """What the two folders call for, before anything is written."""

    NOTHING = "nothing"
    MARK_ONLY = "mark_only"
    COPY = "copy"
    OLD_UNREADABLE = "old_unreadable"
    NEW_UNREADABLE = "new_unreadable"


class FolderMoveOutcome(Enum):
    """What the move did; only OLD_FOLDER_STAYS means that the old folder is used on."""

    NOTHING_TO_DO = "nothing_to_do"
    NOT_MARKED = "not_marked"
    COPIED = "copied"
    COPIED_NOT_MARKED = "copied_not_marked"
    OLD_FOLDER_STAYS = "old_folder_stays"
    NEW_FOLDER_UNREADABLE = "new_folder_unreadable"
