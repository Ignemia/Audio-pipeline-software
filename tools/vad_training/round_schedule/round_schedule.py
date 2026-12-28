"""The timetable of a round: which runs may start now and which have to end now."""

import json
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_clock import RoundClock


class RoundSchedule:
    """GRU; HYBRID 5 from minute 9:30, and NEAT 5 once HYBRID 5 has trained 5 minutes; at the
    handover HYBRID 1 and 2; when those are over HYBRID 3, 4 and NEAT 1 to 4. HYBRID 5 and NEAT 5
    have no time limit, keep one runner place of their method each, and end when all other
    HYBRID and NEAT runs are over. NEAT 1 to 4 and HYBRID 1 to 4 share the other places in order.

    The handover is the first of: HYBRID 5 beats the best network of the round before, or the GRU
    time is up. Then the GRUs end. A method without runners holds nobody up.
    """

    FILE: str = "schedule.json"
    LIVE: tuple[str, ...] = ("running", "paused")
    ENDED: tuple[str, ...] = ("finished", "stopped", "interrupted", "failed")

    def __init__(self, store: EvolutionRunStore) -> None:
        """Bind the runs."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_clock: RoundClock = RoundClock(store)
            self.__m_told: set[str] = set()  # runs that were told to end
        except Exception as exc:
            raise RuntimeError("Failed to initialize RoundSchedule") from exc
        finally:
            pass

    @staticmethod
    def s_Place(row: dict[str, Any]) -> tuple[str, int]:
        """Return the method of a run and its number, 0 to 4."""
        try:
            return row["spec"].get("kind", "neat"), int(row["spec"].get("seed", 0))
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, ("", 0))
        finally:
            pass

    def m_minutes(self, rows: list[dict[str, Any]]) -> float:
        """Return how long the GRUs of this round have been training, in minutes."""
        try:
            number, path = self.__m_store.m_get_round(), self.__m_store.m_root / self.FILE
            stored = json.loads(EvolutionRunFolder.s_Read(path)) if path.is_file() else {}
            if stored.get("round") == number:
                return (time.time() - float(stored["began"])) / 60.0
            if any(r["state"] in self.LIVE for r in rows if self.s_Place(r)[0] == "gru"):
                body = json.dumps({"round": number, "began": time.time()})
                EvolutionRunFolder.s_Write(path, body.encode("utf-8"))
            return 0.0
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, 0.0)
        finally:
            pass

    def m_copy_is_due(self, rows: list[dict[str, Any]], slots: dict[str, int]) -> bool:
        """True once the best GRU should be copied for HYBRID 5."""
        try:
            waits = any(self.s_Place(r) == ("hybrid", 4) and r["state"] == "waiting" for r in rows)
            if not waits or slots.get("hybrid", 0) < 1 or self.__m_copied():
                return False
            due = self.__m_clock.m_get()[RoundClock.COPY]
            return self.__m_gru_over(rows, slots) or self.m_minutes(rows) >= due
        except Exception:
            raise
        finally:
            pass

    def m_copy_started(self) -> bool:
        """Remember that this round's GRU is being copied."""
        try:
            path = self.__m_store.m_root / self.FILE
            stored = json.loads(EvolutionRunFolder.s_Read(path)) if path.is_file() else {}
            number = self.__m_store.m_get_round()
            stored = {"began": time.time(), **(stored if stored.get("round") == number else {})}
            stored.update(round=number, copied=True)
            EvolutionRunFolder.s_Write(path, json.dumps(stored).encode("utf-8"))
            return True
        except (OSError, ValueError, TypeError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def __m_copied(self) -> bool:
        """True when this round's GRU has been copied already."""
        try:
            path = self.__m_store.m_root / self.FILE
            stored = json.loads(EvolutionRunFolder.s_Read(path)) if path.is_file() else {}
            number = self.__m_store.m_get_round()
            return bool(stored.get("copied")) and stored.get("round") == number
        except (OSError, ValueError, TypeError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_best_before(self) -> float:
        """Return the best NEAT or HYBRID rating of the round before; 0 without one."""
        try:
            rounds = self.__m_store.m_read_rounds()
            return max((float(row["rating"]) for _, group in rounds[1:2] for row in group
                        if row["rating"] is not None
                        and row["spec"].get("method", row["spec"].get("kind")) != "gru"),
                       default=0.0)
        except Exception:
            raise
        finally:
            pass

    def m_is_handover(self, rows: list[dict[str, Any]], slots: dict[str, int]) -> bool:
        """True from the handover on."""
        try:
            places = {self.s_Place(row): row for row in rows}
            started = (("hybrid", 0), ("hybrid", 1))
            if any(places.get(place, {}).get("state", "waiting") != "waiting" for place in started):
                return True
            if self.__m_gru_over(rows, slots):
                return True
            if self.m_minutes(rows) >= self.__m_clock.m_get()[RoundClock.GRU]:
                return True
            first = places.get(("hybrid", 4))
            rating = None if first is None else first["rating"]
            return rating is not None and rating > self.m_best_before()
        except Exception:
            raise
        finally:
            pass

    def m_turns(
        self, rows: list[dict[str, Any]], ready: list[dict[str, Any]], slots: dict[str, int],
        copying: bool = False,
    ) -> list[dict[str, Any]]:
        """Return those of the ready runs that may start now, HYBRID before NEAT."""
        try:
            handover = self.m_is_handover(rows, slots)
            second = handover and self.__m_over(rows, slots, (("hybrid", 0), ("hybrid", 1)))
            places = {self.s_Place(row): row for row in rows}
            due = self.__m_long_neat_due(places.get(("hybrid", 4)), handover, slots)
            allowed: list[dict[str, Any]] = []
            for row in ready:
                kind, seed = self.s_Place(row)
                if kind == "gru":
                    may = not handover
                elif (kind, seed) == ("hybrid", 4):
                    may = not copying and (handover or self.__m_copied()
                                           or self.m_copy_is_due(rows, slots))
                elif kind == "hybrid":
                    may = handover if seed < 2 else second
                else:
                    may = due if seed == 4 else second
                if may:
                    allowed.append(row)
            return self.__m_places(rows, ready, allowed, slots)
        except Exception as exc:
            raise ValueError(f"nobody knows whose turn it is: {exc}") from exc
        finally:
            pass

    def m_end(
        self, rows: list[dict[str, Any]], slots: dict[str, int], active: set[str]
    ) -> int:
        """Tell own runs that are over to finish, once each; returns how many were told."""
        try:
            told = 0
            for folder in self.m_must_end(rows, slots):
                if folder in active and folder not in self.__m_told:
                    link = EvolutionRunFolder(Path(folder))
                    told += link.m_send_command(link.FINISH)
                    self.__m_told.add(folder)
            return told
        except Exception:
            raise
        finally:
            pass

    def m_must_end(self, rows: list[dict[str, Any]], slots: dict[str, int]) -> list[str]:
        """Return the folders of runs that have to end now, as finished ones."""
        try:
            ending: list[str] = []
            live = [row for row in rows if row["state"] in self.LIVE]
            if self.m_is_handover(rows, slots):
                ending += [r["folder"] for r in live if self.s_Place(r)[0] == "gru"]
            last = tuple((kind, seed) for kind in ("hybrid", "neat") for seed in range(4))
            planned = any(self.s_Place(row) in last for row in rows)
            if planned and self.__m_over(rows, slots, last):
                long = RoundClock.LONG_RUNS
                ending += [r["folder"] for r in live if self.s_Place(r) in long]
            return ending
        except Exception:
            raise
        finally:
            pass

    def __m_long_neat_due(
        self, long: dict[str, Any] | None, handover: bool, slots: dict[str, int]
    ) -> bool:
        """True when NEAT 5 may start: HYBRID 5 has trained long enough, or never will."""
        try:
            if long is None or slots.get("hybrid", 0) < 1 or long["state"] in self.ENDED:
                return handover
            trained = float(long.get("status", {}).get("trained_seconds", 0.0))
            wait = 60.0 * self.__m_clock.m_get()[RoundClock.AFTER]
            return trained >= wait and long["rating"] is not None  # it has a network to hand on
        except Exception:
            raise
        finally:
            pass

    def __m_places(
        self, rows: list[dict[str, Any]], ready: list[dict[str, Any]],
        allowed: list[dict[str, Any]], slots: dict[str, int],
    ) -> list[dict[str, Any]]:
        """Keep a runner place of each method for its long run; HYBRID first, then by number.

        With one runner only there is no place to keep: the others go first, or they never would.
        """
        try:
            long, waits = RoundClock.LONG_RUNS, {row["folder"] for row in ready}
            full: set[str] = set()  # methods whose ordinary runs hold all places but the kept one
            for row in rows:
                kind, count = self.s_Place(row)[0], slots.get(self.s_Place(row)[0], 0)
                coming = row["state"] in (*self.LIVE, "waiting") or row["folder"] in waits
                if self.s_Place(row) not in long or not coming or count < 2:
                    continue
                busy = sum(1 for other in rows if other["state"] in self.LIVE
                           and self.s_Place(other)[0] == kind and self.s_Place(other) not in long)
                if busy >= count - 1:
                    full.add(kind)
            kept = [row for row in allowed
                    if self.s_Place(row) in long or self.s_Place(row)[0] not in full]
            return sorted(kept, key=lambda row: (
                self.s_Place(row)[0] == "neat",
                (self.s_Place(row) in long) != (slots.get(self.s_Place(row)[0], 0) > 1),
                self.s_Place(row)[1]))
        except Exception:
            raise
        finally:
            pass

    def __m_gru_over(self, rows: list[dict[str, Any]], slots: dict[str, int]) -> bool:
        """True when no GRU of this round trains or will."""
        try:
            own = [row for row in rows if self.s_Place(row)[0] == "gru"]
            if not own or slots.get("gru", 0) < 1:
                return True
            return all(row["state"] in self.ENDED for row in own)
        except Exception:
            raise
        finally:
            pass

    def __m_over(
        self, rows: list[dict[str, Any]], slots: dict[str, int], places: tuple[Any, ...]
    ) -> bool:
        """True when all these runs have ended or will never start."""
        try:
            return all(
                row["state"] in self.ENDED or slots.get(self.s_Place(row)[0], 0) < 1
                for row in rows if self.s_Place(row) in places
            )
        except Exception:
            raise
        finally:
            pass
