"""Curves of the equalizer for the user interface."""

from copy import deepcopy

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqResponseReporter:
    """Computes the report on the caller's thread and keeps the newest one."""

    def __init__(self) -> None:
        """Start without a report."""
        try:
            self.__m_cached: tuple[tuple[EqSettings, int], dict[str, object]] | None = None
        except Exception as exc:
            raise RuntimeError("EqResponseReporter failed") from exc
        finally:
            pass

    def m_get_report(
        self, settings: EqSettings, sample_rate: int
    ) -> ServiceResult[dict[str, object]]:
        """Return the target and actual response for settings."""
        try:
            request = (settings, sample_rate)
            cached = self.__m_cached
            if cached is not None:
                cached_request, cached_report = cached
                if cached_request == request:
                    return ServiceResult.s_Ok(deepcopy(cached_report))
            result = EqDesigner.s_Design(settings, sample_rate)
            design = result.m_get_data()
            if result.m_is_err() or design is None:
                return ServiceResult.s_Err(result.m_get_message(), result.m_get_code())
            report = self.c_MakeReport(design)
            self.__m_cached = (request, report)
            return ServiceResult.s_Ok(deepcopy(report))
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ report failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_MakeReport(design: EqDesign) -> dict[str, object]:
        """Target and actual response as JSON-ready lists (DSP_SPECIFICATION 8.6)."""
        try:
            return {
                "freqs_hz": design.m_freqs_hz.tolist(),
                "target_db": design.m_target_db.tolist(),
                "response_db": design.m_response_db.tolist(),
                "removed": [
                    {"low_hz": float(low), "high_hz": float(high)}
                    for low, high in design.m_removed_hz
                ],
            }
        except Exception as exc:
            raise RuntimeError("EqResponseReporter.c_MakeReport failed") from exc
        finally:
            pass
