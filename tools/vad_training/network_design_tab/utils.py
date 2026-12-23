"""Widgets and the verdict text scoped to NetworkDesignTab."""

from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T


def Design_Button(ui: Any, parent: Any, text: str, action: Any, strong: bool = False) -> Any:
    """Create a button in the window's style."""
    try:
        return ui.CTkButton(
            parent, text=text, command=action, height=32, corner_radius=8, width=20,
            font=T.s_Font(12, strong), fg_color=T.ACCENT if strong else T.RAISED,
            hover_color=T.ACCENT_LIGHT if strong else T.BORDER,
        )
    except Exception:
        raise
    finally:
        pass


def Design_Text(ui: Any, parent: Any) -> Any:
    """Create a wrapping text line."""
    try:
        label = ui.CTkLabel(
            parent, text="", font=T.s_Font(12), text_color=T.MUTED, justify="left", anchor="w",
            wraplength=264,
        )
        label.pack(fill="x")
        return label
    except Exception:
        raise
    finally:
        pass


def Design_Verdict(result: dict[str, Any]) -> tuple[str, str]:
    """Return the comparison of the two scores and its colour."""
    try:
        if "error" in result:
            return f"Not possible: {result['error']}", T.WARNING
        new, old = result["edited"], result["original"]
        better = new["error"] < old["error"]
        verdict = "Better than the original." if better else "Worse than the original."
        tint = T.SUCCESS if better else T.WARNING
        if abs(new["error"] - old["error"]) < 5e-4:
            verdict, tint = "No real difference to the original.", T.MUTED
        return (
            f"Opening error {100 * (1.0 - new['score']):.1f} % "
            f"(was {100 * (1.0 - old['score']):.1f} %)\n"
            f"Right kind: {new['kinds']}\n(was {old['kinds']})\n"
            f"Resonance {100 * new['resonance']:.1f} (was {100 * old['resonance']:.1f})\n"
            f"Noise let through {new['noise']:.0%} (was {old['noise']:.0%})\n"
            f"Error {new['error']:.3f} (was {old['error']:.3f})\n{verdict}", tint,
        )
    except Exception:
        return "The result cannot be shown.", T.WARNING
    finally:
        pass
