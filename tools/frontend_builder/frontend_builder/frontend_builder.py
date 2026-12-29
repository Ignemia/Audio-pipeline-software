"""Builds one target when its sources changed."""

import shutil
import sys
import time
from pathlib import Path

from tools.frontend_builder.build_lock import BuildLock
from tools.frontend_builder.build_stamp import BuildStamp
from tools.frontend_builder.build_target import BuildTarget
from tools.frontend_builder.builder_constants import BuilderConstants
from tools.frontend_builder.enums import BuildOutcome
from tools.frontend_builder.node_tools import NodeTools
from tools.frontend_builder.npm_packages import NpmPackages
from tools.frontend_builder.output_swap import OutputSwap
from tools.frontend_builder.source_fingerprint import SourceFingerprint


class FrontendBuilder:
    """A new build is made beside the old one, which stays when anything fails."""

    def __init__(self, root: Path) -> None:
        """root is the checkout."""
        try:
            self.__m_root: Path = root
            self.__m_tools: NodeTools = NodeTools(root)
            self.__m_packages: NpmPackages = NpmPackages(root, self.__m_tools)
        except Exception as exc:
            raise RuntimeError(f"No frontend builder: {exc}") from exc
        finally:
            pass

    def m_is_current(self, target: BuildTarget) -> bool:
        """Whether the output is complete and made from the sources as they are now."""
        try:
            fingerprint = SourceFingerprint.s_OfFiles(self.__m_root, target.m_sources)
            output = self.__m_root / target.m_output_dir
            return BuildStamp.s_IsCurrent(output, target.m_stamp, fingerprint)
        except Exception:
            raise
        finally:
            pass

    def m_ensure(self, target: BuildTarget) -> BuildOutcome:
        """Build the target unless it is current, and say how it ended."""
        label = target.m_label
        try:
            # Without the lock, so that a start does not wait for a build of the other target.
            if self.m_is_current(target):
                print(BuilderConstants.MSG_CURRENT.format(label=label), flush=True)
                return BuildOutcome.READY
            with BuildLock(self.__m_root / BuilderConstants.BUILD_LOCK_FILE):
                self.__m_make_swap(target).m_recover()
                if not self.m_is_current(target):  # the build we waited for may have made it
                    self.__m_build(target)
            return BuildOutcome.READY
        except Exception as exc:
            has_build = (self.__m_root / target.m_output_dir / target.m_index).is_file()
            message = BuilderConstants.MSG_OLD_KEPT if has_build else BuilderConstants.MSG_NO_BUILD
            print(f"{message.format(label=label)}\n{exc}", file=sys.stderr, flush=True)
            return BuildOutcome.OLD_BUILD_KEPT if has_build else BuildOutcome.NO_BUILD
        finally:
            pass

    def __m_make_swap(self, target: BuildTarget) -> OutputSwap:
        """What replaces the output of this target."""
        try:
            return OutputSwap(
                self.__m_root / target.m_output_dir,
                self.__m_root / BuilderConstants.WORK_DIR / f"{target.m_name}-old",
                target.m_entries,
                target.m_stamp,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_build(self, target: BuildTarget) -> bool:
        """Make the build in a folder of its own, check it and swap it in."""
        staging = self.__m_root / BuilderConstants.WORK_DIR / f"{target.m_name}-new"
        try:
            started = time.monotonic()
            node = self.__m_tools.m_find_node()
            print(BuilderConstants.MSG_BUILDING.format(label=target.m_label), flush=True)
            self.__m_packages.m_ensure()
            # Before the build: a file that is saved meanwhile makes the next start build again.
            fingerprint = SourceFingerprint.s_OfFiles(self.__m_root, target.m_sources)
            shutil.rmtree(staging, ignore_errors=True)
            staging.mkdir(parents=True)
            self.__m_tools.m_run(
                "vite build",
                [
                    node,
                    str(self.__m_root / BuilderConstants.VITE_SCRIPT),
                    "build",
                    "--outDir",
                    str(staging / target.m_vite_dir),
                    "--emptyOutDir",
                ],
                self.__m_root / target.m_workspace,
            )
            self.__m_add_data(target, staging)
            self.__m_check(target, staging)
            BuildStamp.s_Write(staging, target.m_stamp, fingerprint)
            self.__m_make_swap(target).m_swap(staging)
            seconds = time.monotonic() - started
            print(
                BuilderConstants.MSG_BUILT.format(label=target.m_label, seconds=seconds),
                flush=True,
            )
            return True
        except OSError as exc:
            raise RuntimeError(f"The build folder cannot be used: {exc}") from exc
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    def __m_check(self, target: BuildTarget, staging: Path) -> bool:
        """An error when the new build lacks a file, or has one that would be left behind."""
        try:
            for name in target.m_required:
                if not (staging / name).exists():
                    raise RuntimeError(BuilderConstants.MSG_INCOMPLETE.format(name=name))
            others = sorted({path.name for path in staging.iterdir()} - set(target.m_entries))
            if others:
                raise RuntimeError(BuilderConstants.MSG_NOT_OWNED.format(names=", ".join(others)))
            return True
        except OSError as exc:
            raise RuntimeError(f"The new build cannot be checked: {exc}") from exc
        finally:
            pass

    def __m_add_data(self, target: BuildTarget, staging: Path) -> bool:
        """Generate the data of the target, if it has any, and copy it into the new build."""
        try:
            if not target.m_data_command:
                return False
            script, *arguments = target.m_data_command
            self.__m_tools.m_run(
                script, [sys.executable, str(self.__m_root / script), *arguments], self.__m_root
            )
            shutil.copytree(self.__m_root / target.m_data_dir, staging / target.m_data_entry)
            return True
        except OSError as exc:
            raise RuntimeError(f"The data of the build cannot be copied: {exc}") from exc
        finally:
            pass
