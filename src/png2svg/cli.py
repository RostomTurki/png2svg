"""Command-line adapter for PNG2SVG."""

import argparse
from pathlib import Path

from PIL.Image import DecompressionBombError

from png2svg.core import convert_png_to_svg


def build_parser() -> argparse.ArgumentParser:
    """Build the PNG2SVG argument parser."""
    parser = argparse.ArgumentParser(
        prog="png2svg",
        description="Convert a PNG image to a hexagonal or triangular SVG mosaic.",
    )
    parser.add_argument("input", metavar="INPUT", type=Path, help="Path to the source PNG")
    parser.add_argument(
        "--geometry",
        choices=("hexagon", "triangle"),
        default="hexagon",
        help="Mosaic tile geometry (default: %(default)s)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output SVG path (defaults to the input path with an .svg suffix)",
    )
    parser.add_argument(
        "--size",
        type=float,
        default=13.0,
        help="Hexagon circumradius or triangle side length in pixels (default: %(default)g)",
    )
    parser.add_argument(
        "--stroke-width",
        type=float,
        default=1.2,
        help="Polygon stroke width in pixels, including zero (default: %(default)g)",
    )
    return parser


def main() -> None:
    """Convert the requested image and print the SVG path."""
    parser = build_parser()
    args = parser.parse_args()
    try:
        output = convert_png_to_svg(
            args.input,
            args.output,
            radius=args.size,
            stroke_width=args.stroke_width,
            geometry=args.geometry,
        )
    except (OSError, ValueError, DecompressionBombError) as error:
        parser.exit(1, f"{parser.prog}: error: {error}\n")
    print(output)


if __name__ == "__main__":
    main()
