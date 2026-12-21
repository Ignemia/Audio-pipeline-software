"""Draws one network: bands on the left, memory nodes in the middle, outputs on the right."""

from typing import Any

from src.dsp_math import FormantBandConstants


class NetworkCanvas:
    """Blue links raise a node, red lower it; thicker is stronger; dashed looks one hop back."""

    POSITIVE: str = "#388bfd"
    NEGATIVE: str = "#f85149"
    TEXT: str = "#c9d1d9"
    FAINT: str = "#484f58"
    MARGIN_TOP: int = 46
    RADIUS: int = 7

    def __init__(self, canvas: Any) -> None:
        """Draw on a tkinter canvas."""
        try:
            self.__m_canvas: Any = canvas
        except Exception as exc:
            raise RuntimeError("Failed to initialize NetworkCanvas") from exc
        finally:
            pass

    def m_show(self, model: dict[str, Any] | None, title: str = "") -> bool:
        """Redraw with a network from EvolutionRunStore.m_read_model; False when there is none."""
        try:
            canvas = self.__m_canvas
            canvas.delete("all")
            width = max(700, int(canvas.winfo_width()))
            height = max(420, int(canvas.winfo_height()))
            if model is None:
                self.__m_text(20, 20, f"{title}  no network saved yet".strip(), size=12)
                return False
            places = self.__m_places(model, width, height)
            linked = self.__m_draw_links(model, places)
            self.__m_draw_nodes(model, places, linked)
            self.__m_text(14, 14, title, size=12)
            self.__m_text(
                14, height - 12,
                "blue: raises   red: lowers   thicker: stronger   dashed: previous 20 ms   "
                "number under a node: memory in hops   grey: not connected",
                colour="#8b949e",
            )
            return True
        except Exception as exc:
            self.__m_text(20, 40, f"cannot draw: {exc}", colour=self.NEGATIVE)
            return False
        finally:
            pass

    def __m_places(
        self, model: dict[str, Any], width: int, height: int
    ) -> list[tuple[float, float]]:
        """Return a position for every column: the inputs first, then the nodes."""
        try:
            inputs, layers = model["inputs"], model["layers"]
            usable = height - self.MARGIN_TOP - 30
            places = [
                (130.0, self.MARGIN_TOP + usable * (index + 0.5) / inputs)
                for index in range(inputs)
            ]
            hidden = len(layers) - model["outputs"]
            depths = sorted(set(layers[:hidden]))
            nodes: list[tuple[float, float]] = [(0.0, 0.0)] * len(layers)
            for column, depth in enumerate(depths):
                members = [index for index in range(hidden) if layers[index] == depth]
                x = 130.0 + (width - 300.0) * (column + 1) / (len(depths) + 1)
                for row, index in enumerate(members):
                    nodes[index] = (x, self.MARGIN_TOP + usable * (row + 0.5) / len(members))
            for row in range(model["outputs"]):
                y = self.MARGIN_TOP + usable * (row + 0.5) / model["outputs"]
                nodes[hidden + row] = (width - 170.0, y)
            return places + nodes
        except Exception:
            raise
        finally:
            pass

    def __m_draw_links(self, model: dict[str, Any], places: list[tuple[float, float]]) -> set[int]:
        """Draw every link; returns the columns that have one."""
        try:
            inputs, layers = model["inputs"], model["layers"]
            linked: set[int] = set()
            strongest = max([abs(weight) for _, _, weight in model["links"]] + [1e-9])
            for target, source, weight in sorted(model["links"], key=lambda link: abs(link[2])):
                linked.update((source, inputs + target))
                colour = self.POSITIVE if weight > 0 else self.NEGATIVE
                width = 1 + round(3 * abs(weight) / strongest)
                back = source >= inputs and layers[source - inputs] >= layers[target]
                start, end = places[source], places[inputs + target]
                if source == inputs + target:
                    x, y = end
                    self.__m_canvas.create_oval(
                        x - 4, y - 22, x + 14, y - 4, outline=colour, dash=(3, 2), width=width
                    )
                    continue
                self.__m_canvas.create_line(
                    *start, *end, fill=colour, width=width, dash=(4, 3) if back else ()
                )
            return linked
        except Exception:
            raise
        finally:
            pass

    def __m_draw_nodes(
        self, model: dict[str, Any], places: list[tuple[float, float]], linked: set[int]
    ) -> bool:
        """Draw the circles with their names and memory."""
        try:
            inputs = model["inputs"]
            hidden = len(model["layers"]) - model["outputs"]
            edges = FormantBandConstants.BAND_EDGES_HZ
            names = ["speech?"]
            for formant in range(1, (model["outputs"] - 1) // 2 + 1):
                names += [f"F{formant} from", f"F{formant} width"]
            for column, (x, y) in enumerate(places):
                colour = "#e6edf3" if column in linked else self.FAINT
                radius = self.RADIUS
                self.__m_canvas.create_oval(
                    x - radius, y - radius, x + radius, y + radius, fill=colour, outline=""
                )
                shade = self.TEXT if column in linked else self.FAINT
                if column < inputs:
                    low, high = edges[column] if inputs == len(edges) else (column, column)
                    self.__m_text(x - 14, y, f"{low:.0f}-{high:.0f} Hz", colour=shade, anchor="e")
                    continue
                node = column - inputs
                if node >= hidden:
                    self.__m_text(x + 14, y, names[node - hidden], colour=shade)
                if "leak" in model and column in linked:
                    memory = 1.0 / model["leak"][node]
                    if memory >= 1.5:
                        self.__m_text(x, y + 14, f"{memory:.0f}", colour="#8b949e", anchor="n")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_text(
        self, x: float, y: float, text: str, size: int = 9, colour: str = "#c9d1d9",
        anchor: str = "w",
    ) -> bool:
        """Draw one line of text."""
        try:
            self.__m_canvas.create_text(
                x, y, anchor=anchor, text=text, fill=colour, font=("Segoe UI", size)
            )
            return True
        except Exception:
            return False
        finally:
            pass
