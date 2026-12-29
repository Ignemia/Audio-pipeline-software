"""Command line of the frontend builder."""

import argparse
import sys
from pathlib import Path

from tools.frontend_builder.build_target import BuildTarget
from tools.frontend_builder.enums import BuildOutcome
from tools.frontend_builder.frontend_builder import FrontendBuilder


class FrontendBuilderCli:
    """Called by setup, run and "npm run build"."""

    @staticmethod
    def s_Main(argv: list[str], root: Path | None = None) -> int:
        """Build the named targets, or all; the worst outcome is the exit code."""
        try:
            targets = {target.m_name: target for target in BuildTarget.s_All()}
            parser = argparse.ArgumentParser(
                prog="frontend_builder", description=__doc__, allow_abbrev=False
            )
            parser.add_argument("targets", nargs="*", metavar="{" + ",".join(targets) + "}")
            wanted = parser.parse_args(argv).targets or list(targets)
            unknown = [name for name in wanted if name not in targets]
            if unknown:
                parser.error(f"unknown: {' '.join(unknown)}")
            builder = FrontendBuilder(root or Path(__file__).resolve().parents[3])
            outcomes = [builder.m_ensure(targets[name]) for name in wanted]
            for outcome in (BuildOutcome.NO_BUILD, BuildOutcome.OLD_BUILD_KEPT):
                if outcome in outcomes:
                    return outcome.value
            return BuildOutcome.READY.value
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else 2
        except KeyboardInterrupt:
            print("The build was stopped.", file=sys.stderr)
            return BuildOutcome.NO_BUILD.value
        except Exception as exc:
            print(f"frontend_builder failed: {exc}", file=sys.stderr)
            return BuildOutcome.NO_BUILD.value
        finally:
            pass
