"""``phot``, aperture photometry like IRAF phot, with star tracking; and ``lightcurve``, one star on many images."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myrafcli._complete import APERTURES, attach, header_keys
from myraflib.choices import BACKENDS, CENTER_ALGORITHMS, SKY_ALGORITHMS

STAR = "'RA DEC', such as '05:41:00 -02:27:00' or '85.25 -2.45'; 'X Y' with --pixels; or its id with --positions"


def register(subparsers: Any) -> None:
    """Add ``phot`` and ``lightcurve``."""
    parser = _common.add_command(
        subparsers, "phot", run_phot,
        "Aperture photometry, like IRAF phot. Give the stars' positions, or --track to follow the stars of a "
        "reference image through every frame.",
        covers=("photometry",))
    _common.add_files(parser)
    _common.add_positions(parser)
    _add_apertures(parser)
    parser.add_argument("--wide", action="store_true",
                        help="one row for each star, with the radius in the names of the columns: mag_3, mag_5, flag_5 "
                             "(default: no, a row for each star and aperture)")
    _add_sky(parser)
    attach(parser.add_argument("--itime",
                               help="exposure time, seconds or a header keyword such as EXPTIME (default: 1, with a "
                                    "warning when EXPTIME has another one)"),
           header_keys)
    _add_detector(parser)
    parser.add_argument("--calgorithm", choices=CENTER_ALGORITHMS,
                        help="centering (default: none, or centroid with --track)")
    _add_methods(parser)
    parser.add_argument("--fwhm-gauss", action=argparse.BooleanOptionalAction, default=False,
                        help="also fit a 2-D Gaussian FWHM per star (slow; default: no)")
    parser.add_argument("--backend", choices=BACKENDS, default="photutils",
                        help="the photometry method (default: photutils)")
    parser.add_argument("--track", action="store_true",
                        help="positions are on the reference: every frame is matched to it, so frames need not "
                             "be aligned; without positions, the reference's clean sources are tracked")
    parser.add_argument("--reference", "-r", default="0", metavar="N|FILE",
                        help="with --track, the reference: a position among FILE (from 0) or an image file "
                             "(default: 0)")
    _common.add_format(parser, "photometry")
    _common.add_examples(
        parser,
        "myraf phot image.fits -p stars.ecsv -a 3 5 --wide --itime EXPTIME --epadu GAIN --sort mag_5 --limit 10",
        'myraf phot "reduced/*.fits" -p stars.ecsv --track -a 5 --itime EXPTIME --epadu GAIN --save phot.ecsv',
    )

    parser = _common.add_command(
        subparsers, "lightcurve", run_lightcurve,
        "The light curve of a star: a row for each image, with BJD (TDB), airmass, the star's magnitude minus that of "
        "comparison stars, and the flux and magnitude of each star, all with their errors. The files do not change.",
        covers=("light_curve",))
    _common.add_files(parser)
    parser.add_argument("--star", required=True, metavar="STAR", help=f"the star to measure: {STAR}")
    parser.add_argument("--comparison", nargs="+", action="extend", required=True, metavar="STAR",
                        help="the stars to compare it with, given in the same way; their light is added")
    parser.add_argument("--check", metavar="STAR",
                        help="a star to compare with them, too, which shows whether they are constant (default: none)")
    parser.add_argument("--pixels", action="store_true",
                        help="the stars are given in pixels of the reference (default: on the sky)")
    parser.add_argument("--positions", "-p", metavar="TABLE",
                        help="a table file with the stars, as 'myraf daofind --save' writes it: each is given by its "
                             "id (or label) there")
    _common.add_origin(parser)
    _add_apertures(parser)
    _add_sky(parser)
    attach(parser.add_argument("--itime", "--exposure", default="EXPTIME",
                               help="exposure time, seconds or a header keyword (default: EXPTIME)"), header_keys)
    _add_detector(parser)
    parser.add_argument("--calgorithm", choices=CENTER_ALGORITHMS, default="centroid",
                        help="centering (default: centroid)")
    _add_methods(parser)
    parser.add_argument("--track", action=argparse.BooleanOptionalAction,
                        help="follow the stars from the reference through every image by their pattern, so the images "
                             "need not be aligned (default: yes for pixels; stars on the sky are placed by the WCS "
                             "of each image)")
    parser.add_argument("--reference", "-r", default="0", metavar="N|FILE",
                        help="the image that the pixels are on: a position among FILE (from 0) or an image file "
                             "(default: 0)")
    parser.add_argument("--target", help="what the times are for: a header keyword, 'RA DEC' or an object name looked "
                                         "up online (default: the star, else RA/DEC or OBJECT from the header)")
    _common.add_place(parser)
    _common.add_format(parser, "light_curve")
    _common.add_examples(
        parser,
        'myraf lightcurve "reduced/*.fits" --star "305.0 4.6192" --comparison "304.9985 4.6354" -a 5 --epadu GAIN '
        "--site 36.82 30.34 2500 --save curve.ecsv",
        'myraf lightcurve "reduced/*.fits" -p stars.ecsv --star 1 --comparison 6 7 --check 2 -a 5 --epadu GAIN '
        "--site 36.82 30.34 2500 --save curve.csv",
    )


# ----- the options that both have -----------------------------------------------------


def _add_apertures(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--apertures", "-a", type=float, nargs="+", action="extend", metavar="R",
                        help="aperture radii in pixels (default: 3; -a 3 5 or -a 3 -a 5)")


def _add_sky(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--annulus", type=float, default=10.0, help="sky annulus inner radius (default: 10)")
    parser.add_argument("--dannulus", type=float, default=10.0, help="sky annulus width (default: 10)")
    parser.add_argument("--zmag", type=float, default=25.0, help="magnitude zero point (default: 25)")


def _add_detector(parser: argparse.ArgumentParser) -> None:
    attach(parser.add_argument("--epadu", default="1",
                               help="gain, electrons per ADU: a number or a header keyword (default: 1)"),
           header_keys)
    parser.add_argument("--readnoise", type=float, default=0.0,
                        help="read noise, recorded only: as in IRAF phot for stars it does not change the errors "
                             "(default: 0)")


def _add_methods(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--cbox", type=float, default=5.0, help="centering box width (default: 5)")
    parser.add_argument("--salgorithm", choices=SKY_ALGORITHMS, default="mode",
                        help="sky fitting (default: mode)")
    attach(parser.add_argument("--headers", nargs="+", action="extend", metavar="KEY",
                               help="header keywords to add as columns (named KEY_hea)"), header_keys)


def _reference(args: argparse.Namespace) -> Any:
    """Return ``--reference`` as the library takes it: the number of an image, or the image in a file."""
    from myraflib.utils import Fixer

    number = Fixer.text_value(args.reference)
    return number if isinstance(number, int) and not isinstance(number, bool) else _common.open_image(args.reference)


# ----- running ------------------------------------------------------------------------


def run_phot(args: argparse.Namespace) -> int:
    from myraflib.utils import Fixer

    sources = _common.positions(args, required=not args.track)
    if not args.track and args.reference != "0":
        raise _common.UsageError("--reference needs --track")
    reference = _reference(args)
    itime = None if args.itime is None else Fixer.text_value(args.itime)
    images = _common.load(args)
    table = images.photometry(
        sources, apertures=args.apertures or APERTURES, annulus=args.annulus, dannulus=args.dannulus, zmag=args.zmag,
        itime=itime, epadu=Fixer.text_value(args.epadu), readnoise=args.readnoise, calgorithm=args.calgorithm,
        cbox=args.cbox, salgorithm=args.salgorithm, headers=args.headers, fwhm_gauss=args.fwhm_gauss, wide=args.wide,
        track=args.track, reference=reference)
    return _common.print_table(args, table)


def run_lightcurve(args: argparse.Namespace) -> int:
    from myraflib.utils import Fixer

    star, comparison, check = _stars(args)
    reference = _reference(args)
    images = _common.load(args)
    table = images.light_curve(
        star, comparison, check, apertures=args.apertures or APERTURES, annulus=args.annulus, dannulus=args.dannulus,
        zmag=args.zmag, itime=Fixer.text_value(args.itime), epadu=Fixer.text_value(args.epadu),
        readnoise=args.readnoise, calgorithm=args.calgorithm, cbox=args.cbox, salgorithm=args.salgorithm,
        headers=args.headers, track=args.track, reference=reference, target=args.target, location=_common.place(args),
        west_longitude=args.west_longitude)
    return _common.print_table(args, table)


def _stars(args: argparse.Namespace) -> tuple[Any, Any, Any]:
    """Return ``--star``, ``--comparison`` and ``--check`` as the library takes them."""
    given = [args.star, *args.comparison, *([] if args.check is None else [args.check])]
    if args.positions:
        if args.pixels:
            raise _common.UsageError("--pixels: with --positions the stars are given by their id")
        places = _common.stars_in(args, given)
    elif args.pixels:
        offset = -1.0 if args.one_based else 0.0
        places = [[value + offset for value in _pixel(text)] for text in given]
    else:
        if args.one_based:
            raise _common.UsageError("--one-based needs --pixels or --positions")
        places = given
    end = 1 + len(args.comparison)
    return places[0], places[1:end], None if args.check is None else places[end]


def _pixel(text: str) -> tuple[float, float]:
    """Return the two numbers in ``'X Y'``."""
    try:
        x, y = (float(part) for part in text.replace(",", " ").split())
    except ValueError:
        raise _common.UsageError(f"{text!r}: give each star as 'X Y' with --pixels") from None
    return x, y
