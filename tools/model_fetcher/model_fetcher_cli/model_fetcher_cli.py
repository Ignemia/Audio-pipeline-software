"""Command line of the pinned model downloads: check, open, fetch what is missing or by id."""

import sys
from collections.abc import Callable

from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    OnnxSessionHost,
    PinnedModelFetcher,
)


class ModelFetcherCli:
    """Prints what it does and returns the exit codes setup reads."""

    EXIT_READY: int = 0
    EXIT_REQUIRED_MISSING: int = 1  # the speech model: setup cannot do without it
    EXIT_OPTIONAL_MISSING: int = 3  # AI denoise models: the app can download them later
    BYTES_PER_DECIMAL_MB: int = 1_000_000

    @staticmethod
    def s_Check() -> int:
        """CLI: name the models still to download; never touches the network."""
        try:
            missing = PinnedModelFetcher.s_Missing()
            for spec in missing:
                print(f"Missing or wrong hash: {spec.m_file_name}")
            if missing:
                return ModelFetcherCli.EXIT_REQUIRED_MISSING
            return ModelFetcherCli.EXIT_READY
        except Exception as exc:
            print(f"Model check failed: {exc}", file=sys.stderr)
            return ModelFetcherCli.EXIT_REQUIRED_MISSING
        finally:
            pass

    @staticmethod
    def s_Verify() -> int:
        """CLI: open the verified speech model as the app does; the output names the reason."""
        host: OnnxSessionHost | None = None
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO).m_get_data()
            if spec is None:
                raise ValueError(f"{ModelAssetId.SILERO} is not in the catalog")
            found = ModelAssetLocator().m_resolve(spec)
            path = found.m_get_data()
            if found.m_is_err() or not path:
                print(found.m_get_message(), file=sys.stderr)
                return ModelFetcherCli.EXIT_REQUIRED_MISSING
            host = OnnxSessionHost()
            loaded = host.m_load(path)
            if loaded.m_is_err():
                print(loaded.m_get_message(), file=sys.stderr)
                return ModelFetcherCli.EXIT_REQUIRED_MISSING
            print(f"onnxruntime opens {path}")
            return ModelFetcherCli.EXIT_READY
        except Exception as exc:
            print(f"Opening the speech model failed: {exc}", file=sys.stderr)
            return ModelFetcherCli.EXIT_REQUIRED_MISSING
        finally:
            if host is not None:
                host.m_unload()

    @staticmethod
    def s_FetchMissing(opener: Callable[[str], bytes] | None = None) -> int:
        """CLI: download every catalog model that is not verified yet, licence text first."""
        try:
            status = ModelFetcherCli.EXIT_READY
            fetcher = PinnedModelFetcher(opener)
            missing = PinnedModelFetcher.s_Missing()
            if not missing:
                print("All models are present and verified")
            for spec in missing:
                size_bytes = int(str(spec.m_to_dict().get("download_bytes", 0)))
                size_mb = size_bytes / ModelFetcherCli.BYTES_PER_DECIMAL_MB
                print(f"Downloading {spec.m_file_name} ({size_mb:.1f} MB)", flush=True)
                result = fetcher.m_fetch(spec, ModelAssetLocator.s_ModelDir())
                if result.m_is_ok():
                    continue
                print(f"{spec.m_file_name}: {result.m_get_message()}", file=sys.stderr, flush=True)
                if spec.m_model_id == ModelAssetId.SILERO:
                    status = ModelFetcherCli.EXIT_REQUIRED_MISSING
                elif status == ModelFetcherCli.EXIT_READY:
                    status = ModelFetcherCli.EXIT_OPTIONAL_MISSING
            return status
        except Exception as exc:
            print(f"{InferenceConstants.MSG_MODEL_FETCH_FAILED}: {exc}", file=sys.stderr)
            return ModelFetcherCli.EXIT_REQUIRED_MISSING
        finally:
            pass

    @staticmethod
    def s_Main(model_ids: list[str]) -> int:
        """CLI: fetch the named catalog models into assets/models; none named: the speech model."""
        try:
            for model_id in model_ids or [ModelAssetId.SILERO.value]:
                found = ModelAssetCatalog.s_Get(model_id)
                spec = found.m_get_data()
                if spec is None:
                    print(found.m_get_message(), file=sys.stderr)
                    return 1
                result = PinnedModelFetcher().m_fetch(spec, ModelAssetLocator.s_ModelDir())
                print(result.m_get_message(), result.m_get_data())
                if result.m_is_err():
                    return 1
            return 0
        except Exception as exc:
            print(f"{InferenceConstants.MSG_MODEL_FETCH_FAILED}: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
