"""Core functions for converting raster images into hexagonal SVG mosaics."""

from __future__ import annotations

import math
from pathlib import Path
from typing import cast

from PIL import Image

Point = tuple[float, float]
RGBColour = tuple[int, int, int]


def _validate_radius(radius: float) -> None:
    """Raise ValueError when a radius is not a finite positive number."""
    if isinstance(radius, bool) or not isinstance(radius, int | float):
        raise ValueError("radius must be a positive number")
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be a finite positive number")


def _validate_stroke_width(stroke_width: float) -> None:
    """Validate the SVG stroke width."""
    if isinstance(stroke_width, bool) or not isinstance(stroke_width, int | float):
        raise ValueError("stroke_width must be a non-negative number")
    if not math.isfinite(stroke_width) or stroke_width < 0:
        raise ValueError("stroke_width must be a finite non-negative number")


def calculate_hexagon_vertices(
    x: float,
    y: float,
    radius: float,
) -> list[Point]:
    """Return the six vertices of a flat-top hexagon.

    ``x`` and ``y`` are the centre coordinates. ``radius`` is the distance
    from the centre to any vertex, measured in pixels.
    """
    _validate_radius(radius)
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError("hexagon centre coordinates must be finite")

    return [
        (
            x + radius * math.cos(math.radians(60 * corner)),
            y + radius * math.sin(math.radians(60 * corner)),
        )
        for corner in range(6)
    ]


def calculate_hexagon_centres(
    width: int,
    height: int,
    radius: float,
) -> list[Point]:
    """Return a staggered hexagonal grid extending past the image edges.

    The SVG viewport clips the parts of boundary hexagons outside the image.
    Extending the grid prevents uncovered gaps along the rectangular borders.
    """
    _validate_radius(radius)
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        raise ValueError("width must be a positive integer")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        raise ValueError("height must be a positive integer")

    horizontal_step = 1.5 * radius
    vertical_step = math.sqrt(3) * radius
    centres: list[Point] = []
    column = 0
    x = 0.0

    while x < width + radius:
        y = -vertical_step
        if column % 2 == 1:
            y += vertical_step / 2

        while y < height + vertical_step:
            centres.append((x, y))
            y += vertical_step

        x += horizontal_step
        column += 1

    return centres


def _sample_rgb_hexagon(
    rgb_image: Image.Image,
    x: float,
    y: float,
    radius: float,
) -> RGBColour | None:
    """Average in-bounds RGB pixels whose centres lie inside a hexagon."""
    _validate_radius(radius)
    half_height = math.sqrt(3) * radius / 2

    left = max(0, math.floor(x - radius))
    right = min(rgb_image.width - 1, math.ceil(x + radius))
    top = max(0, math.floor(y - half_height))
    bottom = min(rgb_image.height - 1, math.ceil(y + half_height))

    if left > right or top > bottom:
        return None

    red_total = 0
    green_total = 0
    blue_total = 0
    pixel_count = 0

    for pixel_y in range(top, bottom + 1):
        delta_y = abs(pixel_y - y)
        if delta_y > half_height:
            continue
        maximum_delta_x = radius - delta_y / math.sqrt(3)

        for pixel_x in range(left, right + 1):
            if abs(pixel_x - x) > maximum_delta_x:
                continue

            # Both callers convert the image to RGB before sampling.
            red, green, blue = cast(RGBColour, rgb_image.getpixel((pixel_x, pixel_y)))
            red_total += red
            green_total += green
            blue_total += blue
            pixel_count += 1

    if pixel_count == 0:
        return None

    return (
        round(red_total / pixel_count),
        round(green_total / pixel_count),
        round(blue_total / pixel_count),
    )


def sample_hexagon_colour(
    image: Image.Image,
    x: float,
    y: float,
    radius: float,
) -> RGBColour | None:
    """Sample the average RGB colour of pixels inside a hexagon.

    Pixels outside the image are ignored. ``None`` is returned if the
    hexagon does not cover any image pixels.
    """
    _validate_radius(radius)
    rgb_image = image.convert("RGB")
    return _sample_rgb_hexagon(rgb_image, x, y, radius)


def sample_hexagon_colours(
    image: Image.Image,
    centres: list[Point],
    radius: float,
) -> list[tuple[float, float, RGBColour]]:
    """Return each grid centre paired with its average sampled RGB colour.

    Centres whose hexagons do not overlap the source image are omitted.
    The image is converted to RGB once before sampling for efficiency.
    """
    _validate_radius(radius)
    rgb_image = image.convert("RGB")
    samples: list[tuple[float, float, RGBColour]] = []

    for x, y in centres:
        colour = _sample_rgb_hexagon(rgb_image, x, y, radius)
        if colour is not None:
            samples.append((x, y, colour))

    return samples


def create_svg_polygon(
    vertices: list[Point],
    colour: RGBColour,
    stroke_width: float = 1.2,
) -> str:
    """Create an SVG polygon whose stroke matches its fill to hide seams."""
    _validate_stroke_width(stroke_width)
    if len(vertices) != 6:
        raise ValueError("a hexagon polygon must have exactly six vertices")
    if len(colour) != 3 or any(
        isinstance(channel, bool) or not isinstance(channel, int) or not 0 <= channel <= 255
        for channel in colour
    ):
        raise ValueError("colour must be an RGB tuple with channels from 0 to 255")

    points = " ".join(f"{x:.3f},{y:.3f}" for x, y in vertices)
    red, green, blue = colour
    fill = f"rgb({red},{green},{blue})"
    return (
        f'<polygon points="{points}" fill="{fill}" '
        f'stroke="{fill}" stroke-width="{stroke_width:g}" '
        'stroke-linejoin="round"/>'
    )


def assemble_svg(width: int, height: int, polygons: list[str]) -> str:
    """Wrap SVG polygon elements in a complete SVG document."""
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        raise ValueError("width must be a positive integer")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        raise ValueError("height must be a positive integer")

    header = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
    )
    return "\n".join([header, *polygons, "</svg>"])


def generate_hexagonal_mosaic_svg(
    image: Image.Image | None,
    radius: float = 13,
    stroke_width: float = 1.2,
) -> tuple[str | None, int]:
    """Generate an SVG mosaic and return it with the number of hexagons.

    ``image=None`` is supported for interactive applications and returns
    ``(None, 0)``. A solid-colour, same-colour stroke helps prevent thin
    rendering seams between adjacent polygons.
    """
    if image is None:
        return None, 0

    _validate_radius(radius)
    _validate_stroke_width(stroke_width)
    rgb_image = image.convert("RGB")
    centres = calculate_hexagon_centres(
        rgb_image.width,
        rgb_image.height,
        radius,
    )

    colour_samples = sample_hexagon_colours(rgb_image, centres, radius)
    polygons = [
        create_svg_polygon(
            calculate_hexagon_vertices(x, y, radius),
            colour,
            stroke_width,
        )
        for x, y, colour in colour_samples
    ]

    return assemble_svg(rgb_image.width, rgb_image.height, polygons), len(polygons)


def convert_png_to_svg(
    input_filename: str | Path,
    output_filename: str | Path | None = None,
    radius: float = 13,
    stroke_width: float = 1.2,
) -> Path:
    """Convert an input image to SVG and return the output path.

    When ``output_filename`` is omitted, ``file.png`` becomes ``file.svg``.
    The input is opened using Pillow and converted to RGB before sampling.
    """
    input_path = Path(input_filename)
    output_path = (
        Path(output_filename) if output_filename is not None else input_path.with_suffix(".svg")
    )

    with Image.open(input_path) as opened_image:
        svg_content, _ = generate_hexagonal_mosaic_svg(
            opened_image,
            radius=radius,
            stroke_width=stroke_width,
        )

    if svg_content is None:
        raise ValueError("could not generate SVG from the input image")

    output_path.write_text(svg_content, encoding="utf-8")
    return output_path
