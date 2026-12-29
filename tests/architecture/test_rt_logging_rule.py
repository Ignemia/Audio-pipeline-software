"""Architecture rule: nothing the audio threads run writes a log or prints."""

from pathlib import Path

import pytest

from tests.architecture.standards_validator.rt_log_call_scanner import RtLogCallScanner

NODE = """
class BaseNode:
    def m_process(self, block):
        return self.m_process_core(block)

    def m_process_core(self, block):
        return self.m_shared(block)

    def m_shared(self, block):
        logging.info("in the base class")
        return block

    def m_changed(self):
        return True


class Node(BaseNode):
    def __init__(self, stage: "ILevel", first: Follower | None = None):
        self.__m_stage = stage
        self.__m_made = Follower()
        DspLog.s_Info("made on the control path")

    def m_process_core(self, block):
        DspLog.s_RtEvent(1, 2, 3.0, 4.0)
        DspLog.s_RtException(2, ValueError())
        self.m_changed()
        self.__m_helper(block)
        made = self.__m_made
        made.m_follow(block)
        self.__m_stage.m_apply(block)
        Tables.s_Lookup(block)
        super().m_shared(block)
        block.m_visit(self.m_on_visit, Node_Handed, key=Tables.s_Handed)
        plan: Plan = block.m_plan
        plan.m_level_name
        return Node_Mix([one.m_step(block) for one in plan.m_steps])

    def m_on_visit(self):
        DspLog.s_Info("handed over as a value")
        return True

    def m_never_named(self):
        DspLog.s_Info("nobody runs it")
        return True

    def __m_helper(self, block):
        DspLog.s_Warning("own helper")
        return block

    def m_start(self):
        RuntimeLog.s_Info("control path, fine")
        return True


class OtherNode(BaseNode):
    def m_changed(self):
        RuntimeLog.s_Error("only for the settings of this node")
        return True


class ILevel:
    def m_apply(self, block): ...
"""
PARTS = """
def Node_Mix(block):
    print("module function")
    return block


def Node_Handed(block):
    print("function handed over")
    return block


class Step:
    def m_step(self, block):
        DspLog.s_Info("typed by a field of the class, in a comprehension")
        return block


class Plan:
    m_steps: tuple["Step", ...] = ()

    @property
    def m_level_name(self):
        DspLog.s_Info("reading a property")
        return ""

    def m_level_text(self):
        DspLog.s_Info("a method that nobody calls")
        return ""


class Follower:
    def m_follow(self, block):
        DspLog.s_Debug("typed attribute")
        return block


class Level(ILevel):
    def m_apply(self, block):
        RuntimeLog.s_Info("behind an interface")
        return block


class Tables:
    @staticmethod
    def s_Lookup(block):
        DspLog.s_Error("static call")
        return block

    @staticmethod
    def s_Handed(block):
        DspLog.s_Info("static method handed over")
        return block
"""
ENGINE = """
class Engine:
    def m_start(self):
        print("control path, fine")
        return open_stream(callback=self.__m_on_input_callback)

    def __m_on_input_callback(self, data):
        RuntimeLog.s_Info("input callback")
        return True

    def __m_dsp_worker_loop(self):
        DspLog.s_MarkRealtimeThread()
        RuntimeLog.s_Debug("worker loop")
        DspLog.s_UnmarkRealtimeThread()
        return True


class Output:
    def m_audio_callback(self, out):
        logger.warning("output callback")
        return True
"""


class TestRtLoggingRule:
    """T-4003-34: the scanner finds every way to a log call and nothing in src/."""

    def test_every_way_to_a_log_call_is_reported(self, tmp_path: Path) -> None:
        """Helpers, types, interfaces, base classes, callbacks and handed over names count."""
        try:
            for name, source in (("node", NODE), ("parts", PARTS), ("engine", ENGINE)):
                (tmp_path / f"{name}.py").write_text(source, encoding="utf-8")
            found = RtLogCallScanner().m_scan_tree(tmp_path)
            assert sorted(one.split(" ", 1)[1] for one in found) == [
                "BaseNode.m_shared -> logging.info",
                "Engine.__m_dsp_worker_loop -> RuntimeLog.s_Debug",
                "Engine.__m_on_input_callback -> RuntimeLog.s_Info",
                "Follower.m_follow -> DspLog.s_Debug",
                "Level.m_apply -> RuntimeLog.s_Info",
                "Node.__m_helper -> DspLog.s_Warning",
                "Node.m_on_visit -> DspLog.s_Info",
                "Output.m_audio_callback -> logger.warning",
                "Plan.m_level_name -> DspLog.s_Info",
                "Step.m_step -> DspLog.s_Info",
                "Tables.s_Handed -> DspLog.s_Info",
                "Tables.s_Lookup -> DspLog.s_Error",
                "parts.py.Node_Handed -> print",
                "parts.py.Node_Mix -> print",
            ]
            assert found[0].startswith("node.py:10 ")
        except Exception:
            raise
        finally:
            pass

    def test_no_blocking_log_calls_in_audio_path(self) -> None:
        """src/ is clean, and the search really went through the whole chain."""
        try:
            src_root = Path(__file__).resolve().parents[2] / "src"
            scanner = RtLogCallScanner()
            assert scanner.m_scan_tree(src_root) == []
            index, reached = scanner.m_find_reachable(src_root)
            names = {f"{owner}.{name}" for owner, name, _ in reached}
            assert {
                "MicrophoneLink.__m_on_input_callback",
                "DriftCorrectedOutputFeed.m_audio_callback",
                "AudioPipelineService.m_process_block",
                "SafetyLimiter.m_process_inplace",
                "NoiseGateNode.m_process_core",
                "SpscRingBuffer.m_write",
                "EngineBlockProcessor.m_get_ring_metrics",
                "MicrophoneLink.m_get_loss_metrics",
            } <= names
            known = {f"{owner}.{name}" for owner, name in index.m_functions}
            assert scanner.CONTROL_SIDE.keys() <= known, "an exception names code that is gone"
        except Exception:
            raise
        finally:
            pass

    def test_a_folder_without_code_fails(self, tmp_path: Path) -> None:
        """Nothing to read is an error, not a clean result."""
        try:
            with pytest.raises(RuntimeError, match="has no Python file"):
                RtLogCallScanner().m_scan_tree(tmp_path)
        except Exception:
            raise
        finally:
            pass
