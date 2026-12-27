"""The ``arith`` command: image arithmetic, like IRAF imarith."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myraflib.choices import OPERATORS, Operator

WORDS: dict[str, Operator] = {"add": "+", "sub": "-", "mul": "*", "div": "/", "pow": "**"}


def register(subparsers: Any) -> None:
    """Add the ``arith`` command."""
    parser = _common.add_command(
        subparsers, "arith", run_arith,
        "Add, subtract, multiply, divide or raise images by a number or by other images, like IRAF imarith.",
        covers=("imarith",))
    _common.add_files(parser)
    parser.add_argument("operator", choices=[*OPERATORS, *WORDS],
                        help="the operator (quote * and ** in the shell, or use add, sub, mul, div, pow)")
    parser.add_argument("other", help="a number, one image, or as many images as FILE (paired in order)")
    parser.add_argument("--reverse", action="store_true", help="compute OTHER operator FILE instead")
    _common.add_output(parser)
    _common.add_examples(
        parser,
        'myraf arith "night/*.fits" sub 100 -o lower',
        "myraf arith image.fits div master/flat.fits -o divided",
    )


def run_arith(args: argparse.Namespace) -> int:
    from myraflib.fitsarray import FitsArray
    from myraflib.utils import Fixer

    operator = WORDS.get(args.operator, args.operator)
    images = _common.load(args)
    other: Any = Fixer.text_value(args.other)
    if isinstance(other, bool) or not isinstance(other, (int, float)):
        others = FitsArray.from_pattern(args.other, workers=args.workers)
        other = others[0] if len(others) == 1 else others
    return _common.write_images(args, images, lambda images, save_to: images.imarith(
        other, operator, reverse=args.reverse, save_to=save_to))
