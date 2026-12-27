"""Three neurons in front of the output, each with one job."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.training_rating.utils import Rating_Groups


class AnswerNeurons:
    """"Own sound" is to be on while the sound of the network is heard, "refuses voices" for other
    voices, "refuses noise" for noise. They alone speak to the gate, the first one opens it and
    the others shut it, so it is known what every part of the answer comes from.

    Counts are those of ChipPopulation: noise, the own sound, then the other voices.
    """

    KEYS: tuple[int, ...] = (900_001, 900_002, 900_003)  # their numbers in every genome
    OWN: str = "own"
    OTHERS: str = "others"
    NOISE: str = "noise"
    ROLES: tuple[str, ...] = (OWN, OTHERS, NOISE)
    SIGNS: dict[str, int] = {OWN: 1, OTHERS: -1, NOISE: -1}
    NOTES: tuple[str, str, str] = ("Own sound", "Refuse voices", "Refuse noise")
    TITLES: dict[str, str] = {
        OWN: "own sound", OTHERS: "refuses voices", NOISE: "refuses noise"}

    @staticmethod
    def s_Facts(jobs: Any) -> dict[str, float]:
        """Return the three job values of one network as facts about it."""
        try:
            return {f"job_{role}": float(job)
                    for role, job in zip(AnswerNeurons.ROLES, jobs, strict=False)}
        except Exception as exc:
            raise ValueError(f"no job facts: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Loss(torch: Any, acts: Any, kinds: Any) -> Any:
        """Return how far the trait neurons of every network are from their jobs, for gradient
        training: acts is (networks, scenes, hops, 2 or 3) in (-1, 1), kinds (scenes, hops) a
        specialist's labels. A job counts when the scenes have both sides of it.
        """
        try:
            logit = N.LOGIT_GAIN * acts.float()
            own, noise, others = kinds == 1, kinds == 0, kinds < 0
            sides = ((own, noise | others), (others, own), (noise, own))
            found = []
            for place, (wanted, unwanted) in enumerate(sides[: acts.shape[-1]]):
                if not bool(wanted.any()) or not bool(unwanted.any()):
                    continue
                part, plus = logit[..., place], torch.nn.functional.softplus
                hit = (plus(-part) * wanted).sum(dim=(1, 2)) / wanted.sum()
                miss = (plus(part) * unwanted).sum(dim=(1, 2)) / unwanted.sum()
                found.append(0.5 * (hit + miss))
            if not found:
                return acts.new_zeros(acts.shape[0])
            return torch.stack(found).mean(dim=0)
        except Exception as exc:
            raise ValueError(f"the jobs cannot be trained: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Measured(torch: Any, acts: Any, kinds: Any) -> list[dict[str, float]]:
        """Return the job facts of every network; acts and kinds as for s_Loss."""
        try:
            groups = Rating_Groups(torch, kinds)
            on = (acts.float() > 0.0).float()
            counts = torch.einsum("nshr,gsh->nrg", on, groups).cpu().numpy()
            held = groups.sum(dim=(1, 2)).cpu().numpy()
            roles = AnswerNeurons.ROLES[: acts.shape[-1] if held[0] > 0 else 2]
            jobs = [AnswerNeurons.s_Job(role, counts[:, place], held)
                    for place, role in enumerate(roles)]
            return [AnswerNeurons.s_Facts([job[network] for job in jobs])
                    for network in range(len(counts))]
        except Exception as exc:
            raise ValueError(f"the jobs cannot be measured: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Shares(on: np.ndarray, held: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return in what share of the own sound, of other voices and of noise something is on.

        on is (networks, groups), held how many moments every group has. Every other voice
        counts the same.
        """
        try:
            shares = on / np.maximum(1.0, held)
            voices = [place for place in range(2, len(held)) if held[place] > 0]
            others = shares[:, voices].mean(axis=1) if voices else np.zeros(len(on))
            return shares[:, 1], others, shares[:, 0]
        except Exception as exc:
            raise ValueError(f"no shares: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Job(role: str, on: np.ndarray, held: np.ndarray) -> np.ndarray:
        """Return how well a neuron does its job, 0 to 1; 0.5 is guessing.

        Half is for being on when it should, half for being off when it should not. The two that
        refuse need not know what the other one is there for.
        """
        try:
            own, others, noise = AnswerNeurons.s_Shares(on, held)
            rest = 0.5 * (others + noise) if held[0] > 0 else others  # noise: no third group
            wanted, unwanted = {
                AnswerNeurons.OWN: (own, rest),
                AnswerNeurons.OTHERS: (others, own), AnswerNeurons.NOISE: (noise, own),
            }[role]
            return np.asarray(0.5 * (wanted + 1.0 - unwanted))
        except KeyError as exc:
            raise ValueError(f"there is no job {exc}") from exc
        finally:
            pass
