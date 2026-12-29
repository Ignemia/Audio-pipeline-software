"""Curves of the equalizer for the user interface."""

from src.dsp_core import ResponseCurve, ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_settings import EqSettings


class EqResponseReporter:
    """Makes the report on the caller's thread and keeps the newest one."""

    def __init__(self) -> None:
        """Start without a report."""
        try:
            self.__m_cached: tuple[tuple[EqSettings, int], ResponseCurve] | None = None
        except Exception as exc:
            raise RuntimeError("EqResponseReporter failed") from exc
        finally:
            pass

    def m_get_report(
        self, settings: EqSettings, sample_rate: int, published: EqDesign | None = None
    ) -> ServiceResult[ResponseCurve]:
        """Return the target and actual response for settings.

        published is the design that is heard; settings are designed here only when it is for
        other ones.
        """
        try:
            request = (settings, sample_rate)
            cached = self.__m_cached
            if cached is not None:
                cached_request, cached_report = cached
                if cached_request == request:
                    return ServiceResult.s_Ok(cached_report)
            design = published
            if design is None or (design.m_settings, design.m_sample_rate) != request:
                result = EqDesigner.s_Design(settings, sample_rate)
                design = result.m_get_data()
                if result.m_is_err() or design is None:
                    return result.m_as_error()
            report = self.c_MakeReport(design)
            self.__m_cached = (request, report)
            return ServiceResult.s_Ok(report)
        except Exception as exc:
            return ServiceResult.s_Err(f"EQ report failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_MakeReport(design: EqDesign) -> ResponseCurve:
        """Target and actual response as an unchangeable value (DSP_SPECIFICATION 8.6)."""
        try:
            return ResponseCurve(
                m_freqs_hz=tuple(design.m_freqs_hz.tolist()),
                m_target_db=tuple(design.m_target_db.tolist()),
                m_response_db=tuple(design.m_response_db.tolist()),
                m_removed_hz=tuple(
                    (float(low), float(high)) for low, high in design.m_removed_hz
                ),
            )
        except Exception as exc:
            raise RuntimeError("EqResponseReporter.c_MakeReport failed") from exc
        finally:
            pass
