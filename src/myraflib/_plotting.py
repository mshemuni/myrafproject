"""Showing images with matplotlib: a window, a PNG file, a point picker, an animation.

Images are drawn with the origin at the bottom left (y up, as in IRAF and
DS9) and, by default, with IRAF's zscale display limits. Writing a file
uses matplotlib's Agg canvas directly, so it works with no display at all.
Opening a window needs an interactive backend (Qt from ``myraf[gui]``, or
Tk); without one :class:`~myraflib.errors.DisplayError` says what to do. In a
Jupyter notebook :func:`show` draws below the cell instead.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
from astropy.table import QTable

from myraflib import _log
from myraflib.utils import Checker

logger = _log.logger(__name__)

CMAP = "Greys_r"


def limits(data: npt.ArrayLike, scale: bool = True) -> tuple[float, float]:
    """Return the display limits: IRAF's zscale, or the finite min and max when ``scale`` is False."""
    values = np.asarray(data, dtype=np.float64)
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return 0.0, 1.0
    if scale:
        from astropy.visualization import ZScaleInterval

        low, high = ZScaleInterval().get_limits(finite)
    else:
        low, high = finite.min(), finite.max()
    return float(low), float(high) if high > low else float(low) + 1.0


def draw(ax: Any, data: npt.ArrayLike, scale: bool = True, xs: npt.ArrayLike | None = None,
         ys: npt.ArrayLike | None = None, title: str | None = None, cmap: str = CMAP) -> Any:
    """Draw ``data`` on the matplotlib axes ``ax``, circle the points ``(xs, ys)``; return the image artist."""
    low, high = limits(data, scale)
    image = ax.imshow(np.asarray(data), origin="lower", cmap=cmap, vmin=low, vmax=high, interpolation="nearest")
    if xs is not None and ys is not None and np.size(xs):
        ax.scatter(xs, ys, s=80, facecolors="none", edgecolors="tab:red", linewidths=1)
    if title:
        ax.set_title(title, fontsize=9)
    ax.set_xlabel("x (pixel)")
    ax.set_ylabel("y (pixel)")
    return image


def show(data: npt.ArrayLike, scale: bool = True, xs: npt.ArrayLike | None = None,
         ys: npt.ArrayLike | None = None, title: str | None = None, output: str | Path | None = None,
         dpi: int = 100) -> Path | None:
    """Show ``data`` in a window or a notebook, or write it to ``output`` (PNG, PDF, ...) and return the path."""
    if output is not None:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        path = Path(output)
        figure = Figure(figsize=(8, 8), dpi=dpi, layout="constrained")
        FigureCanvasAgg(figure)
        draw(figure.add_subplot(), data, scale, xs, ys, title)
        path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(path)
        logger.info("image written to %s", path)
        return path
    import matplotlib.pyplot as plt

    Checker.display(notebook=True)
    figure, ax = plt.subplots(figsize=(8, 8), layout="constrained")
    draw(ax, data, scale, xs, ys, title)
    plt.show()
    plt.close(figure)
    return None


def coordinate_picker(data: npt.ArrayLike, scale: bool = True, title: str | None = None) -> QTable:
    """Show ``data`` and return the points the user clicks, as a table of ``x, y`` (0-based pixels)."""
    import matplotlib.pyplot as plt
    from astropy import units as u
    from mpl_point_clicker import clicker

    Checker.display()
    figure, ax = plt.subplots(figsize=(8, 8), layout="constrained")
    draw(ax, data, scale, title=title or "click the stars, then close the window")
    picker = clicker(ax, ["star"], markers=["o"])
    plt.show()
    points = np.asarray(picker.get_positions().get("star", []), dtype=np.float64).reshape(-1, 2)
    plt.close(figure)
    table = QTable()
    table["x"] = points[:, 0] * u.pix
    table["y"] = points[:, 1] * u.pix
    return table


def animate(frames: Sequence[npt.ArrayLike], titles: Sequence[str] | None = None, scale: bool = True,
            interval: int = 200, output: str | Path | None = None, dpi: int = 100,
            positions: Sequence[tuple[npt.ArrayLike, npt.ArrayLike]] | None = None) -> Path | None:
    """Play ``frames`` one after another (for ``FitsArray.show``), or write them as a GIF to ``output``.

    Display limits come from the first frame, so brightness changes stay visible.
    ``positions`` gives ``(xs, ys)`` to circle on each frame.
    """
    if len(frames) == 0:
        raise ValueError("no frames to show")
    names = list(titles) if titles is not None else [f"frame {index + 1}" for index in range(len(frames))]
    if len(names) != len(frames):
        raise ValueError("give one title per frame")
    if positions is not None and len(positions) != len(frames):
        raise ValueError("give one set of positions per frame")
    from matplotlib.animation import FuncAnimation, PillowWriter

    if output is None:
        import matplotlib.pyplot as plt

        Checker.display()
        figure, ax = plt.subplots(figsize=(8, 8), layout="constrained")
    else:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        figure = Figure(figsize=(8, 8), dpi=dpi, layout="constrained")
        FigureCanvasAgg(figure)
        ax = figure.add_subplot()
    image = draw(ax, frames[0], scale, title=names[0])
    marks = None
    if positions is not None:
        marks = ax.scatter([], [], s=80, facecolors="none", edgecolors="tab:red", linewidths=1)

    def update(index: int) -> list[Any]:
        image.set_data(np.asarray(frames[index]))
        ax.set_title(names[index], fontsize=9)
        if marks is not None and positions is not None:
            xs, ys = positions[index]
            marks.set_offsets(np.column_stack([np.ravel(xs), np.ravel(ys)]))
            return [image, marks]
        return [image]

    animation = FuncAnimation(figure, update, frames=len(frames), interval=interval, blit=False)
    if output is not None:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        animation.save(str(path), writer=PillowWriter(fps=max(1, round(1000 / interval))), dpi=dpi)
        logger.info("animation written to %s", path)
        return path
    plt.show()
    plt.close(figure)
    return None
