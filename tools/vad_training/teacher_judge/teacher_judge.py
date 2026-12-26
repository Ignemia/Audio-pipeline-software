"""Rates GRUs and evolved networks alike by the GRU's own rule."""

import pickle
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.teacher_rating.utils import Teacher_Losses, Teacher_Open_Noise
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure


class TeacherJudge:
    """A network that takes another one's place is compared with it on the same dev scenes."""

    LOUD: float = 1000.0  # added to the error of a GRU that is too loud: it loses to any other
    CALM: float = 0.85  # of the rule's limit: most noise when the opening point is chosen
    COARSE: tuple[float, ...] = tuple(float(step) for step in np.arange(-3.0, 3.01, 0.25))
    FINE: tuple[float, ...] = (-0.125, 0.0, 0.125)
    SCENES: int = 256  # training scenes on which the opening point is chosen

    def __init__(self, torch: Any, data: FormantTensorData, rule: TrainingRating) -> None:
        """Bind the scenes and the values of the Rating tab."""
        try:
            self.__m_torch: Any = torch
            self.__m_data: FormantTensorData = data
            self.m_rule: TeacherRating = TeacherRating()
            self.m_rule.m_from_dict(rule.m_to_dict())
            _, labels, targets = data.m_get("dev")
            self.m_floor: dict[str, Any] = Rating_Average_Voice(
                data.m_get("train")[2].cpu().numpy(), labels.cpu().numpy(), targets.cpu().numpy()
            )
            self.m_rule.m_floor = self.m_floor
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize TeacherJudge: {exc}") from exc
        finally:
            pass

    def m_measure(self, answers: Any, scenes: tuple[Any, Any, Any]) -> dict[str, Any]:
        """Return the facts about one network's answers (scenes, hops, outputs)."""
        try:
            facts = Rating_Measure(
                answers.float().cpu().numpy(), scenes[1].cpu().numpy(), scenes[2].cpu().numpy(),
                self.m_rule
            )
            return {**facts, "floor": self.m_floor}
        except Exception as exc:
            raise ValueError(f"network cannot be measured: {exc}") from exc
        finally:
            pass

    def m_rate_gru(self, stored: dict[str, Any]) -> float:
        """Return the rating of a stored GRU on the dev scenes."""
        try:
            scenes = self.__m_data.m_get("dev")
            answers = GruPlayer(self.__m_torch, stored, scenes[0].device).m_answers(scenes[0])
            return self.m_rule.m_rate(self.m_measure(answers, scenes))
        except Exception:
            raise
        finally:
            pass

    def m_error(self, stored: dict[str, Any]) -> float:
        """Return the training error of a stored GRU on the dev scenes, with LOUD if it is."""
        try:
            scenes = self.__m_data.m_get("dev")
            answers = GruPlayer(self.__m_torch, stored, scenes[0].device).m_answers(scenes[0])
            return self.m_judge_error(answers, scenes)
        except Exception:
            raise
        finally:
            pass

    def m_judge_error(self, answers: Any, scenes: tuple[Any, Any, Any]) -> float:
        """Return the training error of answers (scenes, hops, outputs), with LOUD when too loud.

        With goals it is what is missing to the most points.
        """
        try:
            if self.m_rule.m_has_goals():
                return 1.0 - self.m_rule.m_rate(self.m_measure(answers, scenes))
            error = float(Teacher_Losses(
                self.__m_torch, self.m_rule, answers[None], scenes[1], True
            )[0])
            if self.m_rule.m_is_specialist():
                return error
            noise = float(Teacher_Open_Noise(answers[None], scenes[1])[0])
            loud = noise >= self.m_rule.m_gru_noise_most
            return error + self.LOUD * loud
        except Exception as exc:
            raise ValueError(f"answers cannot be judged: {exc}") from exc
        finally:
            pass

    def m_facts(self, genomes: list[Any]) -> list[dict[str, Any]]:
        """Return the facts about evolved networks on the dev scenes."""
        try:
            scenes = self.__m_data.m_get("dev")
            return [self.m_measure(answers, scenes) for answers in self.__m_run(genomes, scenes)]
        except Exception:
            raise
        finally:
            pass

    def m_open(self, genome: Any) -> Any:
        """Return a copy whose first output opens the gate where the GRU's rule likes it best.

        Only the bias of that output moves. The training scenes decide.
        """
        try:
            scenes = tuple(part[: self.SCENES] for part in self.__m_data.m_get("train"))
            best = genome
            for steps in (self.COARSE, self.FINE):
                family = []
                for step in steps:
                    version = pickle.loads(pickle.dumps(best))
                    node, limit = version.nodes[N.OPEN], GenomeEditor.BIAS_LIMIT
                    node.bias = max(-limit, min(limit, node.bias + step))
                    family.append(version)
                marks = []
                for answers in self.__m_run(family, (scenes[0], scenes[1], scenes[2])):
                    facts = self.m_measure(answers, (scenes[0], scenes[1], scenes[2]))
                    calm = self.m_rule.m_is_specialist() or (
                        float(facts["open_noise"]) <= self.CALM * self.m_rule.m_gru_noise_most
                    )
                    marks.append((calm, self.m_rule.m_rate(facts)))
                best = family[max(range(len(family)), key=marks.__getitem__)]
            return best
        except Exception as exc:
            raise ValueError(f"no opening point: {exc}") from exc
        finally:
            pass

    def __m_run(self, genomes: list[Any], scenes: tuple[Any, Any, Any]) -> Any:
        """Return the answers of several networks (networks, scenes, hops, outputs)."""
        try:
            sound = scenes[0]
            inputs = NetworkShape.s_Inputs()
            network = EvolvedTorchNetwork(self.__m_torch, genomes, inputs, sound.device)
            with self.__m_torch.no_grad():
                return network.m_forward(sound.float())
        except Exception:
            raise
        finally:
            pass
