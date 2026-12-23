"""The words next to a run's network, scoped to EvolutionOverviewTab."""

from typing import Any

from tools.vad_training.network_canvas.utils import Network_From_Model, Network_Trim
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_rating import TrainingRating


def Overview_Step(records: list[dict[str, Any]], index: int) -> str:
    """Say what a picked step was; such runs keep one version, so that one is drawn instead."""
    try:
        picked, best = records[index], records[-1].get("best_dev_loss")
        kept = next(record for record in records if record.get("best_dev_loss") == best)
        text = f"Step {int(picked['step']):,}: error {picked.get('dev_loss', 0.0):.3f}"
        number, where = picked.get("generation"), ""
        if number is not None:  # only the first line of a generation says where it comes from
            origin = next((record["origin"] for record in records
                           if record.get("generation") == number and record.get("origin")), "")
            where = f"\nGeneration {int(number)}" + (f": {origin}" if origin else "")
        if picked is kept:
            return f"{text}, the best version so far{where}"
        step = f"{int(kept['step']):,}"
        return f"{text}\nOnly the best version is kept: the drawing shows step {step}{where}"
    except (IndexError, KeyError, StopIteration):
        return ""
    finally:
        pass


def Overview_Describe(
    row: dict[str, Any], model: dict[str, Any] | None, rule: TrainingRating
) -> str:
    """Return the facts about a run and its front runner, one per line."""
    try:
        lines = [row["ended"]] if row.get("ended") else []
        if model is None:
            return "\n".join([*lines, "Results appear here once the run has started."])
        size = row.get("size")
        if size:
            lines.append(f"{size['neurons']:,} hidden neurons, {size['links']:,} connections")
        if model.get("units"):
            depth, units = model["units"]
            widths = model.get("widths") or []
            if len(set(widths)) > 1:
                units = ", ".join(str(width) for width in widths)
            lines.append(f"{depth} layer(s) of {units} units; the most important are drawn")
        else:
            view = Network_Trim(Network_From_Model(model))
            hidden = sum(1 for node in view["nodes"] if node["id"] >= model["outputs"])
            unused = len(model["layers"]) - model["outputs"] - hidden
            lines.append(f"{max(model['layers'])} hidden layer(s)")
            if unused:
                lines.append(f"{unused} neurons have no effect and are not drawn")
        helper = TeacherRating.s_Is(row["spec"])
        if row["rating"] is not None:
            lines.append(f"{'Score as a teacher' if helper else 'Rating'} "
                         f"{100 * row['rating']:.1f}")
        if row["auc"] is not None:
            lines.append(f"Opening error {100 * (1.0 - row['auc']):.1f} %")
        kinds = rule.s_DescribeKinds(row["facts"] or {})
        if kinds:
            lines.append(f"Right kind: {kinds}")
        if row["resonance"] is not None:
            facts = row["facts"]
            lines.append(f"Resonance {100 * row['resonance']:.1f} (average voice: 50)")
            if helper:
                for name, key in (("Speech", "open_speech"), ("Whispers", "open_whisper"),
                                  ("Singing", "open_singing"), ("Noise", "open_noise")):
                    if facts.get(key) is not None:
                        lines.append(f"{name} let through {facts[key]:.0%}")
            else:
                lines.append(f"Noise let through {facts['noise']:.0%}")
                for name, key in (("Whispers", "whisper"), ("Singing", "singing")):
                    if facts.get(key) is not None:
                        lines.append(f"{name} dropped as noise {facts[key]:.0%}")
            cut = rule.m_size_cut(facts.get("neurons"), facts.get("links"))
            if cut > 0.0:
                lines.append(f"Rating lost for the network's size {min(1.0, cut):.1%}")
            problems = rule.m_problems(facts)
            lines.append(f"{'Not used as a result' if helper else 'Not accepted'}: "
                         + ", ".join(problems) if problems else "Accepted")
        if row["best"] is not None:
            lines.append(f"Error {row['best']:.3f}")
        if model.get("generation"):
            lines.append(f"Found in generation {int(model['generation']):,}")
        liked = row["status"].get("liked") or {}
        if liked.get("networks"):
            lines.append(
                f"{liked['networks']} liked network(s), {liked['family']:,} relatives alive, "
                f"preferred for {liked['left']:,} more generations"
            )
        if row.get("origin"):
            lines.append(f"Started from {row['origin']}")
        return "\n".join(lines)
    except Exception:
        return ""
    finally:
        pass
