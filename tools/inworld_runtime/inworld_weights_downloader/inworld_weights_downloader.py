"""The program that downloads the Inworld weights at one fixed revision."""

import importlib
import sys
from collections.abc import Callable
from typing import Any


class InworldWeightsDownloader:
    """The folder comes from HF_HOME; the installer checks the hash of the file afterwards."""

    HUB_MODULE: str = "huggingface_hub"
    USAGE: str = "Usage: inworld_weights_downloader <repository> <file> <revision>"

    @staticmethod
    def s_Main(argv: list[str], importer: Callable[[str], Any] | None = None) -> int:
        """Download the file and print where it is; importer is replaced in tests."""
        try:
            if len(argv) != 3:
                print(InworldWeightsDownloader.USAGE, file=sys.stderr)
                return 1
            repository, file_name, revision = argv
            hub = (importer or importlib.import_module)(InworldWeightsDownloader.HUB_MODULE)
            print(hub.hf_hub_download(repository, file_name, revision=revision), flush=True)
            return 0
        except Exception as exc:
            print(f"The Inworld weights could not be downloaded: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
