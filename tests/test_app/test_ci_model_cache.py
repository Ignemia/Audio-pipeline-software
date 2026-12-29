"""CI fetches every pinned model, and drops its cache when a pin changes."""

import re
from pathlib import Path

from src.dsp_inference import ModelAssetCatalog

ROOT = Path(__file__).resolve().parents[2]

WORKFLOW = ".github/workflows/tests.yml"
# Where the workflow names the file that its model cache depends on.
CACHE_KEY = r"key: models-\$\{\{ hashFiles\('([^']+)'\) \}\}"


class TestCiModelCache:
    """Reads the workflows; nothing is downloaded."""

    def test_cache_key_hashes_the_file_with_the_pins(self) -> None:
        """A new pin must change the key, or the old model comes back from the cache."""
        try:
            keys = re.findall(CACHE_KEY, (ROOT / WORKFLOW).read_text(encoding="utf-8"))
            assert keys
            for key in keys:
                hashed = (ROOT / key).read_text(encoding="utf-8").upper()
                for spec in ModelAssetCatalog.s_All():
                    assert spec.m_sha256.upper() in hashed, spec.m_file_name
        except Exception:
            raise
        finally:
            pass

    def test_every_model_is_fetched_before_the_full_suite(self) -> None:
        """--all fails the job when a model is missing, so no model test skips unseen."""
        try:
            text = (ROOT / WORKFLOW).read_text(encoding="utf-8")
            fetch = text.find("python tools/model_fetcher/__init__.py --all\n")
            assert 0 <= fetch < text.find("python -m pytest -q -rs --cov")
        except Exception:
            raise
        finally:
            pass
