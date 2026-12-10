"""Source detection commands: ``background``, ``extract``, ``daofind``."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common


def register(subparsers: Any) -> None:
    """Add ``background``, ``extract`` and ``daofind``."""
    parser = _common.add_command(
        subparsers, "background", run_background,
        "Measure the 2-D sky background (SExtractor style): print its level, or save the maps with --output-dir.",
        covers=("background",))
    _common.add_files(parser)
    _add_mesh(parser)
    parser.add_argument("--output-dir", "-o", metavar="DIR",
                        help="save each background map in this folder, under the image's file name")
    parser.add_argument("--rms", action="store_true", help="with --output-dir, save the RMS maps instead")
    parser.add_argument("--overwrite", action="store_true", help="replace files that already exist there")
    _common.add_format(parser)

    parser = _common.add_command(subparsers, "extract", run_extract,
                                 "Find sources, SExtractor style (photutils SourceCatalog).", covers=("extract",))
    _common.add_files(parser)
    parser.add_argument("--threshold", type=float, default=1.5,
                        help="detection threshold, in background RMS (default: 1.5)")
    parser.add_argument("--n-pixels", type=int, default=5, help="fewest connected pixels in a source (default: 5)")
    parser.add_argument("--deblend", action=argparse.BooleanOptionalAction, default=True,
                        help="separate overlapping sources (default: yes)")
    parser.add_argument("--n-levels", type=int, default=32, help="deblending levels (default: 32)")
    parser.add_argument("--contrast", type=float, default=0.005, help="deblending contrast (default: 0.005)")
    _add_mesh(parser)
    _common.add_origin(parser)
    _common.add_format(parser)

    parser = _common.add_command(subparsers, "daofind", run_daofind,
                                 "Find stars with DAOFIND (photutils DAOStarFinder), IRAF's defaults.",
                                 covers=("daofind",))
    _common.add_files(parser)
    parser.add_argument("--fwhm", type=float, default=2.5, help="the stars' FWHM in pixels (default: 2.5)")
    parser.add_argument("--threshold", type=float, default=4.0, help="threshold, in --sigma (default: 4)")
    parser.add_argument("--sigma", type=float,
                        help="the background noise (default: measured from the background map)")
    parser.add_argument("--ratio", type=float, default=1.0, help="minor/major axis ratio of the kernel (default: 1)")
    parser.add_argument("--theta", type=float, default=0.0, help="kernel position angle, degrees (default: 0)")
    parser.add_argument("--sigma-radius", type=float, default=1.5, help="kernel truncation radius (default: 1.5)")
    parser.add_argument("--sharpness", nargs=2, type=float, default=(0.2, 1.0), metavar=("LOW", "HIGH"),
                        help="accepted sharpness (default: 0.2 1.0)")
    parser.add_argument("--roundness", nargs=2, type=float, default=(-1.0, 1.0), metavar=("LOW", "HIGH"),
                        help="accepted roundness (default: -1 1)")
    parser.add_argument("--exclude-border", action=argparse.BooleanOptionalAction, default=False,
                        help="leave out stars near the edge (default: no)")
    _common.add_origin(parser)
    _common.add_format(parser)


def _add_mesh(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--box-size", type=int, default=64, help="background mesh size in pixels (default: 64)")
    parser.add_argument("--filter-size", type=int, default=3, help="background median filter size (default: 3)")


def run_background(args: argparse.Namespace) -> int:
    from astropy.table import QTable

    images = _common.load(args)
    backgrounds = images.background(args.box_size, args.filter_size)
    if args.output_dir:
        from myraflib.fits import Fits
        from myraflib.fitsarray import FitsArray

        maps = [Fits.from_data_header(background.background_rms if args.rms else background.background, header)
                for background, header in zip(backgrounds, images.pure_header(), strict=True)]
        names = [image.path.name if image.path is not None else f"{image.label}.fits" for image in images]
        saved = FitsArray(maps, names=names).save(args.output_dir, overwrite=args.overwrite)
        _common.note(args, f"wrote {len(saved)} background map(s) to {args.output_dir}")
        return 0
    table = QTable({
        "image": images.labels(),
        "background": [float(background.background_median) for background in backgrounds],
        "rms": [float(background.background_rms_median) for background in backgrounds],
    })
    return _common.print_table(args, table)


def run_extract(args: argparse.Namespace) -> int:
    table = _common.load(args).extract(args.threshold, args.n_pixels, args.deblend, args.n_levels, args.contrast,
                                       args.box_size, args.filter_size)
    return _common.print_table(args, table)


def run_daofind(args: argparse.Namespace) -> int:
    table = _common.load(args).daofind(args.fwhm, args.threshold, args.sigma, args.ratio, args.theta,
                                       args.sigma_radius, tuple(args.sharpness), tuple(args.roundness),
                                       args.exclude_border)
    return _common.print_table(args, table)
