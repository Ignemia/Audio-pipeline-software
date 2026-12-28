"""Words and curves of the models viewer, scoped to ModelsPage."""

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.goal_watch import GoalWatch
from tools.vad_training.model_card import ModelCard
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.program_cell import ProgramCell
from tools.vad_training.round_time import RoundTime
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram

SAME_ERROR = 1e-3  # the kept errors are rounded


def Models_Open(column: str, rows: list[dict[str, dict[str, Any]]]) -> tuple[int, dict[str, Any]]:
    """Return the stage a network is in and its row there; 0 without one.

    A network that is done stays in its stage until any network begins the next one. Before that
    it would be held against goals that nobody has trained for.
    """
    try:
        planned = [(stage, steps[column]) for stage, steps in enumerate(rows, 1)
                   if column in steps]
        planned = [cell for cell in planned
                   if any(row["homes"] for row in rows[cell[0] - 1].values())] or planned
        begun = [cell for cell in planned if cell[1]["homes"] or cell[1]["over"]]
        open_ = [cell for cell in planned if not cell[1]["over"]]
        return (open_ or begun or planned or [(0, {})])[0 if open_ else -1]
    except (KeyError, IndexError, TypeError) as exc:
        return AppLog.s_Expected(exc, (0, {}))
    finally:
        pass


def Models_Scored(
    entry: dict[str, Any], column: str, rows: list[dict[str, dict[str, Any]]], now: int
) -> dict[str, Any]:
    """Return a training with goals, score, how close it is to the goals of its stage, and
    whole, its points in any stage.

    Goals may change while the current program, now, runs. A training without goals is held
    against those of the stage that its network is in; when there are none either, the score is
    its rating or its right answers.
    """
    try:
        home, goals = entry["home"], entry["goals"]
        if home is not None and entry["program"] == now and home.m_stage <= len(rows):
            step = rows[home.m_stage - 1].get(column)
            goals = step["step"].m_goals if step else goals
        _, row = Models_Open(column, rows)
        if not goals.m_asked() and row:
            goals = row["step"].m_goals
        score, most = Models_Score(entry["values"], goals)
        return {**entry, "goals": goals, "score": score, "most": most,
                "whole": StepGoals.s_Whole(entry["values"])}
    except (KeyError, TypeError, AttributeError) as exc:
        return AppLog.s_Expected(
            exc, {**entry, "goals": StepGoals(), "score": None, "most": 0.0, "whole": None})
    finally:
        pass


def Models_Score(
    values: dict[str, float | None], goals: StepGoals
) -> tuple[float | None, float]:
    """Return points and those of a perfect network; without goals a value in percent and 0."""
    try:
        if all(value is None for value in values.values()):
            return None, 0.0
        points, whole = goals.m_points(values), values.get("rating")
        return points or (values.get("right") if whole is None else whole, 0.0)
    except (AttributeError, TypeError) as exc:
        return AppLog.s_Expected(exc, (None, 0.0))
    finally:
        pass


def Models_Words(score: float | None, most: float, whole: bool = True) -> str:
    """Return a score as text; whole says those of a perfect network as well."""
    try:
        if score is None:
            return ""
        if not most:
            return f"{score:.1f} %"
        return GoalPoints.s_Words(score, most) if whole else f"{score:,.0f}"
    except (TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Models_Card(
    column: str, rows: list[dict[str, dict[str, Any]]], made: list[dict[str, Any]]
) -> tuple[str, str, tuple[str, str], str]:
    """Return the best network's points as a whole and in its stage, what is done now with a
    colour, and the goal of the stage.

    made are the trainings of the current program: older programs do not count for the score. All
    are held against the goals of the stage that the network is in now.
    """
    try:
        stage, row = Models_Open(column, rows)
        goals = row["step"].m_goals if row else StepGoals()
        scores: list[Any] = [(*Models_Score(one["values"], goals), one["values"]) for one in made]
        known: list[Any] = [one for one in scores if one[0] is not None]
        best = max(known, key=lambda one: one[0], default=None)
        best = best or (None, 0.0, {})
        value = Models_Words(StepGoals.s_Whole(best[2]), ShownSchemes.c_Whole.m_most())
        small = Models_Words(best[0], best[1])
        small = f"in its stage {small}" if small else ""
        if not row:
            words = "not in the program" if rows else "no program was started yet"
            return value, small, (words, T.MUTED), ""
        words, tone = ProgramCell.s_Words(row["step"], row)
        goal = goals.m_words(row["values"])
        words = words.removesuffix(goal).rstrip(" \u00b7") if goal else words
        if row["state"] in SpecialistRound.AT_WORK:
            words = f"{words} \u00b7 {RoundTime.s_Short(RoundTime.s_Left(row)) or 'training'}"
        return value, small, (f"Stage {stage} \u00b7 {words or 'waits'}", tone), goal
    except (KeyError, IndexError, TypeError) as exc:
        return AppLog.s_Expected(exc, ("", "", ("", T.MUTED), ""))
    finally:
        pass


def Models_Cards(
    ui: Any, page: Any, on_open: Callable[[str], Any], on_first: Callable[[str], Any]
) -> dict[str, ModelCard]:
    """Return the cards of the six networks, side by side in the page's first row."""
    try:
        cards, line = {}, ui.CTkFrame(page, fg_color="transparent")
        line.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        titles = zip(TrainingProgram.COLUMNS, TrainingProgram.TITLES, strict=True)
        for place, (column, title) in enumerate(titles):
            line.grid_columnconfigure(place, weight=1, uniform="card")
            card = ModelCard(line, title, partial(on_open, column), partial(on_first, column))
            card.m_frame.grid(row=0, column=place, sticky="ew", padx=(6 if place else 0, 0))
            cards[column] = card
        return cards
    except Exception:
        raise
    finally:
        pass


def Models_Work(
    column: str, rows: list[dict[str, dict[str, Any]]], favourite: str
) -> tuple[bool | None, tuple[int, int] | None]:
    """Return whether a network has priority, and how many of its generation are tested.

    None when it neither trains nor has priority, and when a training does not count networks.
    """
    try:
        works = [steps[column]["status"] for steps in rows if column in steps
                 and steps[column]["state"] in SpecialistRound.AT_WORK]
        first = column == favourite if works or column == favourite else None
        count = works[0].get("candidates") if works else None
        if works and count is None and works[0].get("batches"):  # began before it was counted
            whole, status = int(works[0].get("population", 0)), works[0]
            count = (whole * int(status.get("tested", 0)) // int(status["batches"]), whole)
        return first, (int(count[0]), int(count[1])) if count else None
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        return AppLog.s_Expected(exc, (None, None))
    finally:
        pass


def Models_Line(entry: dict[str, Any]) -> tuple[str, tuple[str, ...], str]:
    """Return a training as a line of the list."""
    try:
        text = Models_Words(entry["whole"], ShownSchemes.c_Whole.m_most(), False)
        tone = "good" if entry["kept"] else ""
        if entry["failed"]:
            text, tone = "failed", "bad"
        elif entry["done"] is None and entry["state"] in ("running", "paused"):
            tone = "busy"
        return entry["key"], (entry["title"], entry["method"], text), tone
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, (str(entry.get("key", "")), ("", "", ""), ""))
    finally:
        pass


def Models_Reached(
    record: dict[str, Any], goals: StepGoals
) -> tuple[float | None, float]:
    """Return the score of the best network at a line of the history; older lines have none."""
    try:
        facts = record.get("facts")
        return Models_Score(StepGoals.s_Values(facts), goals) if facts else (None, 0.0)
    except (TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, (None, 0.0))
    finally:
        pass


def Models_Curve(store: EvolutionRunStore, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the trainings of a program, the oldest first, for ProgressChart.

    A training whose history does not say what its best network reached has one point: its score.
    """
    try:
        methods = dict(T.METHODS.values())
        steps, scheme = [], ShownSchemes.c_Stage
        for entry in entries:
            home, records = entry["home"], store.m_read_history(Path(entry["folder"]))
            known = [Models_Reached(record, entry["goals"]) for record in records]
            if all(score is None for score, _ in known):
                known = [(entry["score"], entry["most"])]
            values = [score / (most or 100.0) for score, most in known if score is not None]
            step = home.m_step() if home is not None else None
            place = f"{home.m_stage}.{home.m_turn} \u00b7 " if home is not None else ""
            steps.append({
                "key": entry["key"], "colour": methods[entry["method"]], "values": values,
                "name": place + entry["method"], "used": 1.0,
                "minutes": max(1.0, step.m_time() if step else 1.0),
                "goal": scheme.m_met() / scheme.m_most() if entry["goals"].m_asked() else 0.0,
            })
        return steps
    except Exception as exc:
        raise ValueError(f"no curve: {exc}") from exc
    finally:
        pass


def Models_Facts(
    column: str, entry: dict[str, Any], row: dict[str, Any], record: dict[str, Any] | None,
    program: str = "",
) -> str:
    """Return what is known about the network drawn, one fact per line."""
    try:
        lines = []
        if record is not None:
            best = Models_Words(*Models_Reached(record, entry["goals"]))
            lines.append(f"Error {record.get('dev_loss', 0.0):.3f}, best so far "
                         f"{record.get('best_dev_loss', 0.0):.3f}")
            if best:
                lines.append(f"Best so far: {best}")
            return "\n".join(lines)
        goals = entry["goals"]
        if entry["whole"] is not None:
            whole = Models_Words(entry["whole"], ShownSchemes.c_Whole.m_most())
            lines.append(f"Whole network {whole}")
        if entry["most"] and entry["score"] is not None:
            lines.append(f"In its stage {Models_Words(entry['score'], entry['most'])}, "
                         f"{ShownSchemes.c_Stage.m_met():,.0f} is every goal just reached")
        order = list(StepGoals.NAMES)
        order.append(order.pop(order.index("right")))  # the sum of the others comes last
        asked, missing = goals.m_asked(), goals.m_missing(entry["values"])
        for name in sorted({"right", *StepGoals.s_Names(column)}, key=order.index):
            value = entry["values"].get(name)
            if value is None:
                continue
            goal = ""
            if name in asked:
                sign = "at most " if name == StepGoals.SIZE else ""
                there = "" if name in missing else ", reached"
                goal = f"  (goal {sign}{asked[name]:g} %{there})"
            lines.append(f"{StepGoals.NAMES[name].capitalize()} {value:.1f} %{goal}")
        size = row.get("size")
        if size:
            cost = StepGoals.s_Cost(entry["values"])
            price = entry["values"].get("price")
            lines.append(f"{size['neurons']:,} neurons, {size['links']:,} connections"
                         + ("" if price is None else f", price {price:,.1f}")
                         + (f", cost {cost:.1f} % of the points" if cost else ""))
        lines.append(f"{entry['method']} \u00b7 {row['at']}")
        lines += Models_Left(entry, row)
        if program:
            lines.append(f"Program {entry['program']}: {program}")
        if entry["failed"]:
            lines.append("This training failed")
        elif entry["done"] is not None and column in TrainingProgram.SOUNDS:
            lines.append("Became the front runner" if entry["kept"] else
                         "Not better than the front runner of that time")
        return "\n".join(lines)
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Models_Left(entry: dict[str, Any], row: dict[str, Any]) -> list[str]:
    """Return the line that says when the round of a training ends; none when nobody knows."""
    try:
        home = entry.get("home")
        step = home.m_step() if home is not None else None
        if home is None or step is None:
            return []
        note = GoalWatch.s_Note(home.m_path)
        left = RoundTime.s_Left({**row, "step": step, "home": home, "reached": note})
        words = RoundTime.s_Words(left, step.m_stays(), bool(note))
        return [words] if words else []
    except (KeyError, TypeError, AttributeError) as exc:
        return AppLog.s_Expected(exc, [])
    finally:
        pass


def Models_Waiting(entry: dict[str, Any], row: dict[str, Any], start: dict[str, Any] | None) -> str:
    """Return what a training does that has no network yet, and what is drawn instead."""
    try:
        status = row["status"]
        count, batches = int(status.get("population", 0)), int(status.get("batches", 0))
        lines = ["No result yet."]
        if count:
            lines.append(f"The first generation is tested: {count:,} networks.")
        if "tested" in status and batches:
            done = int(status["tested"])
            lines.append(f"{done} of {batches} parts done")
            if done:
                left = (batches - done) * float(status["batch_seconds"]) / 60.0
                lines.append(f"First result in about {max(1, round(left))} min")
        lines.append("Its best network and the numbers appear when that is complete.")
        if start is not None:
            lines += ["", "Drawn is the network it starts from:"]
            points = Models_Words(*Models_Score(start["values"], entry["goals"]))
            if points:
                lines.append(f"program {start['program']}, {points} in this stage")
        lines += ["", entry["method"], *Models_Left(entry, row)]
        return "\n".join(lines)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return AppLog.s_Expected(exc, "No result yet.")
    finally:
        pass


def Models_Newest(link: EvolutionRunFolder, records: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the best network tested so far in the newest generation; None without one.

    A run that wrote no leader file has the winner of its last complete generation.
    """
    try:
        newest = max((int(one["generation"]) for one in records), default=-1)
        page = GenerationLeader.s_Read(link, newest)
        if page is not None:
            return page
        if not records:
            return None
        number = int(records[-1]["generation"])
        if "step" not in records[-1]:
            genome = link.m_read_genome(number)
            error = float(records[-1].get("batch_loss", records[-1]["dev_loss"]))
            return None if genome is None else {
                "generation": number, "error": error, "network": genome}
        known = CandidateLog(link.m_path).m_read()
        last = max((one["generation"] for one in known), default=0)
        best = min((one for one in known if one["generation"] == last),
                   key=lambda one: one["error"], default=None)
        return None if best is None else {
            "generation": last, "error": best["error"], "network": best}
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, None)
    finally:
        pass


def Models_Kept(link: EvolutionRunFolder, page: dict[str, Any]) -> Any:
    """Return the network of Models_Newest; for a GRU with the place of its values, which are
    kept when its generation is complete.
    """
    try:
        network = page["network"]
        if not isinstance(network, dict) or network.get(CandidateLog.HOME):
            return network
        same = [one for one in CandidateLog(link.m_path).m_read()
                if one["generation"] == page["generation"]]
        best = min(same, key=lambda one: abs(one["error"] - page["error"]), default=None)
        close = best is not None and abs(best["error"] - page["error"]) < SAME_ERROR
        return best if close else network
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, page.get("network"))
    finally:
        pass


def Models_Leader(entry: dict[str, Any], page: dict[str, Any]) -> str:
    """Return what is known about the best network of the newest generation."""
    try:
        lines, network = [f"Error {page['error']:.3f}"], page["network"]
        if not isinstance(network, dict):
            size = Population_Size(network)
            lines.append(f"{size['neurons']:,} neurons, {size['links']:,} connections")
        tested, total = page.get("tested", 0), page.get("total", 0)
        if total > 1:
            lines.append(f"All {total:,} networks tested" if tested >= total else
                         f"Best of {tested:,} networks tested so far, of {total:,}")
        elif not total:
            lines.append("The last complete generation")
        return "\n".join([*lines, entry["method"]])
    except (KeyError, TypeError, ValueError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Models_Batch(entry: dict[str, Any], pages: list[dict[str, Any]]) -> str:
    """Return what is known about the best network of a batch; pages holds it, if it was kept."""
    try:
        lines = [part for page in pages for part in (
            f"Error {page['error']:.3f} on the sounds of this batch",
            f"{page['neurons']:,} neurons, {page['links']:,} connections",
            f"Best of {page['tested']:,} networks")]
        return "\n".join([*lines, entry["method"]])
    except (KeyError, TypeError) as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Models_Favourite(network: Any) -> str:
    """Return what is known about a favourite without its training."""
    try:
        size = Population_Size(network)
        return (f"A favourite of yours\n{size['neurons']:,} neurons, {size['links']:,} connections"
                "\nIt breeds in every NEAT and HYBRID round of its sound")
    except Exception:
        raise
    finally:
        pass


def Models_Panel(ui: Any, parent: Any, column: int, pad: tuple[int, int], width: int = 0) -> Any:
    """Return a rounded panel in the lower part of the page."""
    try:
        panel = ui.CTkFrame(
            parent, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER,
            width=width or 200,
        )
        panel.grid(row=1, column=column, sticky="nsew", padx=pad)
        panel.grid_columnconfigure(0, weight=1)
        if width:
            panel.grid_propagate(False)
        return panel
    except Exception:
        raise
    finally:
        pass


def Models_Trainings(
    entries: list[dict[str, Any]], newest: str, front: str
) -> list[tuple[str, tuple[str, ...], str]]:
    """Return the lines of the list on the left, program by program."""
    try:
        lines: list[tuple[str, tuple[str, ...], str]] = [
            (newest, ("Newest, followed", "", ""), "quiet"),
            (front, ("Front runner", "", ""), "good"),
        ]
        before = 0
        for entry in entries:
            number = entry["program"]
            if number != before:
                lines.append((f"{PickList.HEAD}{number}", (f"Program {number}", "", ""), "head"))
                before = number
            lines.append(Models_Line(entry))
        return lines
    except Exception:
        raise
    finally:
        pass
