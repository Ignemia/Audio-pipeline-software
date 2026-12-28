"""Keeps every generation of a run: how good each network was, its parents, and the network."""

import copy
import io
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.population_evaluator.utils import Population_Size


class PopulationLog:
    """One packed file per generation in the run's folder "population".

    The results of all networks stay. The networks themselves are far larger: once the next
    generation is born, only those stay that had children, are the user's or were among the best.
    With a file KEEP_ALL in the run's folder all of them stay.

    A page is a dict of equally long arrays: key, first and second (parents, -1 for none), error,
    score (nan when it was not measured), neurons, links, species and mark (MINE + LIKED + FRESH).
    """

    FOLDER: str = "population"
    KEEP_ALL: str = "keep_all"
    MINE: int = 1  # descends from a network the user inserted
    LIKED: int = 2  # a liked network or one of its descendants
    FRESH: int = 4  # was inserted just now, so it has no parents here
    BEST: int = 24  # networks of each generation that stay in any case
    FACTS: tuple[str, ...] = (
        "key", "first", "second", "error", "score", "neurons", "links", "species", "mark",
    )

    def __init__(self, folder: Path) -> None:
        """Bind a run's folder."""
        try:
            self.__m_folder: Path = Path(folder) / self.FOLDER
        except Exception as exc:
            raise RuntimeError("Failed to initialize PopulationLog") from exc
        finally:
            pass

    def m_write(
        self, generation: int, members: list[Any], facts: dict[str, dict[int, Any]]
    ) -> bool:
        """Keep a generation. facts: score, parents, species and mark, each by network number."""
        try:
            sizes = [Population_Size(genome) for genome in members]
            pairs = [(*facts["parents"].get(genome.key, ()), -1, -1)[:2] for genome in members]
            page: dict[str, np.ndarray] = {
                "key": np.array([genome.key for genome in members], dtype=np.int64),
                "first": np.array([pair[0] for pair in pairs], dtype=np.int64),
                "second": np.array([pair[1] for pair in pairs], dtype=np.int64),
                "error": np.array([-genome.fitness for genome in members], dtype=np.float32),
                "neurons": np.array([size["neurons"] for size in sizes], dtype=np.int32),
                "links": np.array([size["links"] for size in sizes], dtype=np.int32),
            }
            for name, kind, missing in (
                ("score", np.float32, np.nan), ("species", np.int32, 0), ("mark", np.uint8, 0),
            ):
                known = facts.get(name, {})
                page[name] = np.array([known.get(g.key, missing) for g in members], dtype=kind)
            page.update(self.s_Pack(members))
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            self.__m_save(generation, page)
            self.__m_thin(generation - 1, np.concatenate((page["first"], page["second"])))
            return True
        except Exception as exc:  # the training is worth more than its log
            AppLog.s_Failed(exc, f"generation {generation} was not logged")
            return False
        finally:
            pass

    def __m_save(self, generation: int, page: dict[str, np.ndarray]) -> bool:
        """Write a page whole."""
        try:
            packed = io.BytesIO()
            np.savez_compressed(packed, allow_pickle=False, **page)
            EvolutionRunFolder.s_Write(self.__m_path(generation), packed.getvalue())
            return True
        except OSError:
            raise
        finally:
            pass

    def __m_thin(self, generation: int, parents: np.ndarray) -> bool:
        """Drop the networks of a page that nobody will look for; their results stay."""
        try:
            kept = (self.__m_folder.parent / self.KEEP_ALL).is_file()
            if kept or not self.__m_path(generation).is_file():
                return False
            with np.load(self.__m_path(generation)) as stored:
                page = {name: stored[name] for name in stored.files}
            keep = np.isin(page["key"], parents) | (page["mark"] > 0)
            keep[np.argsort(page["error"])[: self.BEST]] = True
            for kind in ("node", "link"):
                counts = page[f"{kind}_count"]
                genes = np.repeat(keep, counts)
                for name in [name for name in page if name.startswith(f"{kind}_")]:
                    page[name] = counts * keep if name.endswith("_count") else page[name][genes]
            return self.__m_save(generation, page)
        except (OSError, ValueError, KeyError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_list(self) -> list[int]:
        """Return the generations that were kept."""
        try:
            return sorted(int(path.stem) for path in self.__m_folder.glob("*.npz"))
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_read(self, generation: int) -> dict[str, np.ndarray]:
        """Return the page of a generation, without the networks; empty when there is none."""
        try:
            stored = np.load(io.BytesIO(EvolutionRunFolder.s_Read(self.__m_path(generation))))
            return {name: stored[name] for name in self.FACTS}
        except (OSError, ValueError, KeyError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_network(self, generation: int, key: int, pattern: Any) -> Any:
        """Return one network, or None; pattern is any network of the run and lends its genes."""
        try:
            page = np.load(io.BytesIO(EvolutionRunFolder.s_Read(self.__m_path(generation))))
            places = np.flatnonzero(page["key"] == key)
            if places.size == 0 or pattern is None or not page["node_count"][places[0]]:
                return None
            place = int(places[0])
            nodes = self.s_Part(page["node_count"], place)
            links = self.s_Part(page["link_count"], place)
            genome = copy.copy(pattern)
            genome.key, genome.fitness = key, -float(page["error"][place])
            genome.nodes, genome.connections, genome.layer_plan = {}, {}, {}
            node_gene = next(iter(pattern.nodes.values()))
            link_gene = next(iter(pattern.connections.values()))
            for number, bias, slow, layer in zip(
                *(page[f"node_{name}"][nodes].tolist() for name in ("key", "bias", "time",
                                                                    "layer")), strict=True
            ):
                node = copy.copy(node_gene)
                node.key, node.bias, node.time_constant = number, bias, slow
                genome.nodes[number] = GeneGates.s_Plain(node)
                if layer >= 0:
                    genome.layer_plan[number] = layer
            for source, target, weight, on, mark in zip(
                *(page[f"link_{name}"][links].tolist() for name in ("source", "target", "weight",
                                                                    "on", "mark")), strict=True
            ):
                link = copy.copy(link_gene)
                link.key, link.weight, link.enabled = (source, target), weight, bool(on)
                link.innovation = mark
                genome.connections[(source, target)] = GeneGates.s_Plain(link)
            if "link_hold" in page.files:  # pages from before the gates have none
                for link, hold, reset in zip(
                    genome.connections.values(), page["link_hold"][links].tolist(),
                    page["link_reset"][links].tolist(), strict=True,
                ):
                    GeneGates.s_Set(link, hold, reset)
                for node, opened in zip(
                    genome.nodes.values(), page["node_open"][nodes].tolist(), strict=True
                ):
                    if opened != GeneGates.OPEN:
                        node.reset_bias = opened
            return genome
        except (OSError, ValueError, KeyError, StopIteration) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def __m_path(self, generation: int) -> Path:
        """Return the file of a generation."""
        try:
            return self.__m_folder / f"{generation:06d}.npz"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Part(counts: np.ndarray, place: int) -> slice:
        """Return where a network's genes are in the joined arrays."""
        try:
            first = int(counts[:place].sum())
            return slice(first, first + int(counts[place]))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Pack(members: list[Any]) -> dict[str, np.ndarray]:
        """Return the neurons and links of all networks, one after the other."""
        try:
            nodes, links = [], []
            for genome in members:
                plan = getattr(genome, "layer_plan", None) or {}
                nodes += [(key, node.bias, node.time_constant, plan.get(key, -1),
                           GeneGates.s_Bias(node))
                          for key, node in genome.nodes.items()]
                links += [(*ends, link.weight, link.enabled, link.innovation,
                           *GeneGates.s_Of(link))
                          for ends, link in genome.connections.items()]
            packed: dict[str, np.ndarray] = {
                "node_count": np.array([len(g.nodes) for g in members], dtype=np.int32),
                "link_count": np.array([len(g.connections) for g in members], dtype=np.int32),
            }
            for name, rows, fields in (
                ("node", nodes, (("key", np.int64), ("bias", np.float32), ("time", np.float32),
                                 ("layer", np.int16), ("open", np.float32))),
                ("link", links, (("source", np.int64), ("target", np.int64),
                                 ("weight", np.float32), ("on", np.bool_), ("mark", np.int64),
                                 ("hold", np.float32), ("reset", np.float32))),
            ):
                columns = list(zip(*rows, strict=True)) or [()] * len(fields)
                for column, (field, kind) in zip(columns, fields, strict=True):
                    packed[f"{name}_{field}"] = np.array(column, dtype=kind)
            return packed
        except Exception:
            raise
        finally:
            pass
