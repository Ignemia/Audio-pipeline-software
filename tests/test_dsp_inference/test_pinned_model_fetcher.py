"""PinnedModelFetcher: nothing is installed without its licence (T-13001D-14)."""

from pathlib import Path

from src.dsp_inference import ModelAssetCatalog, ModelAssetId, PinnedModelFetcher


class TestPinnedModelFetcher:
    """The fetch of a pinned model file and its licence."""

    def test_licence_failure_installs_nothing_and_stays_retryable(self, tmp_path: Path) -> None:
        """The licence is fetched first, so no model is installed without it."""
        try:
            urls: list[str] = []

            def opener(url: str) -> bytes:
                """Time out on the licence."""
                urls.append(url)
                raise OSError("timeout")

            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO).m_get_data()
            assert spec is not None
            res = PinnedModelFetcher(opener).m_fetch(spec, tmp_path)
            assert res.m_is_err() and urls == [spec.m_license_url]
            assert list(tmp_path.iterdir()) == []
        except Exception:
            raise
        finally:
            pass
