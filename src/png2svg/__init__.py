"""Public conversion API for PNG2SVG."""

from png2svg.core import convert_png_to_svg, generate_hexagonal_mosaic_svg

__all__ = ["convert_png_to_svg", "generate_hexagonal_mosaic_svg", "main"]


def main() -> None:
    """Forward the original package entry point to the CLI."""
    from png2svg.cli import main as cli_main

    cli_main()
