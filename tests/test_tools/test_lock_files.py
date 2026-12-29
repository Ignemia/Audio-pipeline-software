"""Every install, CI action and Docker image has an exact version and a checksum."""

import re
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from tools.lock_renewer.lock_renewer import LockRenewer

ROOT = Path(__file__).resolve().parents[2]
INSTALLERS = ("setup.ps1", "setup.sh", "Dockerfile", ".github/workflows/tests.yml")


class TestLockFiles:
    """Reads the files; nothing is resolved or installed."""

    @staticmethod
    def c_Packages(name: str) -> list[tuple[Requirement, str]]:
        """Each requirement of a file, with the checksum lines below it."""
        try:
            found: list[tuple[Requirement, str]] = []
            for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
                text = line.split(" #")[0].rstrip(" \\")
                if line.startswith((" ", "\t")) and found:
                    found[-1] = (found[-1][0], found[-1][1] + text)
                elif text and not text.startswith(("#", "-")):
                    found.append((Requirement(text), ""))
            return found
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Versions(name: str) -> dict[str, set[str]]:
        """The versions a lock file pins, by package."""
        try:
            versions: dict[str, set[str]] = {}
            for requirement, checksums in TestLockFiles.c_Packages(name):
                pins = [str(spec) for spec in requirement.specifier]
                assert len(pins) == 1 and pins[0].startswith("=="), (name, str(requirement))
                assert "--hash=sha256:" in checksums, (name, requirement.name)
                found = versions.setdefault(canonicalize_name(requirement.name), set())
                found.add(pins[0].removeprefix("=="))
            assert versions, name
            return versions
        except Exception:
            raise
        finally:
            pass

    def test_every_lock_pins_what_its_source_asks_for(self) -> None:
        """A changed requirements file without a renewed lock would install the old packages."""
        try:
            for lock, source, shared in LockRenewer.LOCKS:
                versions = self.c_Versions(lock)
                for requirement, _ in self.c_Packages(source):
                    pinned = versions.get(canonicalize_name(requirement.name), set())
                    fitting = [v for v in pinned if requirement.specifier.contains(v, True)]
                    assert fitting, f"renew {lock}: {requirement}"
                if shared:
                    others = self.c_Versions(shared)
                    for package in set(versions) & set(others):
                        assert versions[package] <= others[package], (lock, package)
        except Exception:
            raise
        finally:
            pass

    def test_setup_docker_and_ci_install_only_checked_downloads(self) -> None:
        """Every pip install names a lock file and refuses unknown checksums."""
        try:
            for name in INSTALLERS:
                text = (ROOT / name).read_text(encoding="utf-8")
                commands = [
                    line
                    for line in text.replace("\\\n", " ").splitlines()
                    if re.search(r"pip\W{1,4}install\b", line)
                ]
                assert commands, name
                for command in commands:
                    assert "--require-hashes" in command, (name, command)
                assert not re.search(r"-r \S*requirements[\w-]*\.txt|--upgrade", text), name
        except Exception:
            raise
        finally:
            pass

    def test_ci_actions_are_named_by_commit(self) -> None:
        """A tag can be moved to other code; the comment beside the commit names the version."""
        try:
            workflows = sorted((ROOT / ".github/workflows").glob("*.y*ml"))
            text = "\n".join(path.read_text(encoding="utf-8") for path in workflows)
            actions = re.findall(r"(?m)^[ -]*uses: *(.+)$", text)
            assert actions
            for action in actions:
                assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+", action), action
        except Exception:
            raise
        finally:
            pass

    def test_docker_images_have_an_exact_version_and_a_digest(self) -> None:
        """Every image of the build, the one that reads the Dockerfile included."""
        try:
            text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
            arguments = dict(re.findall(r"(?m)^ARG (\w+)=(\S+)$", text[: text.index("\nFROM ")]))
            stages = set(re.findall(r"(?m)^FROM .+ AS (\S+)$", text))
            sources = re.findall(r"(?m)^FROM (?:--\S+ )*(\S+)", text)
            sources += re.findall(r"--from=(\S+)", text)
            images = [
                re.sub(r"\$\{(\w+)\}", lambda name: arguments[name[1]], source)
                for source in sources
                if source not in stages
            ]
            images += re.findall(r"\A# syntax=(\S+)", text)
            assert len(images) > 1
            for image in images:
                pinned = r"[\w./-]+:\d+\.\d+\.\d+[\w.-]*@sha256:[0-9a-f]{64}"
                assert re.fullmatch(pinned, image), image
        except Exception:
            raise
        finally:
            pass

    def test_renewal_stops_at_the_first_failed_step(self) -> None:
        """A broken resolver must not be reported as renewed lock files."""
        try:
            ran: list[list[str]] = []

            def c_Run(command: list[str]) -> int:
                """Keep the command; the second one fails."""
                ran.append(command)
                return int(len(ran) == 2)

            assert not LockRenewer(c_Run, ROOT).m_renew(False)
            assert len(ran) == 2
        except Exception:
            raise
        finally:
            pass
