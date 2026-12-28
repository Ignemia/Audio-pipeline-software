"""The networks of the round before that a new NEAT or HYBRID run is built from."""

import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.liked_network import LikedNetwork


class RoundParents:
    """Every network comes with its runner: networks of one runner share their neuron numbers.

    guests come from the method before: HYBRID for NEAT, the copied GRU for HYBRID. A base is a
    guest that also enters itself: that copy, and for NEAT the first winner of HYBRID in the same
    round unless it is too large.
    """

    FILE: str = "parents.pkl"
    m_archive: Any = None  # a WinnerArchive: then the run starts from all of its networks

    def __init__(self) -> None:
        """Start without any network."""
        try:
            self.m_best: Any = None
            self.m_finals: list[Any] = []
            self.m_bests: list[Any] = []
            self.m_likes: list[Any] = []
            self.m_guests: list[Any] = []
            self.m_guest: Any = None
            self.m_base: Any = None
            self.__m_origins: dict[int, str] = {}
            self.__m_known: dict[tuple[str, str], Any] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundParents") from exc
        finally:
            pass

    def m_note(self, genome: Any, origin: str) -> Any:
        """Remember where a network comes from; the same one again returns the first object."""
        try:
            same = self.__m_known.setdefault((origin, LikedNetwork.s_Mark(genome)), genome)
            self.__m_origins[id(same)] = origin
            return same
        except Exception:
            raise
        finally:
            pass

    def m_unchanged(self) -> list[Any]:
        """Return the networks that enter as they are, each once, the best one first."""
        try:
            chosen: dict[str, Any] = {}
            first = [] if self.m_best is None else [self.m_best]
            base = [] if self.m_base is None else [self.m_base]
            for genome in (*first, *base, *self.m_likes, *self.m_bests, *self.m_finals):
                chosen.setdefault(LikedNetwork.s_Mark(genome), genome)
            return list(chosen.values())
        except Exception:
            raise
        finally:
            pass

    def m_renew(self, renew: Callable[[Any, dict[int, int]], Any]) -> bool:
        """Replace every network by a copy that carries neuron numbers of the new run."""
        try:
            names: dict[str, dict[int, int]] = {}
            fresh: dict[int, Any] = {}

            def Renewed(genome: Any) -> Any:
                """Return the copy, always the same one for the same network."""
                if id(genome) not in fresh:
                    origin = self.__m_origins.get(id(genome), str(id(genome)))
                    fresh[id(genome)] = renew(genome, names.setdefault(origin, {}))
                return fresh[id(genome)]

            self.m_best = None if self.m_best is None else Renewed(self.m_best)
            self.m_base = None if self.m_base is None else Renewed(self.m_base)
            self.m_guest = None if self.m_guest is None else Renewed(self.m_guest)
            for name in ("m_finals", "m_bests", "m_likes", "m_guests"):
                setattr(self, name, [Renewed(genome) for genome in getattr(self, name)])
            if self.m_archive is not None:
                for _, genome, origin in self.m_archive.m_networks:
                    self.__m_origins.setdefault(id(genome), origin)
                self.m_archive.m_renew(Renewed)
            self.__m_origins, self.__m_known = {}, {}
            return True
        except Exception as exc:
            raise ValueError(f"networks cannot join this run: {exc}") from exc
        finally:
            pass

    def m_save(self, folder: Path) -> bool:
        """Write everything into a run's folder."""
        try:
            (Path(folder) / self.FILE).write_bytes(pickle.dumps(self))
            return True
        except OSError:
            raise
        finally:
            pass

    def __getstate__(self) -> dict[str, Any]:
        """Keep the runner by place, because object numbers do not survive a file."""
        try:
            state = dict(self.__dict__)
            origins = state.pop("_RoundParents__m_origins")
            state.pop("_RoundParents__m_known")
            state["origins"] = [(known, origins[id(known)]) for known in self.__m_all()
                                if id(known) in origins]
            return state
        except Exception:
            raise
        finally:
            pass

    def __setstate__(self, state: dict[str, Any]) -> bool:
        """Restore what __getstate__ kept."""
        try:
            pairs = state.pop("origins")
            self.__dict__.update(state)
            self.__m_origins = {id(genome): origin for genome, origin in pairs}
            self.__m_known = {}
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_all(self) -> list[Any]:
        """Return every network, some more than once."""
        try:
            single = [one for one in (self.m_best, self.m_base, self.m_guest) if one is not None]
            return [*single, *self.m_finals, *self.m_bests, *self.m_likes, *self.m_guests]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Load(folder: Path) -> "RoundParents":
        """Read them from a run's folder (our own file); empty when there are none."""
        try:
            path = Path(folder) / RoundParents.FILE
            loaded = pickle.loads(path.read_bytes()) if path.is_file() else None
            return loaded if isinstance(loaded, RoundParents) else RoundParents()
        except Exception as exc:
            AppLog.s_Failed(exc, "the networks of the last round cannot be read")
            return RoundParents()
        finally:
            pass
