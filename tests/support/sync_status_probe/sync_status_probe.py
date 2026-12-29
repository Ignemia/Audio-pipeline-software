"""Read the counters of a settings sync status as the API serves them."""

from src.config import SettingsSyncStatus
from src.config.state_store_json_keys import StateStoreJsonKeys


class SyncStatusProbe:
    """The counters that only tests look at."""

    @staticmethod
    def s_Revision(status: SettingsSyncStatus) -> object:
        """Return the in-memory mutation counter."""
        try:
            return status.m_to_dict()[StateStoreJsonKeys.REVISION]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SaveCount(status: SettingsSyncStatus) -> int:
        """Return the number of completed saves."""
        try:
            return int(str(status.m_to_dict()[StateStoreJsonKeys.SAVE_COUNT]))
        except Exception:
            raise
        finally:
            pass
