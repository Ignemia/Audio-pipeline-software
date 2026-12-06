"""Strict CLI runner invoking FrontendStandardsScanner on the frontend/ workspace."""

import sys
from pathlib import Path


class FrontendStandardsCli:
    """Executes FrontendStandardsScanner and reports any violations."""

    @staticmethod
    def s_Main() -> int:
        """Scan frontend/ for line limits, Stylus naming, and allowed dependencies."""
        exit_code: int = 0
        try:
            repo_root = Path(__file__).resolve().parents[2]
            if str(repo_root) not in sys.path:
                sys.path.insert(0, str(repo_root))
            from tests.architecture.standards_validator import FrontendStandardsScanner

            scanner = FrontendStandardsScanner(repo_root)
            violations = scanner.m_scan_frontend("frontend")
            errors = [v.m_format() for v in violations if v.m_is_error()]
            if errors:
                print("\n".join(errors), file=sys.stderr)
                exit_code = 1
                return exit_code
            print("Frontend standards check passed (0 errors).")
            return exit_code
        except Exception as exc:
            print(f"Frontend standards runner failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
