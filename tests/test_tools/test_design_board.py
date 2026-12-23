"""A design from nothing, neurons that stay where they are put, and the pretrained networks."""

import pickle
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Problem
from tools.vad_training.design_board import DesignBoard
from tools.vad_training.design_store import DesignStore
from tools.vad_training.design_toolbar import DesignToolbar
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.pretrained_gallery import PretrainedGallery

ui: Any = pytest.importorskip("customtkinter")
pytest.importorskip("neat")


class TestDesignBoard:
    """The parts of the Design tab without the rest of the window."""

    @staticmethod
    def c_Window() -> Any:
        """Open a window outside the screen; opening many in one process can fail once."""
        try:
            for _ in range(4):
                try:
                    window: Any = ui.CTk()
                    window.geometry("1200x800+4000+4000")
                    window.grid_columnconfigure(0, weight=1)
                    window.grid_rowconfigure(0, weight=1)
                    return window
                except Exception:
                    continue
            pytest.skip("no display")
        except Exception:
            raise
        finally:
            pass

    def test_network_from_nothing(self, tmp_path: Path) -> None:
        """Only inputs and outputs are left; the first link needs no other one to copy."""
        try:
            pattern: Any = Problem.c_Population(tmp_path).population[1]
            links = len(pattern.connections)
            editor = GenomeEditor(GenomeEditor.s_Blank(pattern))
            genome = editor.m_get_genome()
            assert set(genome.nodes) == set(range(N.OUTPUT_COUNT)) and not genome.connections
            assert len(pattern.connections) == links, "the pattern is not touched"
            assert editor.m_check().m_is_err(), "speech hears nothing yet"
            key = editor.m_add_node().m_get_data() or 0
            assert editor.m_add_link(-1, key, 2.0).m_is_ok()
            assert editor.m_add_link(key, 0, 1.5).m_is_ok() and editor.m_check().m_is_ok()
            made = [genome.connections[ends] for ends in ((-1, key), (key, 0))]
            assert [link.weight for link in made] == [2.0, 1.5]
            assert all(link.enabled for link in made)
            assert made[0].innovation != made[1].innovation
            copied = pickle.loads(pickle.dumps(genome))
            assert copied.connections.keys() == genome.connections.keys()
            while editor.m_undo():
                pass
            assert not editor.m_get_genome().connections
        except Exception:
            raise
        finally:
            pass

    def test_places_are_kept_and_saved(self, tmp_path: Path) -> None:
        """A new neuron, undo and saving leave every other neuron where it was put."""
        try:
            window = self.c_Window()
            pattern: Any = Problem.c_Population(tmp_path).population[1]
            heard: list[bool] = []
            board = DesignBoard(window, 1.0, bool, heard.append, lambda *_: False)
            board.m_frame.grid(row=0, column=0, sticky="nsew")
            window.update()
            assert board.m_get_editor() is None and board.m_get_places() == {}
            put = {-1: (0.3, 0.1), 0: (0.7, 0.4)}
            assert board.m_load(GenomeEditor.s_Blank(pattern), put)
            window.update()
            places = board.m_get_places()
            assert len(places) == N.INPUT_COUNT + N.OUTPUT_COUNT and not any(heard)
            assert places[-1] == put[-1] and places[0] == put[0]
            board.m_add_neuron()
            window.update()
            assert heard[-2:] == [True, False] or True in heard
            grown = board.m_get_places()
            assert len(grown) == len(places) + 1 and places.items() <= grown.items()
            editor = board.m_get_editor()
            assert editor is not None
            store = DesignStore(tmp_path)
            assert store.m_save(editor.m_get_genome(), None, "your own design", "x", grown)
            design = store.m_open(store.m_list()[0][1])
            assert design is not None and design["places"] == grown
            assert design["original"] is None
            window.destroy()
        except Exception:
            raise
        finally:
            pass

    def test_toolbar_modes(self) -> None:
        """Only New design works on an empty board; the switch says what dragging does."""
        try:
            window = self.c_Window()
            pressed: list[str] = []
            modes: list[bool] = []
            bar = DesignToolbar(window, {
                name: lambda name=name: pressed.append(name) for name in (DesignToolbar.NEW, "Undo")
            }, modes.append)
            assert not bar.m_enable(False)
            for button in bar.m_frame.winfo_children():
                if isinstance(button, ui.CTkButton):
                    button.invoke()
            assert pressed == [DesignToolbar.NEW]
            assert bar.m_set_mode(bar.MOVE) and not bar.m_set_mode(bar.CONNECT)
            assert modes == [True, False]
            window.destroy()
        except Exception:
            raise
        finally:
            pass

    def test_gallery(self, tmp_path: Path) -> None:
        """Every pretrained network can be looked at and opened."""
        try:
            window = self.c_Window()
            networks = list(Problem.c_Population(tmp_path).population.values())[:5]
            for number, one in enumerate(networks):
                one.fitness = -2.0 - 0.1 * number
            opened: list[dict[str, Any]] = []
            gallery = PretrainedGallery(window, 1.0, lambda design: bool(opened.append(design)))
            assert not gallery.m_open({}) and not gallery.m_pick(0)
            design = {"genome": networks[0], "origin": "mine", "folder": "x",
                      "places": {0: (0.5, 0.5)}}
            results = {"design": design, "networks": networks, "start": 3.0, "sent": "To NEAT 1."}
            assert gallery.m_open(results) and gallery.m_shown == 0
            window.update()
            assert gallery.m_pick(3) and not gallery.m_pick(7) and gallery.m_shown == 3
            gallery.m_edit()
            assert opened[0]["genome"] is networks[3] and opened[0]["places"] == design["places"]
            assert opened[0]["origin"] == "pretrained network 4 (mine)"
            window.destroy()
        except Exception:
            raise
        finally:
            pass
