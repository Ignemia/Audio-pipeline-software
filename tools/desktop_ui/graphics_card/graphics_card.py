"""Chooses the graphics card that draws a window."""

from src.dsp_inference import GpuAdapterInfo, GpuAdapterProbe, GpuVendor


class GraphicsCard:
    """Never the card that Windows emulates with the processor: GpuAdapterProbe leaves it out.

    Numbers depend on the computer, so a card is asked for by its name.
    """

    NONE: str = "No graphics card can draw this window: only the processor is left."

    @staticmethod
    def s_Cards() -> tuple[GpuAdapterInfo, ...]:
        """Return the cards; m_index is the number that Dear PyGui wants."""
        try:
            return GpuAdapterProbe().m_list_adapters()
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_Choose(wanted: str = "") -> GpuAdapterInfo:
        """Return the card with this in its name, else an NVIDIA card, else the first one."""
        try:
            cards = GraphicsCard.s_Cards()
            named = [card for card in cards if wanted and wanted.lower() in card.m_name.lower()]
            usual = [card for card in cards if card.m_vendor is GpuVendor.NVIDIA]
            for found in (named, usual, cards):
                if found:
                    return found[0]
            raise RuntimeError(GraphicsCard.NONE)
        except RuntimeError:
            raise
        finally:
            pass
