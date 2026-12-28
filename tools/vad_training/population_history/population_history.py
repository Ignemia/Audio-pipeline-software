"""All generations of a run as one table: results, families, and the networks behind them."""

from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.population_log import PopulationLog


class PopulationHistory:
    """A row is one network in one generation; one that lives on has a row in each of them.

    Rows are only added, so the number of a row stays valid while the run goes on.
    """

    COLUMNS: tuple[str, ...] = (*PopulationLog.FACTS, "generation", "place")

    def __init__(self, folder: Path) -> None:
        """Bind a run's folder."""
        try:
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(folder)
            self.__m_log: PopulationLog = PopulationLog(folder)
            self.__m_read: list[int] = []
            self.__m_pages: list[dict[str, np.ndarray]] = []
            self.__m_index: dict[str, dict[Any, Any]] = {}
            self.m_rows: dict[str, np.ndarray] = {name: np.zeros(0) for name in self.COLUMNS}
        except Exception as exc:
            raise RuntimeError("Failed to initialize PopulationHistory") from exc
        finally:
            pass

    def m_update(self) -> bool:
        """Read the generations that are new; True when there were any."""
        try:
            known = set(self.__m_read)
            fresh = [number for number in self.__m_log.m_list() if number not in known]
            for number in fresh:
                page = self.__m_log.m_read(number)
                if not page:
                    continue
                count = page["key"].size
                page["generation"] = np.full(count, number)
                page["place"] = np.argsort(np.argsort(page["error"], kind="stable")) + 1
                self.__m_read.append(number)
                self.__m_pages.append(page)
            if fresh and self.__m_pages:
                self.__m_index = {}
                self.m_rows = {name: np.concatenate([page[name] for page in self.__m_pages])
                               for name in self.COLUMNS}
            return bool(fresh)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_best(self) -> int:
        """Return the row of the best network of the latest generation, -1 without any."""
        try:
            if not self.__m_read:
                return -1
            latest = np.flatnonzero(self.m_rows["generation"] == max(self.__m_read))
            return int(latest[np.argmin(self.m_rows["error"][latest])])
        except (ValueError, KeyError) as exc:
            return AppLog.s_Expected(exc, -1)
        finally:
            pass

    def m_mine(self) -> np.ndarray:
        """Return which rows belong to the user: inserted or liked networks and descendants."""
        try:
            return self.m_rows["mark"].astype(np.int64) > 0
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros(0, dtype=bool))
        finally:
            pass

    def __m_get_index(self) -> dict[str, dict[Any, Any]]:
        """Return who is where and who comes from whom; made once for each new generation."""
        try:
            if self.__m_index:
                return self.__m_index
            columns = [self.m_rows[name].tolist()
                       for name in ("key", "generation", "first", "second")]
            rows: dict[Any, Any] = {}
            born: dict[Any, Any] = {}
            parents: dict[Any, Any] = {}
            children: dict[Any, Any] = {}
            for row, (key, time, one, two) in enumerate(zip(*columns, strict=True)):
                rows[key, time] = row
                if key not in born or time < born[key]:
                    born[key] = time
                if key in parents:
                    continue
                parents[key] = {parent for parent in (one, two) if parent >= 0}
                for parent in parents[key]:
                    children.setdefault(parent, set()).add(key)
            self.__m_index = {"rows": rows, "born": born, "parents": parents,
                              "children": children}
            return self.__m_index
        except Exception:
            raise
        finally:
            pass

    def m_family(self, row: int) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        """Return the lines (older row, younger row) to all ancestors and to all descendants."""
        try:
            index, key = self.__m_get_index(), int(self.m_rows["key"][row])
            rows, born = index["rows"], index["born"]
            found: list[list[tuple[int, int]]] = []
            for ways, up in ((index["parents"], True), (index["children"], False)):
                seen, ahead, lines = {key}, [key], []
                while ahead:
                    here = ahead.pop()
                    for there in ways.get(here, ()):
                        older, younger = (there, here) if up else (here, there)
                        time = born.get(younger, -1)
                        line = (rows.get((older, time - 1)), rows.get((younger, time)))
                        if None not in line:  # a network of the round before has no row here
                            lines.append(line)
                        if there not in seen:
                            seen.add(there)
                            ahead.append(there)
                found.append(lines)
            return found[0], found[1]
        except Exception as exc:
            raise ValueError(f"no family for row {row}: {exc}") from exc
        finally:
            pass

    def m_network(self, row: int) -> Any:
        """Return the network of a row; None when it was not kept."""
        try:
            generation, key = (int(self.m_rows[name][row]) for name in ("generation", "key"))
            kept = self.__m_link.m_read_genome(generation)
            if kept is not None and kept.key == key:
                return kept
            pattern = kept if kept is not None else self.__m_link.m_read_genome()
            return self.__m_log.m_network(generation, key, pattern)
        except (IndexError, KeyError, AttributeError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_describe(self, row: int, family: tuple[list[Any], list[Any]]) -> str:
        """Return what is known about a network, one fact per line."""
        try:
            facts = {name: self.m_rows[name][row] for name in self.COLUMNS}
            count = int((self.m_rows["generation"] == facts["generation"]).sum())
            lines = [
                f"Error {facts['error']:.3f}: place {int(facts['place']):,} of {count:,}"
            ]
            if np.isfinite(facts["score"]):
                lines.append(f"Final score on training scenes {100.0 * facts['score']:.1f}")
            lines.append(f"{int(facts['neurons']):,} hidden neurons, {int(facts['links']):,} "
                         "connections")
            own = {int(facts[name]) for name in ("first", "second") if facts[name] >= 0}
            ages = self.m_rows["generation"][self.m_rows["key"] == facts["key"]]
            lines.append(f"Lived from generation {int(ages.min()):,} to {int(ages.max()):,}")
            if own:
                lines.append(f"{len(own)} parent{'s' if len(own) > 1 else ''}, "
                             f"{len({a for a, _ in family[0]}):,} ancestors drawn")
            direct = self.m_rows["key"][
                (self.m_rows["first"] == facts["key"]) | (self.m_rows["second"] == facts["key"])
            ]
            if direct.size:
                young = {int(self.m_rows["key"][b]) for _, b in family[1]}
                lines.append(f"{len(set(direct.tolist())):,} children, {len(young):,} descendants")
                errors = self.m_rows["error"][[b for _, b in family[1]]]
                lines.append(f"Best descendant: error {float(errors.min()):.3f}" if errors.size
                             else "")
            mark = int(facts["mark"])
            for flag, text in ((PopulationLog.FRESH, "You inserted it here"),
                               (PopulationLog.MINE, "Descends from one of your designs"),
                               (PopulationLog.LIKED, "Liked, or descends from a liked network")):
                if mark & flag:
                    lines.append(text)
                    if flag == PopulationLog.FRESH:
                        break
            return "\n".join(line for line in lines if line)
        except (IndexError, KeyError, ValueError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass
