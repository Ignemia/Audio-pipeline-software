"""What the app serves, laid out as Vite does it, without Node.js: a fresh clone has no build."""

import re
from pathlib import Path

WEBAPP = Path(__file__).resolve().parents[3] / "frontend" / "webapp"


class BuiltWebPage:
    """The real pages, whose scripts are the untranslated sources; no browser runs them."""

    PAGES: tuple[str, ...] = ("index.html", "review.html")
    STYLE: str = "body { margin: 0; }\n"

    @staticmethod
    def s_Make(folder: Path) -> Path:
        """Write both pages and their assets into folder and return it."""
        try:
            assets = folder / "assets"
            assets.mkdir(parents=True)
            (assets / "style-1.css").write_text(BuiltWebPage.STYLE, encoding="utf-8", newline="\n")
            link = '<link rel="stylesheet" href="/assets/style-1.css">\n  </head>'
            for page in BuiltWebPage.PAGES:
                text = (WEBAPP / page).read_text(encoding="utf-8")
                script = re.search(r'src="/(src/(\w+)\.ts)"', text)
                if script is None:
                    raise RuntimeError(f"{page} starts no script")
                (assets / f"{script[2]}-1.js").write_bytes((WEBAPP / script[1]).read_bytes())
                text = text.replace(script[0], f'src="/assets/{script[2]}-1.js"')
                (folder / page).write_text(text.replace("</head>", link), encoding="utf-8")
            return folder
        except OSError as exc:
            raise RuntimeError(f"No web page for the test: {exc}") from exc
        finally:
            pass
