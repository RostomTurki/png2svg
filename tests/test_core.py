"""Unit tests for the png2svg core library."""

from pathlib import Path

import pytest
from PIL import Image

from png2svg.core import (
    assemble_svg,
    calculate_hexagon_centres,
    calculate_hexagon_vertices,
    convert_png_to_svg,
    create_svg_polygon,
    generate_hexagonal_mosaic_svg,
    sample_hexagon_colour,
    sample_hexagon_colours,
)


def test_calculate_hexagon_vertices_returns_six_vertices() -> None:
    vertices = calculate_hexagon_vertices(20, 30, 10)

    assert len(vertices) == 6
    assert vertices[0] == pytest.approx((30, 30))
    assert vertices[1][0] == pytest.approx(25)
    assert vertices[1][1] == pytest.approx(30 + 5 * 3**0.5)


@pytest.mark.parametrize("radius", [0, -1, float("inf"), float("nan")])
def test_calculate_hexagon_vertices_rejects_invalid_radius(
    radius: float,
) -> None:
    with pytest.raises(ValueError, match="radius"):
        calculate_hexagon_vertices(0, 0, radius)


def test_calculate_hexagon_centres_extends_beyond_canvas() -> None:
    width, height, radius = 900, 506, 13
    centres = calculate_hexagon_centres(width, height, radius)

    assert centres
    assert (0.0, 0.0) in centres
    assert any(y < 0 for _, y in centres)
    assert any(y > height for _, y in centres)
    assert max(x for x, _ in centres) + radius >= width


@pytest.mark.parametrize(
    ("width", "height", "radius"),
    [(0, 10, 3), (10, -1, 3), (10, 10, 0)],
)
def test_calculate_hexagon_centres_rejects_invalid_dimensions(
    width: int,
    height: int,
    radius: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_hexagon_centres(width, height, radius)


def test_sample_hexagon_colour_returns_average_for_solid_image() -> None:
    image = Image.new("RGB", (20, 20), (200, 40, 15))

    assert sample_hexagon_colour(image, 10, 10, 5) == (200, 40, 15)


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [(1, 1, (31, 61, 90)), (0, 0, (95, 105, 115))],
    ids=["interior", "image-corner"],
)
def test_sample_hexagon_colour_averages_multicolour_pixels(
    x: int, y: int, expected: tuple[int, int, int]
) -> None:
    image = Image.new("RGB", (3, 3), (255, 255, 255))
    # At the centre, radius 1.2 includes this cross and excludes the white corners.
    image.putpixel((1, 0), (10, 20, 30))
    image.putpixel((0, 1), (20, 40, 60))
    image.putpixel((1, 1), (30, 60, 90))
    image.putpixel((2, 1), (40, 80, 120))
    image.putpixel((1, 2), (53, 104, 151))

    assert sample_hexagon_colour(image, x, y, radius=1.2) == expected


def test_sample_hexagon_colour_ignores_pixels_outside_image() -> None:
    image = Image.new("RGB", (4, 4), (12, 34, 56))

    assert sample_hexagon_colour(image, 0, 0, 3) == (12, 34, 56)
    assert sample_hexagon_colour(image, -100, -100, 2) is None


def test_sample_hexagon_colour_converts_rgba_to_rgb() -> None:
    image = Image.new("RGBA", (10, 10), (30, 60, 90, 120))

    assert sample_hexagon_colour(image, 5, 5, 3) == (30, 60, 90)


def test_create_svg_polygon_uses_matching_fill_and_stroke() -> None:
    vertices = calculate_hexagon_vertices(20, 20, 10)

    polygon = create_svg_polygon(vertices, (255, 0, 0), stroke_width=1.2)

    assert polygon.startswith("<polygon ")
    assert 'fill="rgb(255,0,0)"' in polygon
    assert 'stroke="rgb(255,0,0)"' in polygon
    assert 'stroke-width="1.2"' in polygon


def test_create_svg_polygon_rejects_invalid_colour() -> None:
    vertices = calculate_hexagon_vertices(20, 20, 10)

    with pytest.raises(ValueError, match="colour"):
        create_svg_polygon(vertices, (256, 0, 0))  # type: ignore[arg-type]


def test_assemble_svg_wraps_polygons() -> None:
    svg_content = assemble_svg(100, 80, ['<polygon points="0,0"/>'])

    assert svg_content.startswith('<svg xmlns="http://www.w3.org/2000/svg"')
    assert 'width="100" height="80"' in svg_content
    assert '<polygon points="0,0"/>' in svg_content
    assert svg_content.endswith("</svg>")


def test_generate_hexagonal_mosaic_svg_creates_valid_document() -> None:
    image = Image.new("RGB", (40, 30), (255, 0, 0))

    svg_content, hexagon_count = generate_hexagonal_mosaic_svg(image, radius=5)

    assert svg_content is not None
    assert svg_content.startswith("<svg ")
    assert svg_content.endswith("</svg>")
    assert "<polygon " in svg_content
    assert hexagon_count > 0


def test_generate_hexagonal_mosaic_svg_handles_none() -> None:
    svg_content, hexagon_count = generate_hexagonal_mosaic_svg(None, radius=13)

    assert svg_content is None
    assert hexagon_count == 0


def test_convert_png_to_svg_writes_output(tmp_path: Path) -> None:
    input_path = tmp_path / "source.png"
    output_path = tmp_path / "custom_output.svg"
    Image.new("RGB", (30, 24), (10, 20, 30)).save(input_path)

    returned_path = convert_png_to_svg(
        input_path,
        output_path,
        radius=4,
    )

    svg_content = output_path.read_text(encoding="utf-8")
    assert returned_path == output_path
    assert svg_content.startswith("<svg ")
    assert svg_content.endswith("</svg>")
    assert "<polygon " in svg_content


def test_convert_png_to_svg_defaults_to_same_stem(tmp_path: Path) -> None:
    input_path = tmp_path / "wallpaper.png"
    Image.new("RGB", (20, 20), (80, 90, 100)).save(input_path)

    output_path = convert_png_to_svg(input_path, radius=4)

    assert output_path == tmp_path / "wallpaper.svg"
    assert output_path.exists()


def test_sample_hexagon_colours_returns_centres_and_colours() -> None:
    image = Image.new("RGB", (20, 20), (100, 110, 120))
    centres = [(10.0, 10.0), (-100.0, -100.0)]

    samples = sample_hexagon_colours(image, centres, radius=3)

    assert samples == [(10.0, 10.0, (100, 110, 120))]
