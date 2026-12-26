"""A drawing on a page, used like tkinter's Canvas."""

from typing import Any

import numpy as np

from tools.page_ui.drawn_picture import DrawnPicture
from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_widget import PageWidget
from tools.page_ui.picture_player import PicturePlayer


class PageCanvas(PageWidget):
    """Unlike the parts of customtkinter its sizes are in pixels."""

    LOOK: dict[str, Any] = {"bg": "gray17", "cursor": ""}
    CLIPS: bool = True
    USUAL: tuple[int, int] = (378, 265)  # at 100 %, when no size is given

    def __init__(self, parent: Any, **options: Any) -> None:
        """Build an empty drawing."""
        try:
            super().__init__(parent, **options)
            self.m_steps: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
            self.m_texture: int | str = 0
            self.m_texture_size: tuple[int, int] = (0, 0)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageCanvas: {exc}") from exc
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Ask for the size that is set."""
        try:
            return tuple(self.m_options.get(name, self.m_px(usual)) for name, usual in zip(
                ("width", "height"), self.USUAL, strict=True))
        except Exception:
            raise
        finally:
            pass

    def m_delete(self, _: str = "all") -> bool:
        """Remove everything; the pages never remove a part."""
        try:
            self.m_steps = []
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def __m_add(self, name: str, places: tuple[Any, ...], options: dict[str, Any]) -> int:
        """Keep a step until it is drawn."""
        try:
            self.m_steps.append((name, places, options))
            self.m_redraw()
            return len(self.m_steps)
        except Exception:
            raise
        finally:
            pass

    def m_create_image(self, x: float, y: float, **options: Any) -> int:
        """Add a picture with its upper left corner at a place."""
        try:
            return self.__m_add("image", (x, y), options)
        except Exception:
            raise
        finally:
            pass

    def m_create_line(self, *places: Any, **options: Any) -> int:
        """Add a line through some places."""
        try:
            return self.__m_add("line", places, options)
        except Exception:
            raise
        finally:
            pass

    def m_create_oval(self, *places: Any, **options: Any) -> int:
        """Add a circle in a box."""
        try:
            return self.__m_add("oval", places, options)
        except Exception:
            raise
        finally:
            pass

    def m_create_text(self, x: float, y: float, **options: Any) -> int:
        """Add a text at a place."""
        try:
            return self.__m_add("text", (x, y), options)
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw all steps."""
        try:
            brush.m_box(0, 0, *self.m_box[2:], self.m_options["bg"])
            for name, places, options in self.m_steps:
                getattr(self, "m_draw_" + name)(brush, places, options)
            return bool(self.m_steps)
        except Exception:
            raise
        finally:
            pass

    def m_draw_image(self, brush: PageBrush, places: Any, options: dict[str, Any]) -> bool:
        """Draw a picture: its pixels when it has some, then its steps."""
        try:
            del places
            picture: DrawnPicture = options["image"]
            size, ground = picture.m_shown, picture.m_ground
            if isinstance(ground, (str, tuple)):
                brush.m_box(0, 0, *size, ground)
            else:
                small = ground.resize(size, DrawnPicture.LIBRARY.Resampling.LANCZOS)
                self.__m_show_pixels(brush, np.asarray(small.convert("RGBA")), size)
            return PicturePlayer(brush, size[0] / picture.size[0]).m_play(picture) > 0
        except Exception:
            raise
        finally:
            pass

    def __m_show_pixels(self, brush: PageBrush, pixels: Any, size: tuple[int, int]) -> bool:
        """Give the pixels to the graphics card; the room there is used again."""
        try:
            ui, values = brush.m_ui, pixels.astype(np.float32).ravel() / 255.0
            if self.m_texture and size == self.m_texture_size:
                ui.set_value(self.m_texture, values)
            else:
                self.m_drop()
                self.m_texture_size = size
                self.m_texture = ui.add_dynamic_texture(
                    *size, values, parent=self.m_window.m_textures)
            ui.draw_image(self.m_texture, brush.m_at(0, 0), brush.m_at(*size), parent=brush.m_node)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_drop(self) -> bool:
        """Free the room that the pixels took."""
        try:
            if self.m_texture:
                self.m_window.m_library.delete_item(self.m_texture)
            self.m_texture = 0
            return True
        except Exception:
            raise
        finally:
            pass

    def m_draw_line(self, brush: PageBrush, places: Any, options: dict[str, Any]) -> bool:
        """Draw a line, or its dashes when it is level or upright."""
        try:
            points = list(zip(places[::2], places[1::2], strict=True))
            thick, dash = options.get("width", 1), options.get("dash")
            if not dash:
                return brush.m_line(points, options["fill"], thick)
            (left, top), (right, bottom) = points
            length = max(abs(right - left), abs(bottom - top))
            for begin in range(0, int(length), sum(dash)):
                ends = [(left + (right - left) * at / length, top + (bottom - top) * at / length)
                        for at in (begin, min(length, begin + dash[0]))]
                brush.m_line(ends, options["fill"], thick)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_draw_oval(self, brush: PageBrush, places: Any, options: dict[str, Any]) -> bool:
        """Draw a circle."""
        try:
            left, top, right, bottom = places
            return brush.m_circle(((left + right) / 2, (top + bottom) / 2), (right - left) / 2,
                                  options["fill"], options.get("outline", ""))
        except Exception:
            raise
        finally:
            pass

    def m_draw_text(self, brush: PageBrush, places: Any, options: dict[str, Any]) -> bool:
        """Write a text; anchor names the side of it that lies at the place."""
        try:
            font, anchor = options.get("font", self.m_window.FONT), options.get("anchor", "center")
            file, size, text = PageFonts.s_File((*font, "")), abs(font[1]), str(options["text"])
            wide, high = brush.m_fonts.m_wide(text, file, size), PageFonts.s_Line(size)
            x = places[0] - (0 if "w" in anchor else wide if "e" in anchor and anchor != "center"
                             else wide / 2)
            y = places[1] - (0 if anchor[0] == "n" else high if anchor[0] == "s" else high / 2)
            return brush.m_text(round(x), round(y), text, options["fill"], file, size) > 0
        except Exception:
            raise
        finally:
            pass

    def m_renew(self) -> bool:
        """The window is made anew, and with it the room for pixels."""
        try:
            self.m_drop()
            return super().m_renew()
        except Exception:
            raise
        finally:
            pass

    def m_destroy(self) -> bool:
        """Free the pixels too."""
        try:
            self.m_drop()
            return super().m_destroy()
        except Exception:
            raise
        finally:
            pass
