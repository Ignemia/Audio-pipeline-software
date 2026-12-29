"""CI fetches every pinned model, and drops its cache when a pin changes."""

import re
from pathlib import Path

from src.dsp_inference import ModelAssetCatalog

ROOT = Path(__file__).resolve().parents[2]

# Where each CI file names the file that its model cache depends on.
CACHE_KEYS = (
    (".github/workflows/tests.yml", r"key: models-\$\{\{ hashFiles\('([^']+)'\) \}\}"),
    (".gitlab-ci.yml", r"key:\n +files:\n +- (\S+)"),
)


class TestCiModelCache:
    """Reads the workflows; nothing is downloaded."""

    def test_cache_key_hashes_the_file_with_the_pins(self) -> None:
        """A new pin must change the key, or the old model comes back from the cache."""
        try:
            for name, pattern in CACHE_KEYS:
                keys = re.findall(pattern, (ROOT / name).read_text(encoding="utf-8"))
                assert len(keys) == 1, name
                hashed = (ROOT / keys[0]).read_text(encoding="utf-8").upper()
                for spec in ModelAssetCatalog.s_All():
                    assert spec.m_sha256.upper() in hashed, spec.m_file_name
        except Exception:
            raise
        finally:
            pass

    def test_every_model_is_fetched_before_the_full_suite(self) -> None:
        """--all fails the job when a model is missing, so no model test skips unseen."""
        try:
            for name, _pattern in CACHE_KEYS:
                text = (ROOT / name).read_text(encoding="utf-8")
                fetch = text.find("python tools/model_fetcher/__init__.py --all\n")
                assert 0 <= fetch < text.find("python -m pytest -q -rs --cov"), name
        except Exception:
            raise
        finally:
            pass
