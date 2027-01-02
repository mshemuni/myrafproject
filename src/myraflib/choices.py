"""What the options of the operations can be, and their defaults.

A program that lets its user choose, as the command line and the window do, reads the choices from
here, and so does the library itself when it checks what it was given:

>>> from myraflib import choices
>>> choices.BIN_METHODS
('average', 'sum')

Each list has a type with the same values, which stands in the signatures of the methods. So an editor
offers the values, and a type checker finds a wrong one.

It imports neither numpy nor astropy until :func:`simbad_servers` is called, so it costs no time.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any, Literal, TypedDict, get_args

import myraflib

# ----- arithmetic ------------------------------------------------------------------

#: One of :data:`OPERATORS`.
Operator = Literal["+", "-", "*", "/", "**"]
#: The operators between images, or an image and a number; also those of ``myraf arith``.
OPERATORS: tuple[Operator, ...] = get_args(Operator)

# ----- geometry --------------------------------------------------------------------

#: One of :data:`INTERPOLANTS`.
Interpolant = Literal["nearest", "linear", "poly3", "poly5", "spline3", "sinc", "lsinc", "drizzle"]
#: How ``shift``, ``rotate`` and ``align`` find a value between pixels (``interpolant``), named as in IRAF.
INTERPOLANTS: tuple[Interpolant, ...] = get_args(Interpolant)
#: Those of :data:`INTERPOLANTS` that do not need ``match_iraf=True``.
FAST_INTERPOLANTS: tuple[Interpolant, ...] = ("nearest", "linear", "spline3")
#: One of :data:`BOUNDARIES`.
Boundary = Literal["nearest", "constant", "reflect", "wrap"]
#: What ``shift``, ``rotate`` and ``align`` take for the pixels outside the image (``boundary``), named as in IRAF.
BOUNDARIES: tuple[Boundary, ...] = get_args(Boundary)
#: One of :data:`BIN_METHODS`.
BinMethod = Literal["average", "sum"]
#: The methods of ``bin``.
BIN_METHODS: tuple[BinMethod, ...] = get_args(BinMethod)
#: One of :data:`ALIGN_METHODS`.
AlignMethod = Literal["stars", "wcs"]
#: The methods of ``align``.
ALIGN_METHODS: tuple[AlignMethod, ...] = get_args(AlignMethod)

# ----- calibration -----------------------------------------------------------------

#: One of :data:`COMBINE_METHODS`.
CombineMethod = Literal["average", "median", "sum"]
#: How ``combine`` puts the values of a pixel together (``method``).
COMBINE_METHODS: tuple[CombineMethod, ...] = get_args(CombineMethod)
#: One of :data:`REJECTIONS`.
Rejection = Literal["none", "minmax", "avsigclip", "sigclip"]
#: How ``combine`` leaves out values (``reject``).
REJECTIONS: tuple[Rejection, ...] = get_args(Rejection)
#: One of :data:`STATISTICS`.
Statistic = Literal["mean", "median", "mode"]
#: What ``combine`` and ``fix_sky`` can measure on the pixels of an image, to bring images to one level.
STATISTICS: tuple[Statistic, ...] = get_args(Statistic)
#: The level that the sky of images gets (``zero``): one of :data:`STATISTICS` for the mean of what is measured of each
#: image; a ``float`` for the level itself; an ``int`` for that of one of the images, by its place from 0; a file or a
#: ``Fits`` for that of this image; or ``None``, which leaves the sky as it is. The three words are never files: one
#: that is called just ``mean`` is ``"./mean"`` or ``Path("mean")``.
type SkyLevel = Statistic | float | str | Path | myraflib.Fits | None
#: Where ``reduce`` gets the masters of one kind from (``zero``, ``dark`` and ``flat``): ``"auto"`` makes them from the
#: images. Or give those that you have: a file, a pattern or a ``Fits``, or several of these as a list or a
#: ``FitsArray``. ``None`` leaves out this correction. The word is never a file: one that is called just ``auto`` is
#: ``"./auto"`` or ``Path("auto")``.
type Masters = Literal["auto"] | str | Path | myraflib.Fits | Iterable[str | Path | myraflib.Fits] | None
#: One of :data:`SCALINGS`.
Scaling = Literal["none", "mode", "median", "mean", "exposure"]
#: What ``combine`` can scale the images with (``scale``).
SCALINGS: tuple[Scaling, ...] = get_args(Scaling)

# Every option of combine with IRAF's default (imcombine), then with those of zerocombine, darkcombine and flatcombine;
# checked against IRAF's parameter files in phase 0. Only the scale of flats and the zero of combine are not IRAF's
# (questions 109 and 121 of the plan).
# The rest reads them from here. Where they must be written out, in the signatures and in the settings, which have v3's
# names and numbers, tests compare them with these.

#: Every option of ``combine`` with its default, which is that of IRAF's ``imcombine``. Only ``zero`` is not: IRAF
#: leaves the sky of the images as it is.
COMBINE_OPTIONS: dict[str, Any] = {
    "method": "average", "reject": "none", "scale": "none", "zero": "mean", "nlow": 1, "nhigh": 1, "nkeep": 1,
    "lsigma": 3.0, "hsigma": 3.0, "blank": 0.0, "exposure": "EXPTIME"}
#: The same for ``combine`` (``plain``), ``zero_combine``, ``dark_combine`` and ``flat_combine``, as in IRAF.
#: Zeros and darks lose the highest value of each pixel, and darks are scaled with the exposure. Flats are
#: scaled with their median, lose values by ``avsigclip``, and have 1 where no value is left. Only that median is
#: not as in IRAF, which takes the ``mode``: it can be several percent off where the corners of a flat are darker.
#: These three have no sky that would need one level, so their ``zero`` is ``None``.
COMBINE_PRESETS: dict[str, dict[str, Any]] = {
    "plain": COMBINE_OPTIONS,
    "zero": {**COMBINE_OPTIONS, "zero": None, "reject": "minmax", "nlow": 0, "nhigh": 1},
    "dark": {**COMBINE_OPTIONS, "zero": None, "reject": "minmax", "nlow": 0, "nhigh": 1, "scale": "exposure"},
    "flat": {**COMBINE_OPTIONS, "zero": None, "reject": "avsigclip", "scale": "median", "blank": 1.0},
}


class CombineOptions(TypedDict, total=False):
    """The options that ``zero_combine``, ``dark_combine`` and ``flat_combine`` take: those of ``combine``."""

    method: CombineMethod
    reject: Rejection
    scale: Scaling
    zero: SkyLevel
    nlow: int
    nhigh: int
    nkeep: int
    lsigma: float
    hsigma: float
    blank: float
    exposure: str


#: ``flat_combine`` raises the pixels of a flat below this to it (``minreplace``), as IRAF's ``ccdproc``.
MINREPLACE = 1.0
#: One of :data:`CLEAN_TYPES`.
CleanType = Literal["median", "medmask", "meanmask", "idw"]
#: How ``cosmic_clean`` fills the pixels it found (``cleantype``).
CLEAN_TYPES: tuple[CleanType, ...] = get_args(CleanType)
#: One of :data:`FS_MODES`.
FsMode = Literal["median", "convolve"]
#: How ``cosmic_clean`` makes its image of the stars (``fsmode``).
FS_MODES: tuple[FsMode, ...] = get_args(FsMode)
#: One of :data:`PSF_MODELS`.
PsfModel = Literal["gauss", "gaussx", "gaussy", "moffat"]
#: The star shapes that ``cosmic_clean`` knows (``psfmodel``).
PSF_MODELS: tuple[PsfModel, ...] = get_args(PsfModel)

# ----- photometry, astrometry and times ----------------------------------------------

#: One of :data:`CENTER_ALGORITHMS`.
CenterAlgorithm = Literal["none", "centroid"]
#: How ``photometry`` finds the centre of a star (``calgorithm``).
CENTER_ALGORITHMS: tuple[CenterAlgorithm, ...] = get_args(CenterAlgorithm)
#: One of :data:`SKY_ALGORITHMS`.
SkyAlgorithm = Literal["mode", "median", "mean", "centroid"]
#: How ``photometry`` finds the sky around a star (``salgorithm``).
SKY_ALGORITHMS: tuple[SkyAlgorithm, ...] = get_args(SkyAlgorithm)
#: What ``photometry`` measures with.
BACKENDS = ("photutils",)
#: ``solve_field`` sends the positions of the stars, but the image when it finds fewer of them than this.
MIN_SOURCES = 10
#: One of :data:`AIRMASS_TYPES`.
AirmassType = Literal["effective", "beginning", "middle", "end"]
#: Which airmass of an exposure ``timing`` gives (``airmass``).
AIRMASS_TYPES: tuple[AirmassType, ...] = get_args(AirmassType)
#: The header keywords that ``shift_time`` (``time``) and ``set_timing`` write.
TIMING_KEYS = {"time": "MY-DATE", "jd": "MY-JD", "hjd": "MY-HJD", "bjd": "MY-BJD", "airmass": "MY-ARMSS"}
#: Those that ``set_timing`` writes with ``iraf_keys=True``: of IRAF's ``setjd`` and ``setairmass``, which have no BJD.
IRAF_TIMING_KEYS = {"jd": "JD", "hjd": "HJD", "bjd": "MY-BJD", "airmass": "AIRMASS"}


def simbad_servers() -> list[str]:
    """Return the names of the Simbad servers that ``map_to_sky`` can ask.

    It is astroquery's list, which starts with CDS's own.
    """
    from astroquery.simbad import conf

    return list(conf.servers_list)


# ----- files -----------------------------------------------------------------------

#: The endings of FITS files.
FITS_ENDINGS = (".fits", ".fit", ".fts")
#: The endings of packed files, after one of :data:`FITS_ENDINGS` or alone.
PACKED_ENDINGS = (".gz", ".bz2", ".fz")
#: One of :data:`FILE_KINDS`.
FileKind = Literal["single", "multi", "cube", "mp4", "gif", "adv", "png", "jpg", "tiff"]
#: The kinds of files that ``save`` can write (``save_as``), with the usual ending of each.
FILE_KINDS: dict[FileKind, str] = {
    "single": ".fits", "multi": ".fits", "cube": ".fits", "mp4": ".mp4", "gif": ".gif", "adv": ".adv",
    "png": ".png", "jpg": ".jpg", "tiff": ".tiff"}
#: Those of :data:`FILE_KINDS` that are FITS files.
FITS_KINDS: tuple[FileKind, ...] = ("single", "multi", "cube")
#: Those of :data:`FILE_KINDS` that are videos, with grey levels (``limits``) and a speed (``fps``).
MOVIE_KINDS: tuple[FileKind, ...] = ("mp4", "gif")
#: One of :data:`PICTURE_KINDS`.
PictureKind = Literal["png", "jpg", "tiff"]
#: Those of :data:`FILE_KINDS` that are pictures, one for each image, with grey levels (``limits``).
PICTURE_KINDS: tuple[PictureKind, ...] = get_args(PictureKind)

# ----- result tables ---------------------------------------------------------------

#: One of :data:`TABLE_FORMATS`.
TableFormat = Literal["table", "csv", "json", "compact"]
#: The formats in which :func:`myraflib.tables.table_text` gives a table, and ``--format`` of the commands.
TABLE_FORMATS: tuple[TableFormat, ...] = get_args(TableFormat)
#: The kinds of files that :func:`myraflib.tables.write_table` writes, by their ending, as astropy calls them.
TABLE_FILES = {".ecsv": "ascii.ecsv", ".csv": "ascii.csv", ".fits": "fits", ".vot": "votable"}
#: The columns that ``info`` has with ``stars=True`` only, as the pixels are read for them.
STAR_COLUMNS = ("sky", "noise", "fwhm", "stars", "saturated")
#: The columns of the result tables of ``FitsArray``, by the method that makes them: ``TABLE_COLUMNS["extract"]``. The
#: names are those of :func:`myraflib.tables.plain_table`, which are printed. ``photometry`` adds ``KEY_hea`` for each
#: keyword of ``headers``, and has those of :func:`wide_columns` with ``wide=True``; ``light_curve`` has those of
#: :func:`light_curve_columns`, here with one comparison star; ``info`` has :data:`STAR_COLUMNS` with ``stars=True``;
#: ``timing`` stands for :func:`myraflib.tables.timing_table`.
TABLE_COLUMNS = {
    "background_level": ("image", "background", "rms"),
    "daofind": ("image", "id", "x_centroid", "y_centroid", "sharpness", "roundness1", "roundness2", "n_pixels", "peak",
                "flux", "mag", "daofind_mag"),
    "extract": ("image", "label", "x_centroid", "y_centroid", "sky_centroid_ra", "sky_centroid_dec", "bbox_xmin",
                "bbox_xmax", "bbox_ymin", "bbox_ymax", "area", "semimajor_axis", "semiminor_axis", "orientation",
                "eccentricity", "min_value", "max_value", "segment_flux", "segment_flux_err", "kron_flux",
                "kron_flux_err", "flags"),
    "header": ("image", "key", "value", "comment"),
    "history": ("image", "history"),
    "hselect": ("image", "key", "value", "comment"),
    "imstat": ("image", "npix", "mean", "stddev", "min", "max"),
    "info": ("image", "size", "type", "unit", "kind", "object", "filter", "exposure", "gain", "date", "keywords", "ra",
             "dec", "scale", "field", "corrected", "combined", "planes", "in_file", *STAR_COLUMNS),
    "light_curve": ("image", "aperture", "bjd", "airmass", "dmag", "dmag_err", "flux_star", "flux_error_star",
                    "mag_star", "mag_err_star", "flux_comparison1", "flux_error_comparison1", "mag_comparison1",
                    "mag_err_comparison1", "flag"),
    "map_to_sky": ("image", "name", "x", "y", "ra", "dec"),
    "photometry": ("order", "image", "datetime", "method", "id", "x", "y", "x_centroid", "y_centroid", "ra", "dec",
                   "aperture", "flux", "flux_error", "sky", "sky_std", "nsky", "area", "cier", "sier", "pier", "flag",
                   "snr", "fwhm_gauss", "fwhm_moment", "fwhm_radial", "mag", "mag_err"),
    "pixels_to_skys": ("image", "x", "y", "ra", "dec"),
    "skys_to_pixels": ("image", "x", "y", "ra", "dec"),
    "timing": ("image", "MY-JD", "MY-HJD", "MY-BJD", "MY-ARMSS", "altitude"),
    "value": ("image", "x", "y", "value"),
}
#: What ``light_curve`` has of each star, in columns with its name: ``mag_star``, ``mag_comparison1``.
LIGHT_CURVE_VALUES = ("flux", "flux_error", "mag", "mag_err")
#: The columns of ``photometry`` that depend on the aperture.
APERTURE_COLUMNS = ("flux", "flux_error", "area", "pier", "flag", "snr", "mag", "mag_err")


def aperture_column(name: str, radius: float) -> str:
    """Return what ``photometry`` calls one of :data:`APERTURE_COLUMNS` with ``wide=True``.

    >>> from myraflib.choices import aperture_column
    >>> aperture_column("mag", 3.0), aperture_column("mag_err", 5.5)
    ('mag_3', 'mag_err_5.5')
    """
    return f"{name}_{radius:.10g}"  # 2.3, and not 2.3000000000000003


def wide_columns(apertures: Iterable[float]) -> tuple[str, ...]:
    """Return the columns of ``photometry`` with ``wide=True``: first those of the star, then those of each aperture.

    >>> from myraflib.choices import wide_columns
    >>> [name for name in wide_columns([3, 5]) if name.startswith("mag")]
    ['mag_3', 'mag_err_3', 'mag_5', 'mag_err_5']
    """
    star = [name for name in TABLE_COLUMNS["photometry"] if name not in ("aperture", *APERTURE_COLUMNS)]
    return *star, *dict.fromkeys(aperture_column(name, radius) for radius in apertures for name in APERTURE_COLUMNS)


def light_curve_stars(comparisons: int = 1, check: bool = False) -> tuple[str, ...]:
    """Return what the columns of ``light_curve`` call its stars, with so many comparison stars.

    >>> from myraflib.choices import light_curve_stars
    >>> light_curve_stars(2, check=True)
    ('star', 'comparison1', 'comparison2', 'check')
    """
    return "star", *(f"comparison{number}" for number in range(1, comparisons + 1)), *(["check"] if check else [])


def light_curve_columns(comparisons: int = 1, check: bool = False) -> tuple[str, ...]:
    """Return the columns of ``light_curve`` with so many comparison stars, and with or without a check star.

    >>> from myraflib.choices import light_curve_columns
    >>> [name for name in light_curve_columns(check=True) if name.startswith("dmag")]
    ['dmag', 'dmag_err', 'dmag_check', 'dmag_err_check']
    """
    stars = [f"{name}_{star}" for star in light_curve_stars(comparisons, check) for name in LIGHT_CURVE_VALUES]
    checked = ("dmag_check", "dmag_err_check") if check else ()
    return "image", "aperture", "bjd", "airmass", "dmag", "dmag_err", *checked, *stars, "flag"
