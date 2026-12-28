"""Making FITS files from other files (``from-image``, ``from-video``, ``from-cube``, ``from-adv``), and ``convert``."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myraflib.choices import FILE_KINDS, MOVIE_KINDS, PICTURE_KINDS


def register(subparsers: Any) -> None:
    """Add ``from-image``, ``from-video``, ``from-cube``, ``from-adv`` and ``convert``."""
    parser = _common.add_command(subparsers, "from-image", run_from_image,
                                 "Turn pictures (PNG, JPEG, TIFF...) into grey FITS images.",
                                 covers=("from_image", "from_images"))
    _common.add_files(parser, help="picture files: paths or patterns")
    _common.add_output(parser, required=True)
    _common.add_examples(parser, 'myraf from-image "pictures/*.png" -o fits')

    parser = _common.add_command(subparsers, "from-video", run_from_video,
                                 "Turn every frame of a video into a grey FITS image, with frame times.",
                                 covers=("from_video",))
    parser.add_argument("file", help="the video file")
    _common.add_run(parser)
    parser.add_argument("--start-time", metavar="TIME",
                        help="the first frame's time, an ISO date or a JD (default: the date stored in the video, "
                             "else the file's modification time)")
    _common.add_output(parser, required=True)
    _common.add_examples(parser, "myraf from-video night.mp4 --start-time 2026-07-15T21:30:00 -o frames")

    parser = _common.add_command(subparsers, "from-cube", run_from_cube,
                                 "Split a FITS cube into one image per plane, each with its own time or wavelength.",
                                 covers=("from_cube",))
    parser.add_argument("file", help="the FITS cube")
    _common.add_run(parser)
    parser.add_argument("--hdu", help="the extension holding the cube, a number or a name (default: the first cube)")
    parser.add_argument("--step", type=float, metavar="SECONDS",
                        help="the time from one plane to the next (default: what the header says)")
    parser.add_argument("--start-time", metavar="TIME",
                        help="the first plane's time, an ISO date or a JD (default: what the header says)")
    _common.add_output(parser, required=True)
    _common.add_examples(
        parser,
        "myraf from-cube cube.fits -o planes",
        "myraf from-cube cube.fits --step 0.5 --start-time 2026-07-15T21:30:00 -o timed",
    )

    parser = _common.add_command(subparsers, "from-adv", run_from_adv,
                                 "Turn every frame of an ADV file (Astronomical Digital Video) into a FITS image.",
                                 covers=("from_adv",))
    parser.add_argument("file", help="the ADV file")
    _common.add_run(parser)
    parser.add_argument("--calibration", action="store_true",
                        help="the frames that the file has for the calibration, instead of the main ones")
    _common.add_output(parser, required=True)
    _common.add_examples(parser, "myraf from-adv night.adv -o frames")

    parser = _common.add_command(subparsers, "convert", run_convert,
                                 "Write images as pictures, a video, one FITS file, a cube or ADV.",
                                 covers=("save",))
    _common.add_files(parser)
    parser.add_argument("--to", required=True, choices=tuple(FILE_KINDS),
                        help="png, jpg, tiff: a picture of each image, pixel by pixel; mp4, gif: a video; single: one "
                             "FITS file for each image; multi: one FITS file with all images; cube: a FITS cube; adv: "
                             "Astronomical Digital Video")
    parser.add_argument("--output", required=True, metavar="PATH",
                        help="the file to write; for --to single and pictures the folder for the files, or for one "
                             "image the picture itself")
    parser.add_argument("--overwrite", action="store_true", help="replace files that exist")
    parser.add_argument("--limits", nargs=2, type=float, metavar=("LOW", "HIGH"),
                        help="the values that are black and white in a video or picture (default: IRAF's zscale of "
                             "the first image of a video, or of each picture)")
    parser.add_argument("--fps", type=float, metavar="N", help="frames per second of mp4 and gif (default: 10)")
    _common.add_files_format(parser)
    _common.add_examples(
        parser,
        "myraf convert image.fits --to png --output image.png",
        'myraf convert "reduced/*.fits" --to mp4 --fps 5 --output night.mp4',
    )


def run_from_image(args: argparse.Namespace) -> int:
    import glob
    from pathlib import Path

    from myraflib.fitsarray import FitsArray

    paths = [Path(path) for pattern in args.file
             for path in sorted(glob.glob(str(Path(pattern).expanduser()), recursive=True)) if Path(path).is_file()]
    if not paths:
        raise FileNotFoundError(f"no file matches {' '.join(args.file)!r}")
    saved = FitsArray.from_images(paths, progress=_common.progress(args), workers=args.workers,
                                  save_to=args.output_dir, overwrite=args.overwrite)
    return _common.print_files(args, saved.files(), f"wrote {len(saved)} image(s) to {args.output_dir}")


def run_from_video(args: argparse.Namespace) -> int:
    from myraflib.fitsarray import FitsArray
    from myraflib.utils import Fixer

    start = None if args.start_time is None else Fixer.text_value(args.start_time)
    saved = FitsArray.from_video(args.file, start_time=start, progress=_common.progress(args), workers=args.workers,
                                 save_to=args.output_dir, overwrite=args.overwrite)
    return _common.print_files(args, saved.files(), f"wrote {len(saved)} frame(s) to {args.output_dir}")


def run_from_cube(args: argparse.Namespace) -> int:
    from myraflib.fitsarray import FitsArray
    from myraflib.utils import Fixer

    hdu = None if args.hdu is None else Fixer.text_value(args.hdu)
    start = None if args.start_time is None else Fixer.text_value(args.start_time)
    saved = FitsArray.from_cube(args.file, hdu=hdu, step=args.step, start_time=start,
                                progress=_common.progress(args), workers=args.workers, save_to=args.output_dir,
                                overwrite=args.overwrite)
    return _common.print_files(args, saved.files(), f"wrote {len(saved)} plane(s) to {args.output_dir}")


def run_from_adv(args: argparse.Namespace) -> int:
    from myraflib.fitsarray import FitsArray

    saved = FitsArray.from_adv(args.file, calibration=args.calibration, progress=_common.progress(args),
                               workers=args.workers, save_to=args.output_dir, overwrite=args.overwrite)
    return _common.print_files(args, saved.files(), f"wrote {len(saved)} frame(s) to {args.output_dir}")


def run_convert(args: argparse.Namespace) -> int:
    from pathlib import Path

    options: dict[str, Any] = {}
    for name, kinds in (("limits", (*MOVIE_KINDS, *PICTURE_KINDS)), ("fps", MOVIE_KINDS)):
        if (value := getattr(args, name)) is not None:
            if args.to not in kinds:
                raise _common.UsageError(f"--{name} is only for --to {', '.join(kinds)}")
            options[name] = tuple(value) if name == "limits" else value
    images = _common.load(args)
    written = images.save(Path(args.output).expanduser(), overwrite=args.overwrite, save_as=args.to, **options)
    files: list[Path | None]
    if isinstance(written, Path):
        files = [written]  # it may have got its ending only now
    else:
        files = list(written) if isinstance(written, list) else written.files()
    in_folder = args.to == "single" or args.to in PICTURE_KINDS and Path(args.output).expanduser().is_dir()
    return _common.print_files(
        args, files, f"wrote {len(images)} image(s) to {args.output if in_folder else files[0]}")
