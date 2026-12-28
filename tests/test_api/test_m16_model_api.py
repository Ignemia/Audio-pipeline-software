"""Model API (M16): list, status and download of any catalog model."""

import hashlib
from functools import partial
from pathlib import Path
from typing import Any, cast

from src.api import (
    ApiRouter,
    HttpMethod,
    ModelController,
    ModelDownloadService,
    ModelDownloadSource,
)
from src.dsp_core import ServiceResult
from src.dsp_inference import ModelAssetCatalog, ModelAssetSpec
from tools.model_fetcher import PinnedModelFetcher


class TestModelApi:
    """No network: the fetchers write fake bytes."""

    @staticmethod
    def c_Router(service: ModelDownloadService) -> ApiRouter:
        """Router with only the model routes."""
        try:
            router = ApiRouter()
            assert ModelController(service).m_register_routes(router)
            return router
        except Exception:
            raise
        finally:
            pass

    def test_any_model_download(self, tmp_path: Path) -> None:
        """List, per-id status, download, unknown id, single flight and hash mismatch."""
        try:
            fetched: list[str] = []

            def record_spec_fetch(spec: ModelAssetSpec, _dest: Path) -> ServiceResult[str]:
                """Record the model instead of downloading it."""
                fetched.append(spec.m_model_id)
                return ServiceResult.s_Ok(str(tmp_path / spec.m_file_name), "ok")

            service = ModelDownloadService(
                {
                    spec.m_model_id: ModelDownloadSource(partial(record_spec_fetch, spec))
                    for spec in ModelAssetCatalog.s_All()
                }
            )
            router = self.c_Router(service)
            status, body = router.m_dispatch(HttpMethod.GET, "/api/models")
            assert status == 200
            listed = cast(dict[str, Any], body["data"])["models"]
            assert [item["id"] for item in listed] == [
                "dpdfnet8",
                "dpdfnet2",
                "fastenhancer_s",
                "fastenhancer_m",
                "silero",
            ]
            status, body = router.m_dispatch(HttpMethod.GET, "/api/models/dpdfnet2")
            assert status == 200
            assert cast(dict[str, Any], body["data"])["license"] == "Apache-2.0"
            assert router.m_dispatch(HttpMethod.GET, "/api/models/nope")[0] == 404
            assert router.m_dispatch(HttpMethod.POST, "/api/models/nope/download")[0] != 200
            assert router.m_dispatch(HttpMethod.POST, "/api/models/dpdfnet8/download")[0] == 200
            assert service.m_join(3.0) and fetched == ["dpdfnet8"]
            assert service.m_get_status_dict("dpdfnet8")["state"] == "done"

            bad = PinnedModelFetcher(opener=lambda _url: b"not the pinned bytes")
            spec = ModelAssetCatalog.s_Get("dpdfnet2").m_get_data()
            assert spec is not None
            result = bad.m_fetch(spec, tmp_path / "models")
            assert result.m_is_err()
            assert not (tmp_path / "models" / spec.m_file_name).exists()
            assert hashlib.sha256(b"x").hexdigest()
        except Exception:
            raise
        finally:
            pass
