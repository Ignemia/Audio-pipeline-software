"""A network that is made by hand from nothing."""

import pickle
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Problem
from tools.vad_training.genome_editor import GenomeEditor

pytest.importorskip("neat")


class TestGenomeFromNothing:
    """GenomeEditor without a pattern to copy."""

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
