"""Strict CLI runner invoking FrontendStandardsScanner on the frontend/ workspace."""

import sys
from pathlib import Path


class FrontendStandardsCli:
    """Executes FrontendStandardsScanner and reports any violations."""

    @staticmethod
    def s_Main(repo_root: Path | None = None) -> int:
        """Scan frontend/ of this repository (or repo_root); returns the exit code."""
        exit_code: int = 0
        try:
            from tests.architecture.standards_validator import FrontendStandardsScanner

            scanner = FrontendStandardsScanner(repo_root)
            violations = scanner.m_scan_frontend("frontend")
            errors = [violation.m_format() for violation in violations if violation.m_is_error()]
            if errors:
                print("\n".join(errors), file=sys.stderr)
                exit_code = 1
                return exit_code
            for violation in violations:
                print(violation.m_format())  # files over the soft target; they do not fail
            print("Frontend standards check passed (0 errors).")
            return exit_code
        except Exception as exc:
            print(f"Frontend standards runner failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
