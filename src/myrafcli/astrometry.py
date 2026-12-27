"""Astrometry commands: ``p2s``, ``s2p``, ``map2sky``, ``solve``."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myrafcli._complete import attach, simbad_servers


def register(subparsers: Any) -> None:
    """Add ``p2s``, ``s2p``, ``map2sky`` and ``solve``."""
    parser = _common.add_command(subparsers, "p2s", run_p2s, "Convert pixel positions to sky positions (WCS).",
                                 covers=("pixels_to_skys",))
    _common.add_files(parser)
    _common.add_positions(parser, sky=False)
    _common.add_format(parser, "pixels_to_skys")
    _common.add_examples(
        parser,
        "myraf p2s image.fits --xy 75 28",
        "myraf p2s image.fits -p stars.ecsv --save sky.ecsv",
    )

    parser = _common.add_command(subparsers, "s2p", run_s2p, "Convert sky positions to pixel positions (WCS).",
                                 covers=("skys_to_pixels",))
    _common.add_files(parser)
    parser.add_argument("--sky", action="append", metavar="'RA DEC'",
                        help="a sky position: degrees ('85.25 -2.45') or sexagesimal with RA in hours "
                             "('05:41:00 -02:27:00') (repeat for more)")
    parser.add_argument("--ra", nargs="+", action="extend", metavar="RA",
                        help="right ascensions (degrees, or hours if sexagesimal)")
    parser.add_argument("--dec", nargs="+", action="extend", metavar="DEC",
                        help="declinations, one per --ra (a negative sexagesimal one needs --sky)")
    _common.add_origin(parser)
    _common.add_format(parser, "skys_to_pixels")
    _common.add_examples(parser, 'myraf s2p image.fits --sky "20:20:00 +04:38:00"')

    parser = _common.add_command(subparsers, "map2sky", run_map2sky,
                                 "List the Simbad objects inside images (needs a network).", covers=("map_to_sky",))
    _common.add_files(parser)
    attach(parser.add_argument("--server", metavar="NAME",
                               help="the Simbad server to ask, e.g. simbad.idia.ac.za when CDS's own is offline "
                                    "(default: the edit.wcs.simbad_server setting)"), simbad_servers)
    _common.add_origin(parser)
    _common.add_format(parser, "map_to_sky")
    _common.add_examples(parser, "myraf map2sky image.fits --save objects.ecsv")

    parser = _common.add_command(subparsers, "solve", run_solve,
                                 "Plate solve images with astrometry.net (needs a network and an API key).",
                                 covers=("solve_field",))
    _common.add_files(parser)
    parser.add_argument("--api-key", help="your astrometry.net API key (default: the api_key setting)")
    parser.add_argument("--timeout", type=int, default=120, help="seconds to wait per image (default: 120)")
    parser.add_argument("--force-image-upload", action="store_true",
                        help="upload the image instead of the sources MYRaf finds")
    _common.add_output(parser)
    _common.add_examples(parser, 'myraf solve "reduced/*.fits" -o solved')


def run_p2s(args: argparse.Namespace) -> int:
    return _common.print_table(args, _common.load(args).pixels_to_skys(_common.positions(args)))


def run_s2p(args: argparse.Namespace) -> int:
    if args.sky and (args.ra or args.dec):
        raise _common.UsageError("give --sky, or --ra and --dec, not both")
    if not args.sky and not (args.ra and args.dec):
        raise _common.UsageError("give --sky, or --ra and --dec")
    table = _common.load(args).skys_to_pixels(skys=args.sky, ra=args.ra, dec=args.dec)
    return _common.print_table(args, table)


def run_map2sky(args: argparse.Namespace) -> int:
    return _common.print_table(args, _common.load(args).map_to_sky(args.server))


def run_solve(args: argparse.Namespace) -> int:
    images = _common.load(args)
    return _common.write_images(args, images, lambda images, save_to: images.solve_field(
        args.api_key, args.timeout, args.force_image_upload, save_to=save_to))
