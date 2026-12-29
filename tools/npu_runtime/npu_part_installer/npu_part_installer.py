"""The program that asks Windows for a hardware part."""

import sys

from src.dsp_inference import WindowsMlCatalog


class NpuPartInstaller:
    """One part name in, an exit code out."""

    USAGE: str = "Usage: npu_part_installer <part name>"

    @staticmethod
    def s_Main(argv: list[str], catalog: WindowsMlCatalog | None = None) -> int:
        """Download the part and print how it ended; catalog is replaced in tests."""
        try:
            if len(argv) != 1:
                print(NpuPartInstaller.USAGE, file=sys.stderr)
                return 1
            part_name = argv[0]
            installed = (catalog or WindowsMlCatalog()).m_install(part_name)
            print(installed.m_get_message(), flush=True)
            return 0 if installed.m_is_ok() else 1
        except Exception as exc:
            print(f"The NPU part could not be downloaded: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
