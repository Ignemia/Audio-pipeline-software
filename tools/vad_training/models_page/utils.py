"""Words and curves of the models viewer, scoped to ModelsPage."""

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.model_card import ModelCard
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.program_cell import ProgramCell
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram


def Models_Main(column: str, values: dict[str, float | None]) -> float | None:
    """Return the value that sums a network up, in percent."""
    try:
        return values.get("right" if column in TrainingProgram.SOUNDS else "rating")
    except AttributeError:
        return None
    finally:
        pass


def Models_Card(
    column: str, rows: list[dict[str, dict[str, Any]]], made: list[dict[str, Any]]
) -> tuple[str, tuple[str, str], str]:
    """Return best result, what it does now with a colour, and the goal of its stage.

    made are the trainings of the current program: older programs do not count for the result.
    """
    try:
        results = [Models_Main(column, one["values"]) for one in made]
        best = max((value for value in results if value is not None), default=None)
        value = "" if best is None else f"{best:.1f} %"
        begun = [(stage, steps[column]) for stage, steps in enumerate(rows, 1)
                 if column in steps and (steps[column]["homes"] or steps[column]["over"])]
        planned = [(stage, steps[column]) for stage, steps in enumerate(rows, 1)
                   if column in steps]
        if not planned:
            words = "not in the program" if rows else "no program was started yet"
            return value, (words, T.MUTED), ""
        open_ = [cell for cell in planned if not cell[1]["over"]]
        stage, row = (open_ or begun or planned)[0 if open_ else -1]
        words, tone = ProgramCell.s_Words(row["step"], row)
        goal = row["step"].m_goals.m_words(row["values"])
        words = words.removesuffix(goal).rstrip(" \u00b7") if goal else words
        if row["state"] in SpecialistRound.AT_WORK:
            words = f"{words} \u00b7 training"
        return value, (f"Stage {stage} \u00b7 {words or 'waits'}", tone), goal
    except (KeyError, IndexError, TypeError):
        return "", ("", T.MUTED), ""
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


def Models_First(
    column: str, rows: list[dict[str, dict[str, Any]]], favourite: str
) -> bool | None:
    """Return whether a network has priority; None when it neither trains nor has it."""
    try:
        works = any(steps[column]["state"] in SpecialistRound.AT_WORK
                    for steps in rows if column in steps)
        return column == favourite if works or column == favourite else None
    except (KeyError, TypeError):
        return None
    finally:
        pass


def Models_Line(entry: dict[str, Any]) -> tuple[str, tuple[str, ...], str]:
    """Return a training as a line of the list."""
    try:
        values = entry["values"]
        value = values["rating"] if values["rating"] is not None else values["right"]
        text = "" if value is None else f"{value:.1f} %"
        tone = "good" if entry["kept"] else ""
        if entry["failed"]:
            text, tone = "failed", "bad"
        elif entry["done"] is None and entry["state"] in ("running", "paused"):
            tone = "busy"
        return entry["key"], (entry["title"], entry["method"], text), tone
    except (KeyError, TypeError):
        return str(entry.get("key", "")), ("", "", ""), ""
    finally:
        pass


def Models_Right(record: dict[str, Any]) -> float | None:
    """Return the share of right answers in a record of any method."""
    try:
        value = record.get("best_auc", record.get("dev_auc"))
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None
    finally:
        pass


def Models_Curve(store: EvolutionRunStore, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the trainings of a program, the oldest first, for ProgressChart."""
    try:
        methods = dict(T.METHODS.values())
        steps = []
        for entry in entries:
            home, records = entry["home"], store.m_read_history(Path(entry["folder"]))
            values = [value for value in map(Models_Right, records) if value is not None]
            step = home.m_step() if home is not None else None
            place = f"{home.m_stage}.{home.m_turn} \u00b7 " if home is not None else ""
            steps.append({
                "key": entry["key"], "colour": methods[entry["method"]], "values": values,
                "name": place + entry["method"], "used": 1.0,
                "minutes": max(1.0, step.m_time() if step else 1.0),
                "goal": home.m_planned().m_goals.m_right / 100.0 if home is not None else 0.0,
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
            right = Models_Right(record)
            lines.append(f"Error {record.get('dev_loss', 0.0):.3f}, best so far "
                         f"{record.get('best_dev_loss', 0.0):.3f}")
            if right is not None:
                lines.append(f"Best so far right in {right:.1%}")
            return "\n".join(lines)
        goals = entry["home"].m_planned().m_goals if entry["home"] is not None else StepGoals()
        asked, missing = goals.m_asked(), goals.m_missing(entry["values"])
        for name in dict.fromkeys(("right", *StepGoals.s_Names(column))):
            value = entry["values"].get(name)
            if value is None or (name == "right" and column not in TrainingProgram.SOUNDS):
                continue
            goal = ""
            if name in asked:
                sign = "at most " if name == StepGoals.LESS_IS_BETTER else ""
                there = "" if name in missing else ", reached"
                goal = f"  (goal {sign}{asked[name]:g} %{there})"
            lines.append(f"{StepGoals.NAMES[name].capitalize()} {value:.1f} %{goal}")
        size = row.get("size")
        if size:
            lines.append(f"{size['neurons']:,} neurons, {size['links']:,} connections")
        lines.append(f"{entry['method']} \u00b7 {row['at']}")
        if row["state"] == "running" and row["left"]:
            lines.append(row["left"])
        if program:
            lines.append(f"Program {entry['program']}: {program}")
        if entry["failed"]:
            lines.append("This training failed")
        elif entry["done"] is not None and column in TrainingProgram.SOUNDS:
            lines.append("Became the front runner" if entry["kept"] else
                         "Not better than the front runner of that time")
        return "\n".join(lines)
    except (KeyError, TypeError):
        return ""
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
            value = start["values"].get("right")
            if value is not None:
                lines.append(f"program {start['program']}, right {value:.1f} % as counted then")
        lines += ["", f"{entry['method']} \u00b7 at most {entry['home'].m_step().m_minutes:g} min, "
                  "ends after a complete generation"]
        return "\n".join(lines)
    except (KeyError, TypeError, ValueError, AttributeError):
        return "No result yet."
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
    except (KeyError, TypeError, ValueError):
        return None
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
        lines += [entry["method"], "", "The share of right answers is measured only for the best "
                  "of the runner."]
        return "\n".join(lines)
    except (KeyError, TypeError, ValueError):
        return ""
    finally:
        pass


def Models_Switch(ui: Any, parent: Any, names: list[str], command: Any) -> Any:
    """Return a row of buttons of which one is on."""
    try:
        return ui.CTkSegmentedButton(
            parent, values=names, command=command, font=T.s_Font(12), fg_color=T.RAISED,
            selected_color=T.ACCENT, selected_hover_color=T.ACCENT_LIGHT,
            unselected_color=T.RAISED,
        )
    except Exception:
        raise
    finally:
        pass
