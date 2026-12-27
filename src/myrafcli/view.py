"""Looking at images: ``show``, ``value``, ``stat``."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myraflib.choices import STAR_COLUMNS


def register(subparsers: Any) -> None:
    """Add ``show``, ``value`` and ``stat``."""
    parser = _common.add_command(
        subparsers, "show", run_show,
        "Show images in a window (several play one after another), or save a PNG (a GIF for several) with --output.",
        covers=("show",))
    _common.add_files(parser)
    parser.add_argument("--output", metavar="FILE",
                        help="save the picture to this file (PNG, PDF, ... by extension; GIF for several images) "
                             "instead of opening a window: works over SSH and without a display")
    parser.add_argument("--scale", action=argparse.BooleanOptionalAction, default=True,
                        help="IRAF zscale display limits (default: yes; --no-scale shows min to max)")
    parser.add_argument("--interval", type=int, default=200, metavar="MS",
                        help="time per image when showing several, in milliseconds (default: 200)")
    parser.add_argument("--xy", nargs=2, type=float, action="append", metavar=("X", "Y"),
                        help="circle a pixel position (repeat for more)")
    parser.add_argument("--positions", "-p", metavar="TABLE", help="circle the positions in this table file")
    parser.add_argument("--sky", action="append", metavar="'RA DEC'", help="circle a sky position (repeat for more)")
    _common.add_origin(parser)
    _common.add_files_format(parser)
    _common.add_examples(
        parser,
        "myraf show image.fits -p stars.ecsv --output stars.png",
        'myraf show "reduced/*.fits" --output night.gif',
    )

    parser = _common.add_command(subparsers, "value", run_value, "Print pixel values at whole-pixel positions.",
                                 covers=("value",))
    _common.add_files(parser)
    parser.add_argument("--xy", nargs=2, type=int, action="append", required=True, metavar=("X", "Y"),
                        help="a pixel: column X, row Y (repeat for more)")
    _common.add_origin(parser)
    _common.add_format(parser, "value")
    _common.add_examples(parser, "myraf value image.fits --xy 75 28 --xy 80 82")

    parser = _common.add_command(subparsers, "info", run_info,
                                 "Print what images are: size, filter, exposure, sky position, corrections; and the "
                                 "width of the stars, with --stars.", covers=("info",))
    _common.add_files(parser)
    parser.add_argument("--stars", action="store_true",
                        help="read the pixels too: the sky, the width (fwhm) and number of the stars, and the "
                             "saturated pixels; not needed when --columns or --sort names one of these")
    _common.add_format(parser, "info")
    _common.add_examples(parser, 'myraf info "night/*.fits"', "myraf info image.fits --stars -f compact")

    parser = _common.add_command(subparsers, "stat", run_stat,
                                 "Print image statistics (npix, mean, stddev, min, max), like IRAF imstatistics.",
                                 covers=("imstat",))
    _common.add_files(parser)
    _common.add_format(parser, "imstat")
    _common.add_examples(
        parser,
        'myraf stat "night/*.fits"',
        'myraf stat "night/*.fits" --columns image mean --sort -mean --limit 5',
    )


def run_show(args: argparse.Namespace) -> int:
    images = _common.load(args)
    sources = _common.positions(args, required=False)
    if len(images) == 1:
        written = images[0].show(scale=args.scale, sources=sources, output=args.output)
    else:
        written = images.show(scale=args.scale, sources=sources, output=args.output, interval=args.interval)
    if written is not None:
        return _common.print_files(args, [written], f"wrote {written}")
    return _common.print_json(args, _common.written([])) if args.format == "json" else 0


def run_value(args: argparse.Namespace) -> int:
    import numpy as np

    pixels = np.asarray(args.xy, dtype=np.int64) - (1 if args.one_based else 0)
    table = _common.load(args).value(pixels[:, 0], pixels[:, 1])
    return _common.print_table(args, table)


def run_info(args: argparse.Namespace) -> int:
    asked = {*(args.columns or ()), (args.sort or "").removeprefix("-")}
    return _common.print_table(args, _common.load(args).info(args.stars or not asked.isdisjoint(STAR_COLUMNS)))


def run_stat(args: argparse.Namespace) -> int:
    return _common.print_table(args, _common.load(args).imstat())
