"""The frontend builder builds only what changed and never loses a working build."""

import os
import shutil
import sys
from pathlib import Path

import pytest

from tests.support.frontend_checkout import FrontendCheckout
from tools.frontend_builder import (
    BuilderConstants,
    BuildOutcome,
    BuildTarget,
    OutputSwap,
    SourceFingerprint,
)

ROOT = Path(__file__).resolve().parents[2]
READY = BuildOutcome.READY.value
INSTALL_AND_BUILD = ["npm ci", "node webapp"]


class TestFrontendBuilder:
    """Node.js, npm and Vite are stand-ins; the builder is the real one, in its own process."""

    @pytest.fixture
    def m_checkout(self, tmp_path: Path) -> FrontendCheckout:
        """A checkout without any build."""
        try:
            return FrontendCheckout(tmp_path / "Audio (copy)")
        except Exception:
            raise
        finally:
            pass

    def test_only_a_change_or_a_missing_file_builds_again(
        self, m_checkout: FrontendCheckout
    ) -> None:
        """The packages are installed once, and again only for another lock file."""
        try:
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == INSTALL_AND_BUILD
            assert m_checkout.m_read(m_checkout.BUILT_PAGE) == "first\n"
            code, output = m_checkout.m_build("webapp")
            assert code == READY and "up to date" in output
            assert m_checkout.m_take_commands() == []
            m_checkout.m_write(m_checkout.PAGE, "second page\n")
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == ["node webapp"]
            assert m_checkout.m_read(m_checkout.BUILT_PAGE) == "second page\n"
            assets = m_checkout.m_root / "frontend/webapp/dist/assets"
            (page,) = assets.iterdir()  # nothing of the first build is left
            page.unlink()
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == ["node webapp"]
            shutil.rmtree(m_checkout.m_root / "frontend/webapp/dist")
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == ["node webapp"]
            m_checkout.m_write(m_checkout.LOCK_FILE, '{"new": 1}\n')
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == INSTALL_AND_BUILD
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_build_keeps_the_old_page(self, m_checkout: FrontendCheckout) -> None:
        """Each failure has its own words, and the next good build repairs everything."""
        try:
            code, _ = m_checkout.m_build("webapp")
            assert code == READY
            m_checkout.m_write(m_checkout.PAGE, "second page\n")
            m_checkout.m_write(m_checkout.LOCK_FILE, '{"new": 1}\n')
            failures = (
                ("node-version", "22.17.1", "Node.js 22.17.1 is too old, 22.18 or later"),
                ("npm-fails", "yes", "npm: no network"),
                ("build-fails", "yes", "vite: a component is broken"),
            )
            for name, text, words in failures:
                m_checkout.m_write(name, text)
                code, output = m_checkout.m_build("webapp")
                assert code == BuildOutcome.OLD_BUILD_KEPT.value
                assert words in output and "the earlier build is used" in output
                assert m_checkout.m_read(m_checkout.BUILT_PAGE) == "first\n"
                (m_checkout.m_root / name).unlink()
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_read(m_checkout.BUILT_PAGE) == "second page\n"
            assert list((m_checkout.m_root / BuilderConstants.WORK_DIR).iterdir()) == []
        except Exception:
            raise
        finally:
            pass

    def test_without_any_build_the_way_out_is_named(self, m_checkout: FrontendCheckout) -> None:
        """No Node.js and no earlier build: the exit code stops the start of the app."""
        try:
            shutil.rmtree(m_checkout.m_tools)
            code, output = m_checkout.m_build("webapp")
            assert code == BuildOutcome.NO_BUILD.value
            script = "setup.ps1 --install" if sys.platform == "win32" else "setup.sh --install"
            assert "Node.js 22.18 or later is not installed" in output and script in output
            assert m_checkout.m_build("webap")[0] == 2, "a mistyped target is refused"
        except Exception:
            raise
        finally:
            pass

    def test_two_starts_at_once_build_once(self, m_checkout: FrontendCheckout) -> None:
        """The second waits and uses what the first one made."""
        try:
            m_checkout.m_write("build-pause", "1.5")
            builders = [m_checkout.m_start("webapp") for _ in range(2)]
            outputs = [builder.communicate(timeout=60)[0] for builder in builders]
            assert [builder.returncode for builder in builders] == [READY, READY], outputs
            assert m_checkout.m_take_commands() == INSTALL_AND_BUILD
            assert m_checkout.m_read(m_checkout.BUILT_PAGE) == "first\n"
        except Exception:
            raise
        finally:
            pass

    def test_the_deck_is_built_beside_the_plans(self, m_checkout: FrontendCheckout) -> None:
        """Hand-written plans stay, files of an earlier build go, the data comes along."""
        try:
            old = m_checkout.m_write("docs/plans/assets/index-old.js", "old")
            stale = m_checkout.m_write("docs/plans/deck_data/cfg/Gone.json", "{}")
            assert m_checkout.m_build("deck")[0] == READY
            assert m_checkout.m_read(m_checkout.BUILT_DECK) == "first deck\n"
            assert m_checkout.m_read("docs/plans/m01_plan.md") == "written by hand\n"
            assert m_checkout.m_read("docs/plans/deck_data/phases.json") == "[]\n"
            assert m_checkout.m_read("docs/plans/deck_data/uml.bundle.json") == "{}"
            assert not old.exists() and not stale.exists()
            m_checkout.m_take_commands()
            assert m_checkout.m_build("deck")[0] == READY
            assert m_checkout.m_take_commands() == [], "the generated data is not a source"
            m_checkout.m_write("src/meter.py", "class Meter: ...\n")
            m_checkout.m_write(m_checkout.PAGE, "webapp only\n")
            assert m_checkout.m_build("deck")[0] == READY
            assert m_checkout.m_take_commands() == ["node docs-deck"], "code changes the diagrams"
            m_checkout.m_write("extra-page", "about.html")
            m_checkout.m_write(m_checkout.DECK_PAGE, "second deck\n")
            code, output = m_checkout.m_build("deck")
            assert code == BuildOutcome.OLD_BUILD_KEPT.value and "about.html" in output
        except Exception:
            raise
        finally:
            pass

    def test_linked_packages_are_never_replaced(self, m_checkout: FrontendCheckout) -> None:
        """ "npm ci" through a link would empty the folder of another checkout."""
        try:
            other = m_checkout.m_root / "other-modules"
            m_checkout.m_write("other-modules/vite/bin/vite.js", "")
            link = m_checkout.m_root / BuilderConstants.MODULES_DIR
            if sys.platform == "win32":
                import _winapi

                _winapi.CreateJunction(str(other), str(link))
            else:
                os.symlink(other, link, target_is_directory=True)
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == ["node webapp"]
        except Exception:
            raise
        finally:
            pass

    def test_line_endings_and_leftovers_do_not_count(self, tmp_path: Path) -> None:
        """Windows and Linux checkouts agree; a change, a rename and a new file count."""
        try:
            plain = FrontendCheckout(tmp_path / "linux")
            windows = FrontendCheckout(tmp_path / "windows")
            sources = BuildTarget.s_Webapp().m_sources
            plain.m_write(plain.PAGE, "one\ntwo\n")
            windows.m_write(windows.PAGE, "one\r\ntwo\r\n")
            for leftover in ("src/.DS_Store", "src/page.ts~", "tests/a.test.ts", "dist/index.html"):
                windows.m_write(f"frontend/webapp/{leftover}", "x")
            before = SourceFingerprint.s_OfFiles(plain.m_root, sources)
            assert SourceFingerprint.s_OfFiles(windows.m_root, sources) == before
            seen = {before}
            page = windows.m_root / windows.PAGE
            page.write_bytes(b"one\ntwo")
            seen.add(SourceFingerprint.s_OfFiles(windows.m_root, sources))
            page.rename(page.with_name("start.ts"))
            seen.add(SourceFingerprint.s_OfFiles(windows.m_root, sources))
            windows.m_write("frontend/shared/src/new.ts", "")
            seen.add(SourceFingerprint.s_OfFiles(windows.m_root, sources))
            assert len(seen) == 4
        except Exception:
            raise
        finally:
            pass

    def test_a_swap_that_was_cut_off_is_repaired(self, m_checkout: FrontendCheckout) -> None:
        """The power went while the old build was aside: it comes back, then the deck is built."""
        try:
            assert m_checkout.m_build()[0] == READY
            root = m_checkout.m_root
            aside = root / BuilderConstants.WORK_DIR / "webapp-old"
            aside.mkdir(parents=True)
            (root / "frontend/webapp/dist").rename(aside / "dist")
            m_checkout.m_take_commands()
            assert m_checkout.m_build("webapp")[0] == READY
            assert m_checkout.m_take_commands() == [], "the old build was complete"
            aside = root / BuilderConstants.WORK_DIR / "deck-old"
            aside.mkdir()
            for name in ("assets", BuilderConstants.STAMP_FILE):
                (root / "docs/plans" / name).rename(aside / name)
            assert m_checkout.m_build("deck")[0] == READY
            assert m_checkout.m_take_commands() == ["node docs-deck"], "it may be mixed"
        except Exception:
            raise
        finally:
            pass

    def test_a_swap_that_fails_puts_everything_back(self, tmp_path: Path) -> None:
        """The new build lacks a file, so the second move fails."""
        try:
            output, staging = tmp_path / "out", tmp_path / "new"
            for folder, text in ((output, "old"), (staging, "new")):
                folder.mkdir()
                for name in ("index.html", "stamp"):
                    (folder / name).write_text(text, encoding="utf-8")
            (staging / "stamp").unlink()
            swap = OutputSwap(output, tmp_path / "aside", ("index.html",), "stamp")
            with pytest.raises(RuntimeError, match="could not be put in place"):
                swap.m_swap(staging)
            assert [path.read_text() for path in sorted(output.iterdir())] == ["old", "old"]
            assert not (tmp_path / "aside").exists()
        except Exception:
            raise
        finally:
            pass

    def test_the_named_sources_exist(self) -> None:
        """A renamed file or folder would silently stop counting."""
        try:
            for target in BuildTarget.s_All():
                missing = [name for name in target.m_sources if not (ROOT / name).exists()]
                assert missing == [], target.m_name
        except Exception:
            raise
        finally:
            pass
