"""A scaled screen: the tests that point at places on the image run again at 150 %."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

TESTS = ("test_picking.py",
         "test_viewer.py::test_panner_and_magnifier",
         "test_viewer.py::test_the_lines_follow_the_pixel_under_the_mouse",
         "test_viewer.py::test_right_click_opens_the_menu_but_a_drag_does_not",
         "test_viewer.py::test_mouse_zooms_pans_and_sets_contrast",
         "test_compare.py::test_the_cursor_follows_when_the_view_moves",
         "test_compare.py::test_images_of_different_sizes")


def test_places_on_the_image_on_a_scaled_screen(tmp_path: Path) -> None:
    """In a process of their own, as Qt reads the scale when it starts."""
    folder = Path(__file__).parent
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                           f"--basetemp={tmp_path / 'scaled'}", *(str(folder / name) for name in TESTS)],
                          env=os.environ | {"QT_SCALE_FACTOR": "1.5"}, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stdout[-3000:]
