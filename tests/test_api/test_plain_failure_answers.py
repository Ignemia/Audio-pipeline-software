"""No answer of the web API hands the text of an exception to the page."""

import ast

from src.common import RepositoryRoot


class TestPlainFailureAnswers:
    """The page is for people without technical knowledge; exceptions belong in the log."""

    TECHNICAL_READERS: tuple[str, ...] = (  # these answers are for developers
        "debug_controller",
        "telemetry_controller",
        "telemetry_stream_service",
        "http_control_server_service",
    )
    ANSWERS: tuple[str, ...] = ("s_Err", "m_send_error")

    @staticmethod
    def c_FindLeaks(source: str) -> list[int]:
        """Return the lines that put a caught exception into an answer."""
        try:
            return [
                call.lineno
                for handler in ast.walk(ast.parse(source))
                if isinstance(handler, ast.ExceptHandler) and handler.name
                for call in ast.walk(handler)
                if isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and call.func.attr in TestPlainFailureAnswers.ANSWERS
                and any(
                    isinstance(part, ast.Name) and part.id == handler.name
                    for part in ast.walk(call)
                )
            ]
        except Exception:
            raise
        finally:
            pass

    def test_no_exception_text_in_an_answer(self) -> None:
        """LoggedFailure is the way: the log gets the exception, the page a plain sentence."""
        try:
            sample = "try:\n    pass\nexcept OSError as exc:\n    A.s_Err(f'bad: {exc}')\n"
            assert self.c_FindLeaks(sample) == [4]
            leaks = [
                f"{path.name}:{line}"
                for path in (RepositoryRoot.s_Find() / "src" / "api").rglob("*.py")
                if path.parent.name not in self.TECHNICAL_READERS
                for line in self.c_FindLeaks(path.read_text(encoding="utf-8"))
            ]
            assert leaks == []
        except Exception:
            raise
        finally:
            pass
