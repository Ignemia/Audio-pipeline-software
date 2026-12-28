"""Says in words what a trait is."""

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.network_canvas.utils import Network_Names
from tools.vad_training.trait import Trait


class TraitWords:
    """An input is a band of the sound, or its average or movement within a lookback time."""

    SIGNS: dict[int, str] = {1: "+", -1: "\u2212"}
    KINDS: tuple[str, str] = ("average", "movement")

    @staticmethod
    def s_Input(place: int, times: tuple[float, ...]) -> str:
        """Return the name of an input, from 0."""
        try:
            bands = Network_Names(N.OUTPUT_COUNT)[0]
            band = bands[place % len(bands)]
            if place < len(bands):
                return band
            step, rest = divmod(place - len(bands), len(TraitWords.KINDS) * len(bands))
            time = f" {times[step]:g} ms" if step < len(times) else ""
            return f"{band} {TraitWords.KINDS[rest // len(bands)]}{time}"
        except (IndexError, ZeroDivisionError) as exc:
            return AppLog.s_Expected(exc, f"input {place + 1}")
        finally:
            pass

    @staticmethod
    def s_Heard(trait: Trait, times: tuple[float, ...], number: int) -> list[str]:
        """Return what a neuron of a trait hears, every input and neuron with its sign."""
        try:
            return [TraitWords.SIGNS[sign] + (
                TraitWords.s_Input(-source - 1, times) if source < 0
                else TraitWords.s_Neuron(source))
                for source, target, sign in trait.m_links if target == number]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Neuron(number: int) -> str:
        """Return the letter of a neuron of a trait, from 1."""
        try:
            return chr(ord("A") + number - 1)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Job(trait: Trait) -> str:
        """Return the note that says which trait neuron a trait leads into."""
        try:
            return AnswerNeurons.NOTES[AnswerNeurons.ROLES.index(trait.m_job)]
        except ValueError:
            return ""
        finally:
            pass

    @staticmethod
    def s_Short(trait: Trait, times: tuple[float, ...]) -> str:
        """Return the trait in one line, for a list. Only a trait of several neurons names them.
        What the trait neuron itself hears stands alone.
        """
        try:
            parts, several = [], trait.m_neurons() > 1
            for number in range(0 if trait.m_job else 1, trait.m_neurons() + 1):
                heard = " ".join(TraitWords.s_Heard(trait, times, number)).replace(
                    " Hz", "").replace("average", "avg").replace("movement", "mov")
                if heard:
                    named = several and number
                    parts.append(f"{TraitWords.s_Neuron(number)}({heard})" if named else heard)
            return " ".join(parts)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Long(trait: Trait, times: tuple[float, ...], most: float) -> str:
        """Return what it is made of and what it does; most are the points of a perfect network."""
        try:
            better, lines = "more" if trait.m_effect > 0.0 else "fewer", []
            job = TraitWords.s_Job(trait)
            end = job.lower() if job else "gate"
            direct = {source for source, target, _ in trait.m_links if target == Trait.GATE}
            for number in range(1, trait.m_neurons() + 1):
                heard = ", ".join(TraitWords.s_Heard(trait, times, number))
                way = f" \u2192 {end}" if number in direct else ""
                lines.append(f"{TraitWords.s_Neuron(number)}: {heard or 'anything'}{way}")
            into = TraitWords.s_Heard(trait, times, Trait.GATE) if job else []
            if any(source < 0 for source, target, _ in trait.m_links if target == Trait.GATE):
                lines.append(f"{job}: " + ", ".join(
                    part for part in into if len(part) > 2))
            return "\n".join([
                *lines, f"{abs(trait.m_effect) * most:,.0f} points {better} with it, "
                f"{abs(trait.m_sure):.1f} times clearer than chance",
                f"found in generation {trait.m_found:,}"])
        except Exception:
            raise
        finally:
            pass
