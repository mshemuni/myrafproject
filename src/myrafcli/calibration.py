"""Calibration commands: ``clean``, ``reduce``, ``ccdproc``, ``fix-sky``, ``combine``."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from myrafcli import _common
from myraflib.choices import (
    CLEAN_TYPES, COMBINE_METHODS, COMBINE_OPTIONS, COMBINE_PRESETS, FS_MODES, PSF_MODELS, REJECTIONS, SCALINGS,
)


MASTERS = ("zero", "dark", "flat")


def register(subparsers: Any) -> None:
    """Add ``clean``, ``reduce``, ``ccdproc``, ``fix-sky`` and ``combine``."""
    parser = _common.add_command(subparsers, "clean", run_clean,
                                 "Remove cosmic rays with L.A.Cosmic (ccdproc cosmicray_lacosmic).",
                                 covers=("cosmic_clean",))
    _common.add_files(parser)
    parser.add_argument("--sigclip", type=float, default=4.5, help="detection limit, in sigma (default: 4.5)")
    parser.add_argument("--sigfrac", type=float, default=0.3,
                        help="detection limit for neighbouring pixels, as a fraction of --sigclip (default: 0.3)")
    parser.add_argument("--objlim", type=float, default=5.0,
                        help="contrast limit between a cosmic ray and a star (default: 5)")
    parser.add_argument("--gain", type=float, default=1.0, help="gain, electrons per ADU (default: 1)")
    parser.add_argument("--readnoise", type=float, default=6.5, help="read noise, electrons (default: 6.5)")
    parser.add_argument("--satlevel", type=float, default=65535.0, help="saturation level, electrons (default: 65535)")
    parser.add_argument("--niter", type=int, default=4, help="iterations (default: 4)")
    parser.add_argument("--sepmed", action=argparse.BooleanOptionalAction, default=True,
                        help="use the separable median filter (faster; default: yes)")
    parser.add_argument("--cleantype", choices=CLEAN_TYPES, default="meanmask",
                        help="how cleaned pixels are filled; median is the same as medmask (default: meanmask)")
    parser.add_argument("--fsmode", choices=FS_MODES, default="median",
                        help="how the fine structure image is made (default: median)")
    parser.add_argument("--psfmodel", choices=PSF_MODELS, default="gauss",
                        help="PSF model for --fsmode convolve (default: gauss)")
    parser.add_argument("--psffwhm", type=float, default=2.5, help="PSF FWHM in pixels (default: 2.5)")
    parser.add_argument("--psfsize", type=int, default=7, help="PSF kernel size in pixels, odd (default: 7)")
    parser.add_argument("--psfk", metavar="FILE",
                        help="a PSF kernel for --fsmode convolve: a .npy file or a text file of numbers "
                             "(replaces --psfmodel)")
    parser.add_argument("--psfbeta", type=float, default=4.765, help="Moffat beta (default: 4.765)")
    parser.add_argument("--gain-apply", action=argparse.BooleanOptionalAction, default=True,
                        help="return the image in electrons, multiplied by --gain (default: yes)")
    parser.add_argument("--stars", action=argparse.BooleanOptionalAction, default=True,
                        help="find and fill the pixels of a star by its own profile, so that stars that were hit keep "
                             "their brightness; without it L.A.Cosmic alone (default: yes)")
    _common.add_output(parser)
    _common.add_examples(parser, 'myraf clean "reduced/*.fits" --gain 1.5 --readnoise 6 -o cleaned')

    parser = _common.add_command(subparsers, "reduce", run_reduce,
                                 "Make the masters of a night, and correct its objects with those that fit.",
                                 covers=("reduce",))
    _common.add_files(parser, "all images of a night: paths or patterns (*, ?, [...], **); IMAGETYP says what each is")
    for kind in MASTERS:
        parser.add_argument(f"--{kind}", nargs="+", action="extend", metavar="FILE",
                            help=f"a master {kind} that you have, or several; none: without this correction (default: "
                                 "auto, made from the images)")
    parser.add_argument("--reject", choices=REJECTIONS,
                        help="which pixels are left out of all masters (default: as 'myraf combine' for each --kind)")
    parser.add_argument("--masters", metavar="DIR",
                        help="folder for the new masters (default: masters in --output-dir)")
    _common.add_output(parser, required=True)
    _common.add_examples(
        parser,
        'myraf reduce "night/*.fits" -o reduced',
        'myraf reduce "night/*.fits" --dark none --flat master/flat.fits -o no-dark',
    )

    parser = _common.add_command(subparsers, "ccdproc", run_ccdproc,
                                 "Apply zero (bias), dark and flat corrections, like IRAF ccdproc.",
                                 covers=("ccdproc", "zero_correction", "dark_correction", "flat_correction"))
    _common.add_files(parser)
    parser.add_argument("--zero", metavar="FILE", help="the master zero (bias)")
    parser.add_argument("--dark", metavar="FILE", help="the master dark")
    parser.add_argument("--flat", metavar="FILE", help="the master flat")
    parser.add_argument("--exposure", default="auto",
                        help="how the dark is scaled: auto (DARKTIME, else EXPTIME), a keyword, or none "
                             "(default: auto)")
    parser.add_argument("--force", action="store_true", help="apply a correction the images already had")
    _common.add_output(parser)
    _common.add_examples(
        parser,
        'myraf ccdproc "night/object*.fits" --zero master/zero.fits --dark master/dark.fits '
        '--flat master/flat.fits -o reduced',
    )

    parser = _common.add_command(subparsers, "fix-sky", run_fix_sky,
                                 "Bring the sky of images to one level, by adding a constant to each.",
                                 covers=("fix_sky",))
    _common.add_files(parser)
    add_zero(parser, "which level", "mean")
    _common.add_output(parser)
    _common.add_examples(
        parser,
        'myraf fix-sky "reduced/*.fits" -o same-sky',
        'myraf fix-sky "reduced/*.fits" --zero 0.0 -o without-sky',
    )

    parser = _common.add_command(
        subparsers, "combine", run_combine,
        "Combine images into one, like IRAF imcombine, zerocombine, darkcombine and flatcombine.",
        covers=("combine", "zero_combine", "dark_combine", "flat_combine"))
    _common.add_files(parser)
    parser.add_argument("--kind", choices=tuple(COMBINE_PRESETS), default="plain",
                        help="IRAF's presets: zero, dark, flat (but scaled by the median; --scale mode is as IRAF), "
                             "or plain imcombine (default: plain); the options below change the preset")
    parser.add_argument("--method", choices=COMBINE_METHODS, help="how pixels are combined")
    parser.add_argument("--reject", choices=REJECTIONS, help="which pixels are rejected first")
    parser.add_argument("--scale", choices=SCALINGS, help="how images are scaled first")
    add_zero(parser, "bring the sky of the images to one level first", "mean; none with the other --kind")
    parser.add_argument("--nlow", type=int, help="minmax: lowest values rejected")
    parser.add_argument("--nhigh", type=int, help="minmax: highest values rejected")
    parser.add_argument("--nkeep", type=int, help="the fewest values kept")
    parser.add_argument("--lsigma", type=float, help="lower clipping limit, in sigma")
    parser.add_argument("--hsigma", type=float, help="upper clipping limit, in sigma")
    parser.add_argument("--blank", type=float, help="the value of pixels with nothing left")
    parser.add_argument("--minreplace", type=float, metavar="VALUE",
                        help="--kind flat: raise lower pixels to this value first, so that no image is divided by 0 "
                             "(default: 1); flats with a median below 10 times this are left as they are")
    parser.add_argument("--exposure-key", dest="exposure", metavar="KEY",
                        help="the exposure keyword for --scale exposure (default: EXPTIME)")
    parser.add_argument("--output", required=True, metavar="FILE", help="the combined image")
    parser.add_argument("--overwrite", action="store_true", help="replace the file if it exists")
    _common.add_files_format(parser)
    _common.add_examples(
        parser,
        'myraf combine "night/zero*.fits" --kind zero --output master/zero.fits',
        'myraf combine "aligned/*.fits" --output deep.fits',
    )


def add_zero(parser: argparse.ArgumentParser, help: str, default: str) -> None:
    """Add ``--zero``, the level that the sky of the images gets; ``Fixer.sky_level`` reads it."""
    parser.add_argument("--zero", metavar="LEVEL",
                        help=f"{help}: mean, median or mode (the mean of what all images have), a number with a point "
                             "(this level), a whole number (that of this image, from 0), a file (that of its image), "
                             f"or none (default: {default})")


def run_clean(args: argparse.Namespace) -> int:
    from myraflib.files import read_kernel

    psfk = read_kernel(args.psfk) if args.psfk else None
    images = _common.load(args)
    options = {name: getattr(args, name) for name in (
        "sigclip", "sigfrac", "objlim", "gain", "readnoise", "satlevel", "niter", "sepmed", "cleantype", "fsmode",
        "psfmodel", "psffwhm", "psfsize", "psfbeta", "gain_apply", "stars")}
    return _common.write_images(args, images, lambda images, save_to: images.cosmic_clean(
        **options, psfk=psfk, save_to=save_to))


def run_reduce(args: argparse.Namespace) -> int:
    from myraflib.utils import Fixer

    masters = {kind: Fixer.masters(words) for kind in MASTERS if (words := getattr(args, kind))}
    reduced = _common.load(args).reduce(args.output_dir, **masters, reject=args.reject, masters=args.masters,
                                        overwrite=args.overwrite)
    note = "\n".join([*_common.summary(args), f"wrote {len(reduced)} image(s) to {args.output_dir}"])
    return _common.print_files(args, reduced.files(), note)


def run_ccdproc(args: argparse.Namespace) -> int:
    if not (args.zero or args.dark or args.flat):
        raise _common.UsageError("give at least one of --zero, --dark or --flat")
    zero = _common.open_image(args.zero) if args.zero else None
    dark = _common.open_image(args.dark) if args.dark else None
    flat = _common.open_image(args.flat) if args.flat else None
    exposure = None if args.exposure.lower() == "none" else args.exposure
    images = _common.load(args)
    return _common.write_images(args, images, lambda images, save_to: images.ccdproc(
        zero, dark, flat, exposure=exposure, force=args.force, save_to=save_to))


def run_fix_sky(args: argparse.Namespace) -> int:
    from myraflib.utils import Fixer

    level = {} if args.zero is None else {"zero": Fixer.sky_level(args.zero)}
    return _common.write_images(args, _common.load(args), lambda images, save_to: images.fix_sky(
        **level, save_to=save_to))


def run_combine(args: argparse.Namespace) -> int:
    from myraflib.utils import Fixer

    options = {name: getattr(args, name) for name in COMBINE_OPTIONS if getattr(args, name) is not None}
    if args.zero is not None:
        options["zero"] = Fixer.sky_level(args.zero)
    if args.minreplace is not None:
        if args.kind != "flat":
            raise _common.UsageError("--minreplace is for --kind flat only")
        options["minreplace"] = args.minreplace
    images = _common.load(args)
    output = Path(args.output).expanduser()
    combine = images.combine if args.kind == "plain" else getattr(images, f"{args.kind}_combine")
    combine(output, overwrite=args.overwrite, **options)
    return _common.print_files(args, [output], f"wrote {next(iter(_common.summary(args)), output)}")
