"""Call methods of a COM object by their position, without a COM package."""

import ctypes
from collections.abc import Callable, Sequence
from typing import Any, cast


class ComMethodCaller:
    """Resolves and calls the methods behind a raw COM pointer."""

    SLOT_RELEASE: int = 2

    @staticmethod
    def s_ResolveMethod(
        com_object_pointer: ctypes.c_void_p,
        slot_index: int,
        return_type: Any,
        argument_types: Sequence[Any],
    ) -> Any:
        """Resolve a typed WINFUNCTYPE / CFUNCTYPE bound to the object's vtable slot."""
        try:
            vtable_pointer = ctypes.cast(
                com_object_pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
            ).contents
            slot_function_address = vtable_pointer[slot_index]
            prototype_factory = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
            slot_prototype = prototype_factory(return_type, ctypes.c_void_p, *argument_types)
            return slot_prototype(slot_function_address)
        except Exception as exc:
            raise RuntimeError(f"COM vtable slot lookup failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_CallHr(
        com_object_pointer: ctypes.c_void_p,
        slot_index: int,
        argument_types: Sequence[Any],
        call_arguments: list[object],
    ) -> int:
        """Invoke a COM slot that returns an HRESULT integer (-1 on any failure)."""
        try:
            slot_function = ComMethodCaller.s_ResolveMethod(
                com_object_pointer, slot_index, ctypes.c_long, argument_types
            )
            if not callable(slot_function):
                return -1
            callable_slot = cast(Callable[..., int], slot_function)
            return callable_slot(com_object_pointer, *call_arguments)
        except Exception:
            return -1
        finally:
            pass

    @staticmethod
    def s_ReleaseCom(com_object_pointer: ctypes.c_void_p | None) -> bool:
        """Safely invoke IUnknown::Release() if the pointer is non-null."""
        try:
            if com_object_pointer is None or not getattr(com_object_pointer, "value", None):
                return False
            release_function = ComMethodCaller.c_ResolveRelease(com_object_pointer)
            if release_function is None or not callable(release_function):
                return False
            callable_release = cast(Callable[..., int], release_function)
            callable_release(com_object_pointer)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_ResolveRelease(com_object_pointer: ctypes.c_void_p) -> Any:
        """Resolve the IUnknown::Release slot function, or None if it cannot be resolved."""
        try:
            return ComMethodCaller.s_ResolveMethod(
                com_object_pointer,
                ComMethodCaller.SLOT_RELEASE,
                ctypes.c_ulong,
                [],
            )
        except Exception:
            return None
        finally:
            pass
