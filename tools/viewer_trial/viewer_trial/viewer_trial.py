"""The trial application: both pages, undo, and the measured numbers at the bottom."""

import faulthandler
import inspect
import time
from pathlib import Path
from typing import Any

from tools.desktop_ui.background_reader import BackgroundReader
from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.segment_choice import SegmentChoice
from tools.vad_training.change_history import ChangeHistory
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.viewer_trial.evaluation_trial import EvaluationTrial
from tools.viewer_trial.models_trial import ModelsTrial
from tools.viewer_trial.trial_meter import TrialMeter
from tools.viewer_trial.trial_news import TrialNews
from tools.viewer_trial.trial_practice import TrialPractice
from tools.viewer_trial.trial_source import TrialSource


class ViewerTrial:
    """Shows real trainings without changing them. It can neither start nor stop one.

    When a mistake in Dear PyGui ends the program, CRASH in the practice folder says where.
    """

    TITLE: str = "Voice specialists - Dear PyGui trial"
    RUNS: str = "data/vad/fp1/runs"
    CRASH: str = "crash.log"
    FOOT_HIGH: int = 32  # at 100 %
    HEAD_HIGH: int = 40
    EDGE: tuple[int, int] = (20, 14)  # around everything
    MODELS: str = "Models"
    EVALUATION: str = "Evaluation"
    NOTE_RIGHT: int = 22  # the frame of the window belongs to its size
    NOTE: str = "Trial: it only reads the trainings; settings in it are a practice copy"
    MAIN: str = "trial_main"

    def __init__(self) -> None:
        """Nothing is opened until m_run."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.m_loop: DesktopLoop = DesktopLoop(self.__m_look, self.__m_drawn, self.__m_problem)
            self.m_reader: BackgroundReader = BackgroundReader(self.m_loop.m_wake)
            self.m_meter: TrialMeter = TrialMeter()
            self.m_models: ModelsTrial | None = None
            self.m_evaluation: EvaluationTrial | None = None
            self.__m_settings: StudioSettings | None = None
            self.__m_history: ChangeHistory = ChangeHistory({})
            self.__m_news: TrialNews | None = None
            self.__m_wanted: tuple[str, str] = (TrainingProgram.COLUMNS[0], ModelsPage.NEWEST)
            self.__m_foot: int = 0
            self.m_page: str = self.MODELS
            self.__m_trouble: str = ""
            self.__m_measured: bool = False
            self.__m_until: float = 0.0
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ViewerTrial: {exc}") from exc
        finally:
            pass

    def m_run(self, run_folder: str, close_after_ms: int = 0) -> int:
        """Open it until it is closed; returns the exit code."""
        crash = None
        try:
            runs = Path(run_folder).resolve()
            self.__m_settings = TrialPractice.s_Begin(runs)
            path = self.__m_settings.m_root / self.CRASH
            crash = path.open("w", encoding="utf-8")
            faulthandler.enable(crash)
            self.__m_history = ChangeHistory(EvaluationTrial.s_State(self.__m_settings))
            source = TrialSource(runs)
            self.m_reader.m_start(lambda: source.m_read(*self.__m_wanted))
            self.__m_until = time.monotonic() + close_after_ms / 1000.0 if close_after_ms else 0.0
            return self.m_loop.m_run(
                self.TITLE, SpecialistStudio.LEAST, self.__m_build, icon=self.s_Icon())
        except Exception as exc:
            if crash is not None:
                crash.write(f"{type(exc).__name__}: {exc}\n")
            return 1
        finally:
            self.m_reader.m_stop()
            if crash is not None:
                faulthandler.disable()
                crash.close()

    @staticmethod
    def s_Icon() -> str:
        """Return the icon of today's window; empty without it."""
        try:
            path = Path(inspect.getfile(SpecialistStudio)).with_name("icon.ico")
            return str(path) if path.is_file() else ""
        except (OSError, TypeError):
            return ""
        finally:
            pass

    def __m_build(self) -> bool:
        """Make both pages; again when the window came to a screen with another scale."""
        try:
            ui, theme = self.__m_ui, self.m_loop.m_theme
            if self.__m_settings is None:
                raise RuntimeError("no settings")
            kind = StudioSettings.WHOLE if self.m_evaluation is None else self.m_evaluation.m_kind
            if ui.does_item_exist(self.MAIN):
                ui.delete_item(self.MAIN)
                for old in ui.get_all_items():  # handlers of the old pages
                    if ui.does_item_exist(old) and "HandlerRegistry" in ui.get_item_type(old):
                        ui.delete_item(old)
            with ui.window(tag=self.MAIN, no_scrollbar=True):
                pass
            ui.bind_item_theme(self.MAIN, theme.m_style(
                {}, {"WindowPadding": self.EDGE, "ItemSpacing": (8, 6)}))
            bar = theme.m_plain(self.MAIN, -1, theme.m_px(self.HEAD_HIGH))
            ui.bind_item_font(
                ui.add_text(SpecialistStudio.TITLE, parent=bar, pos=(2, theme.m_px(3))),
                theme.m_font(20, True))
            begin = round(theme.m_wide(SpecialistStudio.TITLE, 20, True)) + theme.m_px(28)
            tools = ui.add_group(horizontal=True, parent=bar, pos=(begin, 0),
                                 horizontal_spacing=theme.m_px(6))
            self.m_choice: SegmentChoice = SegmentChoice(
                tools, (self.MODELS, self.EVALUATION), self.m_turn, theme, 13, 34, "PANEL")
            ui.add_spacer(parent=tools, width=theme.m_px(4))
            self.__m_undo: int = ui.add_group(horizontal=True, parent=tools)
            wide = theme.m_px(SpecialistStudio.LEAST[0] - 2 * self.EDGE[0])
            ui.add_text(self.NOTE, parent=bar, color=DesktopTheme.s_Colour("MUTED"), pos=(
                wide - round(theme.m_wide(self.NOTE)) - theme.m_px(self.NOTE_RIGHT), theme.m_px(9)))
            foot = -theme.m_px(self.FOOT_HIGH)
            self.m_tabs: dict[str, int] = {
                name: theme.m_plain(self.MAIN, -1, foot) for name in (self.MODELS, self.EVALUATION)}
            self.__m_foot = ui.add_text(
                "", parent=self.MAIN, color=DesktopTheme.s_Colour("DIM"))
            ui.bind_item_font(self.__m_foot, theme.m_font(11))
            self.m_areas: tuple[int | str, ...] = (self.MAIN, *self.m_tabs.values())
            self.m_models = ModelsTrial(
                self.m_tabs[self.MODELS], theme, self.__m_pick, *self.__m_wanted)
            self.m_evaluation = EvaluationTrial(
                self.m_tabs[self.EVALUATION], self.__m_undo, theme, self.__m_settings,
                self.__m_history, kind)
            self.m_turn(self.m_page)
            with ui.handler_registry():
                for key, back in ((ui.mvKey_Z, True), (ui.mvKey_Y, False)):
                    ui.add_key_press_handler(
                        key, user_data=back, callback=lambda _s, _v, back: self.m_keys(back))
            ui.set_primary_window(self.MAIN, True)
            if self.__m_news is not None:
                self.m_models.m_refresh(self.__m_news)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_turn(self, name: str) -> bool:
        """Show one page; undo and redo belong to the settings only."""
        try:
            self.m_page = name
            self.m_choice.m_set(name)
            for title, page in self.m_tabs.items():
                self.__m_ui.configure_item(page, show=title == name)
            self.__m_ui.configure_item(self.__m_undo, show=name == self.EVALUATION)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_keys(self, back: bool) -> bool:
        """Ctrl+Z and Ctrl+Y on the page with settings."""
        try:
            ui = self.__m_ui
            held = ui.is_key_down(ui.mvKey_LControl) or ui.is_key_down(ui.mvKey_RControl)
            if not held or self.m_evaluation is None or self.m_page != self.EVALUATION:
                return False
            return self.m_evaluation.m_undo(back)
        except Exception:
            raise
        finally:
            pass

    def __m_pick(self) -> bool:
        """Something else was picked: read it at once."""
        try:
            if self.m_models is None:
                return False
            self.__m_wanted = self.m_models.m_column, self.m_models.m_picked
            return self.m_reader.m_hurry()
        except Exception:
            raise
        finally:
            pass

    def __m_look(self) -> bool:
        """Before every picture: take news, fit the drawing, write the numbers."""
        try:
            changed = False
            if self.__m_until and time.monotonic() > self.__m_until:
                self.m_loop.m_stop()
            news = self.m_reader.m_newest()
            if self.m_models is not None:
                if news is not None:
                    self.__m_news, changed = news, self.m_models.m_refresh(news)
                if self.m_page == self.MODELS:
                    changed = self.m_models.m_fit() or changed
            if self.__m_measured:
                self.__m_measured = False
                self.__m_ui.set_value(self.__m_foot, self.m_words())
            return changed
        except Exception as exc:
            return not self.__m_problem(str(exc))
        finally:
            pass

    def m_words(self) -> str:
        """Return the line at the bottom."""
        try:
            now, trouble = self.m_meter.m_report(), self.m_reader.m_problem or self.__m_trouble
            read = f" \u00b7 read in {self.__m_news.m_read_ms:.0f} ms" if self.__m_news else ""
            return (f"Drawn by {self.m_loop.m_card} \u00b7 {now['pictures']:.0f} pictures/s"
                    f" \u00b7 slowest {now['slowest_ms']:.0f} ms"
                    f" \u00b7 processor {now['processor']:.1f} % of a core"
                    f" \u00b7 {now['memory_mb']:.0f} MB{read}"
                    + (f" \u00b7 {trouble}" if trouble else ""))
        except Exception:
            raise
        finally:
            pass

    def __m_drawn(self, picture_ms: float) -> bool:
        """After every picture."""
        try:
            self.__m_measured = self.m_meter.m_add(picture_ms) or self.__m_measured
            return self.__m_measured
        except Exception:
            raise
        finally:
            pass

    def __m_problem(self, text: str) -> bool:
        """Remember what went wrong, for the line at the bottom."""
        try:
            self.__m_trouble = text
            return bool(text)
        except Exception:
            raise
        finally:
            pass
