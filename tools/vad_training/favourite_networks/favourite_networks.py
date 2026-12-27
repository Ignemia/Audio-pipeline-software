"""Remembers which networks the user likes, for each sound of the specialists."""

import copy
import pickle
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import LookbackInputs
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram


class FavouriteNetworks:
    """Kept in <runs>/specialists/favourites/<sound>/<mark>.pkl until the user takes one back.

    A NEAT or HYBRID training of the sound gets a new one at once, and every later one gets all of
    them when it begins. A favourite that was taken back leaves a <mark>.gone behind, because a
    stopped training that goes on may still know it. Pickles are our own files.
    """

    FOLDER: str = "favourites"
    KEPT: str = ".pkl"
    GONE: str = ".gone"
    METHODS: tuple[TrainingMethod, ...] = (TrainingMethod.NEAT, TrainingMethod.HYBRID)

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder."""
        try:
            self.__m_root: Path = Path(root) / self.FOLDER
        except TypeError as exc:
            raise RuntimeError("Failed to initialize FavouriteNetworks") from exc
        finally:
            pass

    @staticmethod
    def s_Breeds(home: StepFolder) -> bool:
        """Return whether favourites take part in a training. A round that makes the best network
        smaller has only that one as its aim.
        """
        try:
            step = home.m_step()
            return (step is not None and step.m_method in FavouriteNetworks.METHODS
                    and not step.m_smaller and home.m_column in TrainingProgram.SOUNDS)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Running(program: Path | None, column: str) -> StepFolder | None:
        """Return the training of a sound that is not complete and breeds favourites."""
        try:
            homes = [] if program is None else StepFolder.s_All(program, column)
            if not homes or homes[-1].m_done() is not None:
                return None
            return homes[-1] if FavouriteNetworks.s_Breeds(homes[-1]) else None
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Hears(home: StepFolder, genome: Any) -> bool:
        """Return whether a network uses only inputs that this training has."""
        try:
            program = StepFolder.s_Program(home.m_round)
            if program is None:
                return False
            most = LookbackInputs.s_Count(len(program.m_sounds[home.m_column].m_times()))
            return all(source >= -most for source, _ in genome.connections)
        except Exception:
            raise
        finally:
            pass

    def __m_file(self, column: str, mark: str, ending: str = KEPT) -> Path:
        """Return the file of a favourite."""
        try:
            return self.__m_root / column / f"{mark}{ending}"
        except Exception:
            raise
        finally:
            pass

    def m_marks(self, column: str) -> set[str]:
        """Return the marks of all favourites of a sound."""
        try:
            return {path.stem for path in (self.__m_root / column).glob(f"*{self.KEPT}")}
        except OSError:
            return set()
        finally:
            pass

    def m_all(self, column: str) -> list[LikedNetwork]:
        """Return the favourites of a sound, the newest first; one that cannot be read is left out.
        """
        try:
            found = []
            for path in (self.__m_root / column).glob(f"*{self.KEPT}"):
                try:
                    liked = pickle.loads(EvolutionRunFolder.s_Read(path))
                    found.append((path.stat().st_mtime, liked.m_mark, liked))
                except (OSError, pickle.UnpicklingError, EOFError, AttributeError) as exc:
                    print(f"a favourite cannot be read: {path.name}: {exc}", flush=True)
            return [liked for *_, liked in sorted(found, key=lambda one: one[:2], reverse=True)]
        except OSError:
            return []
        finally:
            pass

    def m_like(self, column: str, liked: LikedNetwork, program: Path | None) -> bool:
        """Keep a favourite; True when a training of the newest program takes it over now."""
        try:
            path = self.__m_file(column, liked.m_mark)
            path.parent.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(path, pickle.dumps(liked))
            self.__m_file(column, liked.m_mark, self.GONE).unlink(missing_ok=True)
            home = self.s_Running(program, column)
            return home is not None and self.s_Hears(home, liked.m_genome) and (
                EvolutionRunFolder(home.m_path).m_send_command(EvolutionRunFolder.LIKE, liked))
        except OSError:
            raise
        finally:
            pass

    def m_forget(self, column: str, mark: str, program: Path | None) -> bool:
        """Take a favourite back; False when it was none."""
        try:
            path = self.__m_file(column, mark)
            if not path.is_file():
                return False
            path.replace(self.__m_file(column, mark, self.GONE))
            home = self.s_Running(program, column)
            if home is not None:
                link = EvolutionRunFolder(home.m_path)
                link.m_send_command(link.FORGET, mark)
            return True
        except OSError:
            raise
        finally:
            pass

    def m_deliver(self, home: StepFolder) -> int:
        """The process of a training that begins or goes on: hand it all favourites of its sound.

        One that is meant to start from nothing gets only what was liked in itself. Returns how
        many; a training that has one already ignores it.
        """
        try:
            if not self.s_Breeds(home):
                return 0
            link, count, step = EvolutionRunFolder(home.m_path), 0, home.m_step()
            for path in (self.__m_root / home.m_column).glob(f"*{self.GONE}"):
                link.m_send_command(link.FORGET, path.stem)
            for liked in self.m_all(home.m_column):
                own = bool(liked.m_folder) and Path(liked.m_folder).resolve() == home.m_path
                if own or not (step and step.m_fresh):
                    fitted = copy.copy(liked)  # the mark stays that of the liked one
                    fitted.m_genome = MethodHandover.s_Fit(liked.m_genome)
                    count += int(link.m_send_command(link.LIKE, fitted))
            return count
        except Exception as exc:
            print(f"the favourites were not handed over: {exc}", flush=True)
            return 0
        finally:
            pass
