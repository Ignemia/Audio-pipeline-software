"""Where the app's folder is, so that no path depends on how deep a file lies in it."""

from pathlib import Path


class RepositoryRoot:
    """The folder that holds the project file: the checkout, or the copy in a container."""

    MARKER_FILE: str = "pyproject.toml"

    @staticmethod
    def s_Find() -> Path:
        """Return the nearest folder above this file with the marker, else the working folder."""
        try:
            return next(
                (
                    folder
                    for folder in Path(__file__).resolve().parents
                    if (folder / RepositoryRoot.MARKER_FILE).is_file()
                ),
                Path.cwd(),
            )
        except Exception:
            return Path()
        finally:
            pass
