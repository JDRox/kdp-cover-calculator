"""Command-line interface for ``kdp-cover``."""

from __future__ import annotations

import argparse
import sys

from kdp_cover import __version__
from kdp_cover.calculate import calculate
from kdp_cover.errors import KdpInputError
from kdp_cover.papers import Paper
from kdp_cover.parse import parse_marketplace
from kdp_cover.report import render_json, render_papers, render_text, render_trim_table
from kdp_cover.template import write_template


def build_parser() -> argparse.ArgumentParser:
    papers = ", ".join(paper.value for paper in Paper)
    parser = argparse.ArgumentParser(
        prog="kdp-cover",
        description=(
            "Calculate Amazon KDP paperback spine width and full-wrap cover size "
            "from the published inch formulas. Not affiliated with Amazon."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  kdp-cover --pages 300 --trim 6x9 --paper white --finish matte\n"
            "  kdp-cover --pages 120 --trim 5.5x8.5 --paper cream\n"
            "  kdp-cover --pages 300 --width 152.4 --height 228.6 --unit mm --paper white\n"
            "  kdp-cover --list-trims\n"
            "  kdp-cover --list-papers\n"
            "\n"
            "exit codes:\n"
            "  0  the report was printed and no published limit was broken\n"
            "  1  KDP's published limits reject this trim, paper, or page count;\n"
            "     the report is still printed\n"
            "  2  the input could not be read\n"
        ),
    )
    parser.add_argument("--pages", type=int, help="page count of the manuscript")
    parser.add_argument(
        "--trim",
        help="trim size, such as 6x9, 6x9in, 152.4x228.6mm, or 15.24x22.86cm",
    )
    parser.add_argument("--width", help="trim width, used with --height instead of --trim")
    parser.add_argument("--height", help="trim height, used with --width instead of --trim")
    parser.add_argument(
        "--unit",
        default="in",
        help="unit for --width and --height: in, mm, or cm (default: in)",
    )
    parser.add_argument(
        "--paper",
        default="white",
        help=f"ink and paper ({papers}; colour spellings are accepted)",
    )
    parser.add_argument("--finish", help="cover finish: glossy or matte (does not change the size)")
    parser.add_argument(
        "--marketplace",
        default="com",
        help="com (amazon.com) or jp (amazon.co.jp). Default: com",
    )
    parser.add_argument(
        "--reading-direction",
        default="ltr",
        help="ltr or rtl. This moves the back cover and the barcode. Default: ltr",
    )
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--template",
        metavar="FILE",
        help="write a PDF guide of the wrap and the report to FILE",
    )
    parser.add_argument(
        "--list-trims", action="store_true", help="print trim sizes and page limits"
    )
    parser.add_argument("--list-papers", action="store_true", help="print spine factors")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_trims or args.list_papers:
        return _list(parser, args)
    if args.pages is None:
        parser.error("pass --pages, or --list-trims / --list-papers")
    try:
        result = calculate(
            args.pages,
            args.trim,
            width=args.width,
            height=args.height,
            unit=args.unit,
            paper=args.paper,
            finish=args.finish,
            marketplace=args.marketplace,
            reading_direction=args.reading_direction,
        )
        if args.template:
            write_template(result, args.template)
            sys.stderr.write(f"Wrote {args.template}\n")
    except KdpInputError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except OSError as exc:
        sys.stderr.write(f"error: could not write the template: {exc}\n")
        return 2
    sys.stdout.write(render_json(result) if args.json else render_text(result))
    return 0 if result.ok else 1


def _list(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    if args.list_trims and args.list_papers:
        parser.error("pass only one of --list-trims and --list-papers")
    extras = (args.pages, args.trim, args.width, args.height, args.template, args.json)
    if any(extras):
        parser.error("--list-trims and --list-papers do not take a book")
    try:
        marketplace = parse_marketplace(args.marketplace)
    except KdpInputError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if args.list_papers:
        sys.stdout.write(render_papers())
    else:
        sys.stdout.write(render_trim_table(marketplace))
    return 0
