"""The CI cache of the speech model is dropped when the pinned model changes."""

import re
from pathlib import Path

from src.dsp_inference import ModelAssetCatalog, ModelAssetId

ROOT = Path(__file__).resolve().parents[2]


class TestCiModelCache:
    """Reads the workflow; nothing is downloaded."""

    def test_cache_key_hashes_the_file_with_the_pin(self) -> None:
        """A new pin must change the key, or the old model comes back from the cache."""
        try:
            workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            keys = re.findall(r"key: silero-vad-\$\{\{ hashFiles\('([^']+)'\) \}\}", workflow)
            assert len(keys) == 1
            pin = ModelAssetCatalog.s_Get(ModelAssetId.SILERO.value).m_get_data()
            assert pin is not None
            hashed = (ROOT / keys[0]).read_text(encoding="utf-8")
            assert pin.m_sha256 in hashed.upper()
        except Exception:
            raise
        finally:
            pass
