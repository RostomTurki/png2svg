"""Core functions for converting raster images into hexagonal SVG mosaics."""

from __future__ import annotations

import math
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import cast

from PIL import Image

Point = tuple[float, float]
RGBColour = tuple[int, int, int]

_SQRT_3 = math.sqrt(3)
_HEXAGON_OFFSETS = ((2, 0), (1, 1), (-1, 1), (-2, 0), (-1, -1), (1, -1))
_MIN_GRID_RADIUS = 0.01
_MAX_GRID_CANDIDATES = 100_000


def _validate_radius(radius: float) -> None:
    """Raise ValueError when a radius is not a finite positive number."""
    if isinstance(radius, bool) or not isinstance(radius, int | float):
        raise ValueError("radius must be a positive number")
    if not 0 < radius <= sys.float_info.max:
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

    half_height = (_SQRT_3 / 2) * radius
    return [(x + (dx / 2) * radius, y + dy * half_height) for dx, dy in _HEXAGON_OFFSETS]


def calculate_hexagon_centres(
    width: int,
    height: int,
    radius: float,
) -> list[Point]:
    """Return a staggered hexagonal grid extending past the image edges.

    The SVG viewport clips the parts of boundary hexagons outside the image.
    Extending the grid prevents uncovered gaps along the rectangular borders.
    The grid requires a radius of at least 0.01 pixels and at most 100,000
    candidates, including padding.
    """
    return [
        (x * (radius / 2), y * (_SQRT_3 * (radius / 2)))
        for x, y in _hexagon_grid_indices(width, height, radius)
    ]


def _hexagon_grid_indices(width: int, height: int, radius: float) -> Iterator[tuple[int, int]]:
    """Return centre indices in units of half the radius and half the hexagon height."""
    _validate_radius(radius)
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        raise ValueError("width must be a positive integer")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        raise ValueError("height must be a positive integer")

    if radius < _MIN_GRID_RADIUS:
        raise ValueError(f"radius must be at least {_MIN_GRID_RADIUS:g} pixels for an SVG grid")
    if max(width, height, radius) > sys.float_info.max / 4:
        raise ValueError("image dimensions or radius exceed the finite SVG grid range")

    column_limit = (width / radius + 1) / 1.5
    row_limit = height / (_SQRT_3 * radius) + 2
    error = f"radius is too small for this image: grid exceeds {_MAX_GRID_CANDIDATES:,} candidates"
    if max(column_limit, row_limit) > _MAX_GRID_CANDIDATES:
        raise ValueError(error)

    columns = math.ceil(column_limit)
    rows = (math.ceil(row_limit), math.ceil(row_limit - 0.5))
    if ((columns + 1) // 2) * rows[0] + (columns // 2) * rows[1] > _MAX_GRID_CANDIDATES:
        raise ValueError(error)
    return (
        (3 * column, 2 * (row - 1) + column % 2)
        for column in range(columns)
        for row in range(rows[column % 2])
    )


def _sample_rgb_hexagon(
    rgb_image: Image.Image,
    x: float,
    y: float,
    radius: float,
    *,
    pixel_offset: float = 0.0,
) -> RGBColour | None:
    """Average in-bounds RGB samples inside a hexagon."""
    half_height = _SQRT_3 * (radius / 2)
    tolerance = radius * 1e-12 if pixel_offset else 0.0

    left = max(0, math.ceil(x - radius - pixel_offset - tolerance))
    right = min(rgb_image.width - 1, math.floor(x + radius - pixel_offset + tolerance))
    top = max(0, math.ceil(y - half_height - pixel_offset - tolerance))
    bottom = min(rgb_image.height - 1, math.floor(y + half_height - pixel_offset + tolerance))

    if left > right or top > bottom:
        return None

    red_total = 0
    green_total = 0
    blue_total = 0
    pixel_count = 0

    for pixel_y in range(top, bottom + 1):
        delta_y = abs(pixel_y + pixel_offset - y)
        if delta_y > half_height + tolerance:
            continue
        maximum_delta_x = radius - delta_y / _SQRT_3 + tolerance

        for pixel_x in range(left, right + 1):
            if abs(pixel_x + pixel_offset - x) > maximum_delta_x:
                continue

            red, green, blue = _rgb_pixel(rgb_image, pixel_x, pixel_y)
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


def _rgb_pixel(rgb_image: Image.Image, x: int, y: int) -> RGBColour:
    # Callers normalize to RGB before reading pixels.
    return cast(RGBColour, rgb_image.getpixel((x, y)))


def sample_hexagon_colour(
    image: Image.Image,
    x: float,
    y: float,
    radius: float,
) -> RGBColour | None:
    """Sample the average RGB colour of pixels inside a hexagon.

    This helper samples at integer pixel coordinates for compatibility.
    It returns ``None`` if no in-bounds sample lies inside the hexagon.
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

    Centres with no in-bounds integer-coordinate samples are omitted.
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
    if any(not math.isfinite(x) or not math.isfinite(y) for x, y in vertices):
        raise ValueError("hexagon polygon vertices must be finite")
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


def _hexagon_overlaps_canvas(vertices: list[Point], width: int, height: int) -> bool:
    """Check for a positive-area intersection using the widest visible scanline."""
    (
        (right, centre_y),
        (lower_right, bottom),
        (lower_left, _),
        (left, _),
        (upper_left, top),
        (upper_right, _),
    ) = vertices
    if bottom <= 0 or top >= height:
        return False

    # The hexagon narrows monotonically away from its centre scanline.
    if centre_y < 0:
        fraction = -centre_y / (bottom - centre_y)
        left += fraction * (lower_left - left)
        right += fraction * (lower_right - right)
    elif centre_y > height:
        fraction = (centre_y - height) / (centre_y - top)
        left += fraction * (upper_left - left)
        right += fraction * (upper_right - right)
    return left < width and right > 0


def generate_hexagonal_mosaic_svg(
    image: Image.Image | None,
    radius: float = 13,
    stroke_width: float = 1.2,
) -> tuple[str | None, int]:
    """Generate an SVG mosaic and return it with the number of hexagons.

    ``image=None`` is supported for interactive applications and returns
    ``(None, 0)``. A solid-colour, same-colour stroke helps prevent thin
    rendering seams between adjacent polygons. Visible tiles without any source
    pixel centres use one representative pixel. Grid limits match
    ``calculate_hexagon_centres``.
    """
    if image is None:
        return None, 0

    _validate_stroke_width(stroke_width)
    width, height = image.size
    centres = _hexagon_grid_indices(width, height, radius)
    rgb_image = image.convert("RGB")
    half_radius = radius / 2
    half_height = _SQRT_3 * half_radius
    polygons = []
    for column, row in centres:
        # Sum lattice indices before scaling so neighbours serialize shared vertices identically.
        vertices = [
            (round((column + dx) * half_radius, 3), round((row + dy) * half_height, 3))
            for dx, dy in _HEXAGON_OFFSETS
        ]
        if not _hexagon_overlaps_canvas(vertices, width, height):
            continue

        x, y = column * half_radius, row * half_height
        colour = _sample_rgb_hexagon(rgb_image, x, y, radius, pixel_offset=0.5)
        if colour is None:
            # The visible slice nearest the centre contains the closest canvas point.
            pixel_x = min(width - 1, max(0, math.floor(x)))
            pixel_y = min(height - 1, max(0, math.floor(y)))
            colour = _rgb_pixel(rgb_image, pixel_x, pixel_y)
        polygons.append(create_svg_polygon(vertices, colour, stroke_width))

    return assemble_svg(width, height, polygons), len(polygons)


def convert_png_to_svg(
    input_filename: str | Path,
    output_filename: str | Path | None = None,
    radius: float = 13,
    stroke_width: float = 1.2,
) -> Path:
    """Convert an input image to SVG and return the output path.

    When ``output_filename`` is omitted, ``file.png`` becomes ``file.svg``.
    Raise ValueError if the output refers to the same file as the input.
    The input is opened using Pillow and converted to RGB before sampling.
    """
    input_path = Path(input_filename)
    output_path = (
        Path(output_filename) if output_filename is not None else input_path.with_suffix(".svg")
    )

    try:
        same_file = input_path.samefile(output_path)
    except FileNotFoundError:
        same_file = False
    if same_file:
        raise ValueError(f"refusing to overwrite the input image: {input_path}")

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
