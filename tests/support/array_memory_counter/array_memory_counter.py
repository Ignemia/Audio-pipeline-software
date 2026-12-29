"""Bytes NumPy takes for arrays while code runs; objects of the interpreter do not count."""

import ctypes
from collections.abc import Callable
from importlib import import_module

ALLOCATE = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t)
ALLOCATE_CLEARED = (*ALLOCATE, ctypes.c_size_t)
REALLOCATE = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t)


class ArrayMemoryCounter:
    """Installs its own memory functions in NumPy, for the thread that measures.

    tracemalloc has one peak for all memory, so a few objects of a coverage run look like a
    small array there. Here a freed array counts too, and another thread does not. The memory
    NumPy takes for the steps of a type conversion is no array; AllocationMeter sees that.
    """

    NUMPY_CORE: str = "numpy._core._multiarray_umath"
    # places in the table PyArray_API of numpy/__multiarray_api.h
    SET_HANDLER: int = 304
    DEFAULT_HANDLER: int = 306
    # PyDataMem_Handler: 127 bytes name, 1 byte version, then context, malloc, calloc, realloc, free
    CAPSULE_NAME: bytes = b"mem_handler"
    VERSION_PLACE: int = 127
    VERSION: int = 1
    HANDLER_BYTES: int = 128 + 5 * ctypes.sizeof(ctypes.c_void_p)
    CONTEXT_PLACE: int = 128 // ctypes.sizeof(ctypes.c_void_p)

    m_kept: list[object] = []  # an array keeps the functions it was made with: never freed

    @staticmethod
    def c_Pointer(capsule: object, name: bytes | None) -> int:
        """Return the address in a capsule."""
        try:
            read = ctypes.pythonapi.PyCapsule_GetPointer
            read.restype, read.argtypes = ctypes.c_void_p, [ctypes.py_object, ctypes.c_char_p]
            return read(capsule, name)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Handler(cls, default_address: int, taken: list[int]) -> object:
        """Return NumPy's own memory functions, with a note of every size they are asked for."""
        try:
            handler = ctypes.create_string_buffer(
                ctypes.string_at(default_address, cls.HANDLER_BYTES), cls.HANDLER_BYTES
            )
            assert handler.raw[cls.VERSION_PLACE] == cls.VERSION, "NumPy changed its handler"
            table = ctypes.cast(handler, ctypes.POINTER(ctypes.c_void_p))
            places = tuple(cls.CONTEXT_PLACE + offset for offset in (1, 2, 3))
            at_malloc, at_calloc, at_realloc = places
            malloc = ctypes.PYFUNCTYPE(*ALLOCATE)(table[at_malloc])
            calloc = ctypes.PYFUNCTYPE(*ALLOCATE_CLEARED)(table[at_calloc])
            realloc = ctypes.PYFUNCTYPE(*REALLOCATE)(table[at_realloc])

            @ctypes.PYFUNCTYPE(*ALLOCATE)
            def count_malloc(context: int | None, size: int) -> int | None:
                """A new array."""
                try:
                    taken.append(size)
                    return malloc(context, size)
                except Exception:
                    return None  # NumPy reports it as out of memory
                finally:
                    pass

            @ctypes.PYFUNCTYPE(*ALLOCATE_CLEARED)
            def count_calloc(context: int | None, count: int, size: int) -> int | None:
                """A new array of zeros."""
                try:
                    taken.append(count * size)
                    return calloc(context, count, size)
                except Exception:
                    return None  # NumPy reports it as out of memory
                finally:
                    pass

            @ctypes.PYFUNCTYPE(*REALLOCATE)
            def count_realloc(context: int | None, held: int | None, size: int) -> int | None:
                """An array that changes its size."""
                try:
                    taken.append(size)
                    return realloc(context, held, size)
                except Exception:
                    return None  # NumPy reports it as out of memory
                finally:
                    pass

            counting = (count_malloc, count_calloc, count_realloc)
            for place, function in zip(places, counting, strict=True):
                table[place] = ctypes.cast(function, ctypes.c_void_p).value
            cls.m_kept.append((handler, counting))
            wrap = ctypes.pythonapi.PyCapsule_New
            wrap.restype = ctypes.py_object
            wrap.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p]
            return wrap(ctypes.addressof(handler), cls.CAPSULE_NAME, None)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def s_BytesTaken(cls, run_block: Callable[[], object]) -> int:
        """Return the bytes of all arrays that one call makes, also of those it gives back."""
        set_handler: Callable[[object], object] | None = None
        previous: object = None
        try:
            taken: list[int] = []
            interface = ctypes.cast(
                cls.c_Pointer(import_module(cls.NUMPY_CORE)._ARRAY_API, None),
                ctypes.POINTER(ctypes.c_void_p),
            )
            default = ctypes.cast(
                interface[cls.DEFAULT_HANDLER], ctypes.POINTER(ctypes.py_object)
            ).contents.value
            handler = cls.c_Handler(cls.c_Pointer(default, cls.CAPSULE_NAME), taken)
            set_handler = ctypes.PYFUNCTYPE(ctypes.py_object, ctypes.py_object)(
                interface[cls.SET_HANDLER]
            )
            previous = set_handler(handler)
            run_block()
            return sum(taken)
        except Exception:
            raise
        finally:
            if set_handler is not None and previous is not None:
                set_handler(previous)
