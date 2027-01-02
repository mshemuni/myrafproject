"""A night in one step: what each image is, which masters it gets, and what is left out.

``FitsArray.reduce`` makes the masters and corrects the objects with the operations that are there. Who gets what is
decided here, from the headers alone, before anything is written:

- :class:`Frame`: what the header of an image says, as far as its corrections need it;
- :class:`Master`: a zero, dark or flat that is made from some of the images, or that was given;
- :class:`Night`: the masters that each image gets, or why it is left out.

IRAF's ``ccdproc`` finds its calibration images in the same way. But it takes the first zero and the first dark that it
sees, whatever their size and exposure, and stops when one is missing.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import combinations
from pathlib import Path
from typing import Any, Literal, NamedTuple

from astropy.io import fits

from myraflib import _calibration, _info, _storage
from myraflib.errors import Advice, ArgumentError, MYRafError
from myraflib.fits import Fits

STEPS = ("zero", "dark", "flat")  # the corrections, in their order, and the kinds of the images for them
KINDS = (*STEPS, "object")
EXPOSURES = (*_calibration.EXPOSURE_KEYS, "EXPOSURE")  # some cameras write only the last one

# What headers say: IRAF's own words, those of its observatories (noao/imred/ccdred/ccddb), and of the usual cameras.
# A word may be part of another one, as in SKYFLAT, FlatField or MasterDark; but twilight is no light.
WORDS = {
    "zero": re.compile(r"\w*(zero|bias)\w*|offsets?"),
    "dark": re.compile(r"\w*dark\w*"),
    "flat": re.compile(r"\w*flat\w*"),
    "object": re.compile(r"(object|light|science|target|standard|focus)s?|sci|expose"),
}

SAME = 0.01  # exposures that differ by less are the same: some cameras write what they measured
MOST = 2.0  # a dark is not multiplied by more, as its noise is multiplied, too
NAMED = 3  # so many images are named in a line


def kind_of(text: str) -> str:
    """Return which of :data:`KINDS` an image is by what its header says, or nothing when that is not clear.

    >>> [kind_of(text) for text in ("Bias Frame", "SKYFLAT", "Light", "DarkFlat", "dark sky flat", "comp")]
    ['zero', 'flat', 'object', 'dark', 'flat', '']
    """
    words = re.findall(r"[^\W\d_]+", text.lower())
    found = {kind for kind, known in WORDS.items() if any(known.fullmatch(word) for word in words)}
    if found == {"dark", "flat"}:  # a dark for the flats, with their exposure, or a flat of the dark sky
        return "flat" if "sky" in text.lower() else "dark"
    return found.pop() if len(found) == 1 else ""


class Setup(NamedTuple):
    """How an image was read out: only a master with the same can correct it. What is empty is not known."""

    size: str = ""  # 2048x1024, the columns first
    binning: str = ""  # bin2x2
    unit: str = ""
    place: str = ""  # hdu2, in a file that is more than one image, such as one for each chip

    def fits(self, other: Setup) -> bool:
        """Return whether the two are alike in all that is known of both."""
        return all(mine == its for mine, its in zip(self, other, strict=True) if mine and its)

    def apart(self, others: Iterable[Setup]) -> list[str]:
        """Return the words that tell this one from some of the ``others``."""
        return [mine for mine, *rest in zip(self, *others, strict=True)
                if mine and any(its and its != mine for its in rest)]


class Frame(NamedTuple):
    """What the header of an image says, as far as its corrections need it."""

    name: str = ""
    kind: str = ""  # one of KINDS
    filter: str = ""
    setup: Setup = Setup()
    exposures: Mapping[str, float] = {}  # by keyword
    corrected: tuple[str, ...] = ()  # the steps that were done before
    combined: bool = False
    problem: str = ""  # why it cannot be used, whatever masters there are


def read(image: Fits) -> Frame:
    """Return what the header of ``image`` says, or why it cannot be used."""
    name = Path(image.label).name
    try:
        image._check_complete()
        header, shape, unit = image._outline()
    except MYRafError as exc:
        return Frame(name, problem=str(exc.args[0]).removeprefix(f"{image.path}: "))
    place = None if image.path is None else image._place()
    key, said = _info.fact(header, "kind")
    kind = kind_of(said or "")
    problem = "" if kind else (f"{key} is {said!r}, which is no zero, dark, flat or object" if key
                               else "its header has no IMAGETYP")
    exposures = {key: _storage.header_number(header, key, math.nan) for key in EXPOSURES}
    return Frame(
        name, kind, _info.fact(header, "filter")[1] or "",
        Setup(f"{shape[1]}x{shape[0]}", _binning(header), str(unit), "" if place is None else f"hdu{place}"),
        {key: value for key, value in exposures.items() if math.isfinite(value)},
        tuple(step for step, done in _info.CORRECTIONS.items() if done in header),
        _storage.header_number(header, "NCOMBINE", 1) > 1, problem)


def _binning(header: fits.Header) -> str:
    """Return how many pixels were read out as one, as ``bin2x2``, or nothing when the header does not say it."""
    across, up = (_storage.header_number(header, key, math.nan) for key in ("XBINNING", "YBINNING"))
    return f"bin{across:g}x{up:g}" if math.isfinite(across) and math.isfinite(up) else ""


@dataclass(eq=False)  # each is one of its own
class Master:
    """A master of a night, and what it is good for."""

    kind: str
    setup: Setup
    filter: str
    exposures: Mapping[str, float]
    has_zero: bool  # the zero level is still in it, which matters for a dark
    places: Sequence[int] = ()  # of the images that it is made from; none of one that was given
    file: str = ""  # the name of a new one
    image: Fits | None = None  # there when it was given or made

    @cached_property
    def ready(self) -> Fits:
        """The master as a batch takes it: a flat is prepared once, and not again for every image."""
        assert self.image is not None
        return self.image._flat_for_batch() if self.kind == "flat" else self.image

    def key(self, exposures: Mapping[str, float]) -> str:
        """Return the keyword that scales this dark to an image, or nothing when they have none in common."""
        return next((key for key in EXPOSURES if key in self.exposures and key in exposures), "")

    def factor(self, exposures: Mapping[str, float]) -> float:
        """Return what this dark is multiplied by for an image; 1 without a keyword, as in ``ccdproc``."""
        if not (key := self.key(exposures)):
            return 1.0
        mine, its = self.exposures[key], exposures[key]
        return its / mine if mine else math.inf if its else 1.0

    def same(self, exposures: Mapping[str, float]) -> bool:
        """Return whether this dark has the exposure of an image."""
        return abs(self.factor(exposures) - 1) <= SAME


type Given = Mapping[str, Sequence[Fits] | Literal["auto"] | None]
"""For each of :data:`STEPS`: the masters that one has, ``"auto"`` to make them, or ``None`` for no correction."""


class Night:
    """Which masters the images of a night get, and which ones are left out."""

    def __init__(self, frames: Sequence[Frame], given: Given) -> None:
        self.frames = frames
        self.wanted = [step for step in STEPS if given[step] is not None]
        self.left_out = {place: frame.problem for place, frame in enumerate(frames) if frame.problem}  # why
        self.without_dark: dict[int, str] = {}  # why there is none for an image that gets its other masters
        self.gets: dict[int, dict[str, Master]] = {}  # the masters of each image that can be used
        self.masters: dict[str, list[Master]] = {}
        for kind in KINDS:
            masters = given.get(kind, "auto")  # objects are always looked at
            if masters is None or not isinstance(masters, str):
                self.masters[kind] = self._given(kind, masters or ())
            else:
                places = [place for place, frame in enumerate(frames)
                          if frame.kind == kind and self._find_masters(place)]
                self.masters[kind] = self._from_images(kind, places) if kind != "object" else []
        self.objects = [place for place in self.gets if frames[place].kind == "object"]
        self.new, self.used = self._needed()
        self._name_files()

    # ----- the masters there are ------------------------------------------------------------

    def _given(self, kind: str, images: Iterable[Fits]) -> list[Master]:
        """Return the masters that were given; two for the same images are refused."""
        masters = []
        for image in images:
            frame = read(image)
            if not frame.setup.size:
                raise ArgumentError(f"{image.label}: {frame.problem}")
            masters.append(Master(kind, self._setup(kind, frame), frame.filter if kind == "flat" else "",
                                  frame.exposures, self._has_zero(frame), image=image))
        for (one, image), (other, second) in combinations(zip(masters, images, strict=True), 2):
            if (one.setup, one.filter) == (other.setup, other.filter) and (kind != "dark" or one.same(other.exposures)):
                raise ArgumentError(f"{image.label} and {second.label} are for the same images: give only one {kind}")
        return masters

    def _from_images(self, kind: str, places: Sequence[int]) -> list[Master]:
        """Return the masters that images of this ``kind`` give."""
        groups: dict[tuple[Setup, str, bool], list[int]] = {}
        for place in places:
            frame = self.frames[place]
            groups.setdefault((frame.setup, frame.filter if kind == "flat" else "", self._has_zero(frame)),
                              []).append(place)
        return [Master(kind, self._setup(kind, self.frames[same[0]]), band, self._exposures(same), has_zero, same)
                for (_, band, has_zero), group in groups.items()
                for same in (self._by_exposure(group) if kind == "dark" else [group])]

    @staticmethod
    def _setup(kind: str, frame: Frame) -> Setup:
        """Return what images have to be like for a master: a flat has no unit, as it is divided by its mean."""
        return frame.setup._replace(unit="") if kind == "flat" else frame.setup

    def _has_zero(self, frame: Frame) -> bool:
        return "zero" not in self.wanted and "zero" not in frame.corrected

    def _by_exposure(self, places: Sequence[int]) -> list[list[int]]:
        """Return darks in groups with the same exposure, the shortest first."""
        exposure = {place: next(iter(self.frames[place].exposures.values()), 0.0) for place in places}
        groups: list[list[int]] = []
        for place in sorted(places, key=exposure.__getitem__):
            if groups and exposure[place] <= exposure[groups[-1][0]] * (1 + SAME):
                groups[-1].append(place)
            else:
                groups.append([place])
        return [sorted(group) for group in groups]

    def _exposures(self, places: Sequence[int]) -> dict[str, float]:
        """Return the mean exposure of some images by each keyword that all of them have: their master has it, too."""
        found = [self.frames[place].exposures for place in places]
        return {key: sum(one[key] for one in found) / len(found) for key in EXPOSURES
                if all(key in one for one in found)}

    # ----- who gets what --------------------------------------------------------------------

    def _find_masters(self, place: int) -> bool:
        """Find the masters of an image for the corrections before its own, and return whether it can be used."""
        frame, gets, why = self.frames[place], dict[str, Master](), ""
        if done := [_info.CORRECTIONS[step] for step in frame.corrected if step in self.wanted]:
            why = f"it was corrected before ({', '.join(done)})"
        elif frame.combined and frame.kind != "object":
            why = f"it is a master {frame.kind} already"
        for step in STEPS[:KINDS.index(frame.kind)]:
            if step in self.wanted and not why:
                master, missing = self._choose(step, frame)
                if master is not None:
                    gets[step] = master
                elif step != "dark":
                    why = missing
                elif self.masters["dark"]:  # without any, all images go without one
                    self.without_dark[place] = missing
        if not why and frame.kind == "object" and not gets:
            why = "there is no master for it"
        if why:
            self.left_out[place] = why
        else:
            self.gets[place] = gets
        return not why

    def _choose(self, step: str, frame: Frame) -> tuple[Master | None, str]:
        """Return the master for an image, or why there is none. One that says all that the image says comes first."""
        fitting = [master for master in self.masters[step] if master.setup.fits(frame.setup)]
        if step == "flat":  # one that was given without a filter fits all
            fitting = ([master for master in fitting if master.filter == frame.filter]
                       or [master for master in fitting if not master.filter and not master.places])
        if not fitting:
            return None, self._missing(step, frame)
        fitting.sort(key=lambda master: master.setup != frame.setup)
        return self._choose_dark(fitting, frame) if step == "dark" else (fitting[0], "")

    @staticmethod
    def _choose_dark(darks: Sequence[Master], frame: Frame) -> tuple[Master | None, str]:
        """Return the dark with the exposure of an image, or else the longest one, unless that is too short."""
        same = [dark for dark in darks if dark.same(frame.exposures)]
        dark = same[0] if same else min(darks, key=lambda dark: dark.factor(frame.exposures))
        if dark.has_zero and "zero" in frame.corrected:
            return None, "the zero level is still in the darks, and was taken off here"
        if dark.has_zero and not same:
            return None, "the zero level is still in the darks, so they cannot be scaled"
        if (factor := dark.factor(frame.exposures)) > MOST:
            return None, f"the longest one would be multiplied by {factor:.3g}, and its noise, too"
        return dark, ""

    def _missing(self, step: str, frame: Frame) -> str:
        """Return in words that there is no master for an image, and of which size if there is one of another."""
        text, others = f"there is no {step}", self.masters[step]
        if step == "flat" and any(master.filter != frame.filter for master in others):
            text += f" for the filter {frame.filter}" if frame.filter else " for images without a filter in the header"
            others = [master for master in others if master.filter == frame.filter]
        size = " ".join(frame.setup.apart(master.setup for master in others))
        return f"{text} of {size}" if size else text

    def _needed(self) -> tuple[list[Master], set[int]]:
        """Return the masters to make, in their order, and the images that are used for anything."""
        new: list[Master] = []
        used = set(self.objects)
        for kind in reversed(STEPS):
            needed = {id(self.gets[place][kind]) for place in used if kind in self.gets[place]}
            made = [master for master in self.masters[kind] if id(master) in needed and master.places]
            new = made + new
            used.update(place for master in made for place in master.places)
        return new, used

    def _name_files(self) -> None:
        """Give the new masters the names of their files: what each is, and as much as tells it from the others."""
        setups, taken = {master.setup for master in self.new}, set[str]()
        for master in self.new:
            what = {"dark": seconds(master.exposures), "flat": master.filter}.get(master.kind, "")
            words = [master.kind, what, *master.setup.apart(setups)]
            stem = name = "-".join(filter(None, (re.sub(r"[^\w.+-]+", "_", word).strip("_.") for word in words)))
            number = 1
            while name.casefold() in taken:  # r and R are the same name on some systems
                number += 1
                name = f"{stem}-{number}"
            taken.add(name.casefold())
            master.file = f"{name}.fits"

    def options(self, places: Sequence[int]) -> dict[str, list[Any]]:
        """Return what ``ccdproc`` needs for each of these images: its masters, and what scales the dark."""
        gets = [self.gets[place] for place in places]
        each: dict[str, list[Any]] = {step: [masters[step].ready if step in masters else None for masters in gets]
                                      for step in STEPS}
        keys = [masters["dark"].key(self.frames[place].exposures) if "dark" in masters else ""
                for place, masters in zip(places, gets, strict=True)]
        each["exposure"] = [key if key and key not in _calibration.EXPOSURE_KEYS else "auto" for key in keys]
        return each

    # ----- in words -------------------------------------------------------------------------

    def check(self) -> None:
        """Raise an error when nothing can be corrected, with what helps."""
        if self.objects:
            return
        objects = {place for place, frame in enumerate(self.frames) if frame.kind == "object"}
        reasons = Counter(why for place, why in self.left_out.items() if place in objects or not objects)
        whys = "; ".join(f"{why} ({many(count)})" for why, count in reasons.most_common(NAMED))
        if not objects:
            one = len(self.frames) == 1
            text = "this is no object" if one else f"none of the {len(self.frames)} images is an object"
            text += f" ({self._kinds()})" + (f": {whys}" if whys else "")
            if any(frame.problem and frame.setup.size for frame in self.frames):
                raise ArgumentError(text, advice=Advice("write what they are into IMAGETYP with {}", method="hedit"))
            raise ArgumentError(text, advice=Advice("{} makes masters alone", method="FitsArray.zero_combine"))
        text = f"none of the {len(objects)} objects can" if len(objects) > 1 else "the object cannot"
        text += f" be corrected: {whys}"
        if "there is no zero" in whys:
            raise ArgumentError(text, advice=Advice("{} goes on without it", "zero", None))
        if "there is no flat" in whys:
            raise ArgumentError(text, advice=Advice("{} goes on without it", "flat", None))
        raise ArgumentError(text)

    def _kinds(self) -> str:
        """Return how many images there are of each kind: ``7 zero, 5 dark, 9 flat, 11 object``."""
        kinds = Counter("other" if frame.problem else frame.kind for frame in self.frames)
        no_dark = bool(self.objects) and "dark" in self.wanted and not self.masters["dark"]
        return ", ".join(f"{kinds[kind] or 'no'} {kind}" for kind in (*KINDS, "other")
                         if kinds[kind] or kind == "dark" and no_dark)

    def said(self) -> str:
        """Return the line about the images."""
        rest = [place for place in range(len(self.frames)) if place not in self.used and place not in self.left_out]
        line = f"{many(len(self.frames))}: {self._kinds()}"
        return f"{line}; not needed: {self._names(rest)}" if rest else line

    def made(self) -> str:
        """Return the new masters, and from how many images each is: ``zero.fits (7 images), dark-120s.fits (5)``."""
        counts = [many(len(self.new[0].places)), *(str(len(master.places)) for master in self.new[1:])]
        return ", ".join(f"{master.file} ({count})" for master, count in zip(self.new, counts, strict=True))

    def warnings(self) -> list[str]:
        """Return a line for each reason why images are left out, or get no dark though there are some."""
        found: dict[tuple[str, str], list[int]] = {}
        for place, why in sorted(self.left_out.items()):
            found.setdefault(("left out", why), []).append(place)
        for place, why in sorted(self.without_dark.items()):
            if place in self.used:
                found.setdefault(("corrected without a dark", why), []).append(place)
        return [f"{what}: {self._names(places)}: {why}" for (what, why), places in found.items()]

    def groups(self) -> list[tuple[str, list[int]]]:
        """Return the objects that got the same, each group with its name: the filter, and the size if it matters."""
        setups = {self.frames[place].setup for place in self.objects}
        groups: dict[tuple[str, tuple[str, ...]], list[int]] = {}
        for place in self.objects:
            frame = self.frames[place]
            name = " ".join(filter(None, (frame.filter, *frame.setup.apart(setups))))
            groups.setdefault((name, tuple(self.gets[place])), []).append(place)
        return [(", ".join(filter(None, (name, many(len(places))))), places) for (name, _), places in groups.items()]

    def _names(self, places: Sequence[int]) -> str:
        names = [self.frames[place].name for place in places]
        return ", ".join(names[:NAMED]) + (f" and {len(names) - NAMED} more" if len(names) > NAMED else "")


def many(images: int) -> str:
    """Return ``1 image`` or ``5 images``."""
    return f"{images} image" + ("" if images == 1 else "s")


def seconds(exposures: Mapping[str, float]) -> str:
    """Return the exposure of a dark for its name, as ``120s``, or nothing when it is not known."""
    return next((f"{float(f'{exposures[key]:.4g}'):g}s" for key in ("EXPTIME", *EXPOSURES) if key in exposures), "")
