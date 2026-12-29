"""What one build reads and writes."""

from dataclasses import dataclass

from tools.frontend_builder.builder_constants import BuilderConstants


@dataclass(frozen=True)
class BuildTarget:
    """Paths are relative to the checkout; the entries are names inside m_output_dir."""

    m_name: str
    m_label: str
    m_workspace: str
    m_sources: tuple[str, ...]
    m_output_dir: str
    m_entries: tuple[str, ...]  # everything the build owns in the output folder
    m_index: str
    m_stamp: str
    m_vite_dir: str = "."  # where Vite writes, inside the folder of the new build
    m_required: tuple[str, ...] = ()
    m_data_command: tuple[str, ...] = ()  # a Python script of the checkout that runs first
    m_data_dir: str = ""  # a folder whose content goes into the build as it is
    m_data_entry: str = ""

    @staticmethod
    def s_Webapp() -> "BuildTarget":
        """The web interface that the app serves."""
        try:
            return BuildTarget(
                m_name="webapp",
                m_label="web interface",
                m_workspace="frontend/webapp",
                m_sources=(*BuilderConstants.SHARED_SOURCES, "frontend/webapp"),
                m_output_dir="frontend/webapp",
                m_entries=("dist",),
                m_index=f"dist/{BuilderConstants.INDEX_FILE}",
                m_stamp=f"dist/{BuilderConstants.STAMP_FILE}",
                m_vite_dir="dist",
                m_required=(f"dist/{BuilderConstants.INDEX_FILE}", "dist/review.html"),
            )
        except Exception as exc:
            raise RuntimeError(f"No webapp target: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Deck() -> "BuildTarget":
        """The documentation deck, beside the hand-written plans in docs/plans."""
        try:
            return BuildTarget(
                m_name="deck",
                m_label="documentation deck",
                m_workspace="frontend/docs-deck",
                m_sources=(
                    *BuilderConstants.SHARED_SOURCES,
                    "frontend/docs-deck",
                    "docs/deck_data",
                    "POC_DEVELOPMENT_PLAN.md",
                    "main.py",
                    "src",
                    "tools",
                ),
                m_output_dir="docs/plans",
                m_entries=("assets", "deck_data", BuilderConstants.INDEX_FILE),
                m_index=BuilderConstants.INDEX_FILE,
                m_stamp=BuilderConstants.STAMP_FILE,
                m_required=(BuilderConstants.INDEX_FILE, "assets", "deck_data/uml.bundle.json"),
                m_data_command=("tools/docs_extractor/__init__.py", "--bundles"),
                m_data_dir="docs/deck_data",
                m_data_entry="deck_data",
            )
        except Exception as exc:
            raise RuntimeError(f"No deck target: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_All() -> tuple["BuildTarget", ...]:
        """Every target, the one the app needs first."""
        try:
            return (BuildTarget.s_Webapp(), BuildTarget.s_Deck())
        except Exception:
            raise
        finally:
            pass
