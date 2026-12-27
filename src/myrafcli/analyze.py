"""The ``analyze`` command: leftover temporary sessions (list, restore, delete)."""

from __future__ import annotations

import argparse
from typing import Any

from myrafcli import _common
from myrafcli._complete import attach, sessions


def register(subparsers: Any) -> None:
    """Add ``analyze``."""
    parser = _common.add_command(
        subparsers, "analyze", run_analyze,
        "List MYRaf's temporary sessions left on disk; save the finished frames of one, or delete them.",
        covers=("restore",))
    action = parser.add_mutually_exclusive_group()
    attach(action.add_argument("--batches", metavar="SESSION", help="list the batches of this session"), sessions)
    attach(action.add_argument("--restore", metavar="SESSION",
                               help="write the finished frames of this session to --output-dir"), sessions)
    attach(action.add_argument("--delete", metavar="SESSION", help="delete this leftover session"), sessions)
    action.add_argument("--all", action="store_true", help="delete every leftover session")
    parser.add_argument("--batch", type=int, help="with --restore, the batch to restore (default: the last)")
    parser.add_argument("--output-dir", "-o", metavar="DIR", help="with --restore, the folder for the frames")
    parser.add_argument("--overwrite", action="store_true", help="replace files that already exist there")
    _common.add_run(parser)
    _common.add_format(parser)
    _common.add_examples(parser, "myraf analyze", "myraf analyze --restore myraf-laptop-4242-k3x9 -o rescued")


def run_analyze(args: argparse.Namespace) -> int:
    from myraflib import temp

    if args.restore:
        if not args.output_dir:
            raise _common.UsageError("--restore needs --output-dir")
        from myraflib.fitsarray import FitsArray

        saved = FitsArray.restore(args.restore, batch=args.batch, progress=_common.progress(args),
                                  workers=args.workers, save_to=args.output_dir, overwrite=args.overwrite)
        return _common.print_files(args, saved.files(), f"wrote {len(saved)} finished frame(s) to {args.output_dir}")
    if args.delete or args.all:
        freed = temp.clean("all" if args.all else args.delete)
        _common.note(args, f"freed {freed} bytes")
        return _common.print_json(args, {"freed_bytes": freed}) if args.format == "json" else 0
    return _common.print_table(args, temp.batches(args.batches) if args.batches else temp.analyze())
