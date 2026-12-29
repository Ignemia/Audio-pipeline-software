"""One event of the real-time ring in readable form."""

from dataclasses import dataclass

from src.dsp_core.dsp_component_registry import DspComponentRegistry
from src.dsp_core.dsp_event import DspEvent
from src.dsp_core.dsp_event_catalog import DspEventCatalog
from src.dsp_core.enums import DspLogSeverity


@dataclass(frozen=True, slots=True)
class DecodedDspEvent:
    """What a log shows of an event; built off the audio thread."""

    m_severity: DspLogSeverity
    m_component: str
    m_text: str
    m_exception: BaseException | None

    @staticmethod
    def s_Decode(event: DspEvent, components: DspComponentRegistry) -> "DecodedDspEvent":
        """Fill the template of the event and look up who sent it."""
        try:
            severity, template = DspEventCatalog.s_Get(event.m_code)
            payload = event.m_payload
            return DecodedDspEvent(
                severity,
                components.m_get_name(event.m_slot),
                template.format(
                    first_value=event.m_first_value,
                    second_value=event.m_second_value,
                    code=event.m_code,
                ),
                payload if isinstance(payload, BaseException) else None,
            )
        except Exception as exc:
            raise ValueError(f"The event {event!r} cannot be read") from exc
        finally:
            pass
