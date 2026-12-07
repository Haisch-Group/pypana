"""Exports the figures of the tutorials from their code snippets.

Run it after changing a snippet or the plots: ``uv run python docs/make_figures.py``.
"""

import ast
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from plotly.graph_objects import Figure

from pypana.plots.base.plot import Plot

SOURCE = Path(__file__).resolve().parent / "source"
SNIPPETS = SOURCE / "tutorials" / "code"
FIGURES = SOURCE / "_static"
EXAMPLES = Path(__file__).resolve().parents[1] / "ExampleFiles"
NOTEBOOK_FOLDER = Path("JupyterNotebooks") / "tutorials"


class TutorialFigures:
    """The figures of one tutorial, one per snippet that ends in a plot."""

    def __init__(self, snippets: Path) -> None:
        """Prepares the snippets of a tutorial, run in the order of their names.

        Args:
            snippets: The folder of the snippets, named after the tutorial.
        """
        self._snippets = sorted(snippets.glob("*.py"))
        self._figures = FIGURES / snippets.name

    def export(self) -> None:
        """Runs the snippets in one namespace and writes the figure of each that ends in one."""
        namespace: dict[str, object] = {}

        for snippet in self._snippets:
            result = self._run(snippet, namespace)

            if isinstance(result, Plot):
                result = result.render()

            if isinstance(result, Figure):
                self._write(result, self._figures / f"{snippet.stem}.svg")

    @staticmethod
    def _run(snippet: Path, namespace: dict[str, object]) -> object:
        """Runs the snippet; the value of a last expression, as a notebook shows it."""
        tree = ast.parse(snippet.read_text(encoding="utf-8"))
        last = tree.body[-1] if tree.body else None

        if isinstance(last, ast.Expr):
            tree.body.pop()
            exec(compile(tree, snippet, "exec"), namespace)

            return eval(compile(ast.Expression(last.value), snippet, "eval"), namespace)

        exec(compile(tree, snippet, "exec"), namespace)

        return None

    @staticmethod
    def _write(figure: Figure, path: Path) -> None:
        """Writes the figure as SVG, unless its data is unchanged; plotly's SVGs differ on every export."""
        digest = hashlib.sha256(str(figure.to_json()).encode()).hexdigest()
        header = f"<!-- figure sha256 {digest} -->\n"

        if path.exists() and path.read_text(encoding="utf-8").startswith(header):
            return

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(header + figure.to_image("svg").decode(), encoding="utf-8")
        print(f"wrote {path.relative_to(SOURCE)}")


if __name__ == "__main__":
    # the snippets load "../../ExampleFiles" and may save files, so they run in a temporary copy of that layout
    with TemporaryDirectory() as root:
        (Path(root) / "ExampleFiles").symlink_to(EXAMPLES)
        folder = Path(root) / NOTEBOOK_FOLDER
        folder.mkdir(parents=True)
        os.chdir(folder)

        for tutorial in sorted(SNIPPETS.iterdir()):
            TutorialFigures(tutorial).export()
