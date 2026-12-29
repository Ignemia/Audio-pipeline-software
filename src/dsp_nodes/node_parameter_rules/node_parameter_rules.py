"""Parameter rules of one node kind, made from the node's own functions."""

from collections.abc import Callable

from src.dsp_core import INodeParameterRules, ServiceResult, StatusCode


class NodeParameterRules(INodeParameterRules):
    """Most nodes take each value on its own; those give only their defaults."""

    def __init__(
        self,
        build_defaults: Callable[[], dict[str, object]],
        check_together: Callable[[dict[str, object]], ServiceResult[bool]] | None = None,
        list_chosen_values: Callable[[dict[str, object]], dict[str, object]] | None = None,
    ) -> None:
        """Bind the functions of the node that know its parameters."""
        try:
            self.__m_build_defaults: Callable[[], dict[str, object]] = build_defaults
            self.__m_check_together: (
                Callable[[dict[str, object]], ServiceResult[bool]] | None
            ) = check_together
            self.__m_list_chosen_values: (
                Callable[[dict[str, object]], dict[str, object]] | None
            ) = list_chosen_values
        except Exception as exc:
            raise RuntimeError("Failed to initialize NodeParameterRules") from exc
        finally:
            pass

    def m_get_defaults(self) -> dict[str, object]:
        """Return a new copy of the default parameters."""
        try:
            return self.__m_build_defaults()
        except Exception as exc:
            raise RuntimeError("The node could not list its defaults") from exc
        finally:
            pass

    def m_check_together(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Check values that depend on each other; values left out count as the defaults."""
        try:
            if self.__m_check_together is None:
                return ServiceResult.s_Ok(True)
            return self.__m_check_together(params)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_chosen_values(self, params: dict[str, object]) -> dict[str, object]:
        """Return the values of other parameters that the choices in params bring along."""
        try:
            if self.__m_list_chosen_values is None:
                return {}
            return self.__m_list_chosen_values(params)
        except Exception as exc:
            raise RuntimeError("The node could not list the values of a choice") from exc
        finally:
            pass
