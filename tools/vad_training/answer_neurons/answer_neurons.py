"""Three neurons in front of the output, each with one job."""

from typing import Any

import numpy as np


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
