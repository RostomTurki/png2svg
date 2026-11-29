"""Unit tests for the png2svg core library."""

import math
from collections import Counter
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import Image

import png2svg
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


@pytest.mark.parametrize(
    ("width", "height", "radius"),
    [
        (7, 3, 1.25),
        (3, 7, 2),
        (5, 5, 1.5),
        (1, 9, 0.75),
        (1, 1, 0.5),
        (3, 2, 20),
        (7, 3, 1.001),
    ],
    ids=[
        "landscape",
        "portrait",
        "square",
        "narrow",
        "single-pixel",
        "oversized-tile",
        "shared-edges",
    ],
)
def test_hexagonal_svg_covers_viewport_without_stroke(
    width: int, height: int, radius: float
) -> None:
    image = Image.new("RGB", (width, height), (10, 20, 30))
    svg, count = generate_hexagonal_mosaic_svg(image, radius, stroke_width=0)

    assert svg is not None
    root = ElementTree.fromstring(svg)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.attrib == {
        "width": str(width),
        "height": str(height),
        "viewBox": f"0 0 {width} {height}",
    }
    assert count == len(root) > 0
    outlines = []
    for polygon in root:
        assert polygon.attrib["fill"] == "rgb(10,20,30)"
        assert polygon.attrib["stroke-width"] == "0"
        vertices = [
            tuple(map(float, point.split(","))) for point in polygon.attrib["points"].split()
        ]
        assert len(vertices) == 6
        assert all(math.isfinite(value) for vertex in vertices for value in vertex)
        outlines.append(vertices)

    assert_viewport_covered(outlines, width, height)


def assert_viewport_covered(
    outlines: list[list[tuple[float, ...]]], width: int, height: int, *, disjoint: bool = False
) -> None:
    # Check the serialized fills at the borders, vertex heights and between them.
    levels = sorted(
        {0.0, float(height)} | {y for outline in outlines for _, y in outline if 0 < y < height}
    )
    scanlines = levels + [(top + bottom) / 2 for top, bottom in pairwise(levels)]
    for y in scanlines:
        intervals = []
        for outline in outlines:
            intersections = []
            for (x1, y1), (x2, y2) in pairwise([*outline, outline[0]]):
                if min(y1, y2) <= y <= max(y1, y2):
                    if y1 == y2:
                        intersections.extend((x1, x2))
                    else:
                        intersections.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            if intersections:
                intervals.append((min(intersections), max(intersections)))

        covered_to = 0.0
        for left, right in sorted(intervals):
            if right < 0 or left > width:
                continue
            assert left <= covered_to + 1e-9, f"gap at x={covered_to}, y={y}"
            if disjoint and y not in levels and min(width, right) > max(0, left):
                assert max(0, left) >= min(width, covered_to) - 1e-9
            covered_to = max(covered_to, right)
        assert covered_to >= width - 1e-9, f"right edge uncovered at y={y}"


@pytest.mark.parametrize(
    ("radius", "first_vertex", "expected"),
    [
        (1.2, "1.200,0.000", "rgb(10,20,30)"),
        (0.5, "2.750,0.433", "rgb(110,120,130)"),
        (1.8, "1.800,0.000", "rgb(60,70,80)"),
    ],
    ids=["pixel-centre", "sample-free-boundary", "mixed-pixel-average"],
)
def test_mosaic_colours_visible_tiles(radius: float, first_vertex: str, expected: str) -> None:
    image = Image.new("RGB", (2, 1), (10, 20, 30))
    image.putpixel((1, 0), (110, 120, 130))

    svg, _ = generate_hexagonal_mosaic_svg(image, radius, stroke_width=0)
    assert svg is not None
    fills = {
        polygon.attrib["points"].split()[0]: polygon.attrib["fill"]
        for polygon in ElementTree.fromstring(svg)
    }
    assert fills.get(first_vertex) == expected


@pytest.mark.parametrize("radius", [0, -1, float("inf"), float("nan"), True, 0.005])
def test_mosaic_rejects_invalid_or_impractically_small_radii(radius: float) -> None:
    with pytest.raises(ValueError, match="radius"):
        generate_hexagonal_mosaic_svg(Image.new("RGB", (1, 1)), radius)


def test_hexagon_grid_rejects_excessive_candidate_count() -> None:
    with pytest.raises(ValueError, match="radius.*100,000"):
        calculate_hexagon_centres(30, 30, 0.05)


def test_minimum_grid_radius_produces_distinct_hexagon_vertices() -> None:
    svg, count = generate_hexagonal_mosaic_svg(Image.new("RGB", (1, 1)), 0.01, 0)

    assert svg is not None
    assert count > 1
    for polygon in ElementTree.fromstring(svg):
        assert len(set(polygon.attrib["points"].split())) == 6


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


@pytest.mark.parametrize(
    ("width", "height", "size"),
    [(7, 3, 1.25), (3, 7, 2.5), (5, 5, 1.001), (1, 9, 0.75), (1, 1, 0.5), (1, 1, 20)],
    ids=["landscape", "portrait", "square", "narrow", "subpixel", "oversized"],
)
def test_triangle_geometry(width: int, height: int, size: float) -> None:
    image = Image.new("RGB", (width, height), (10, 20, 30))
    svg, count = png2svg.generate_triangular_mosaic_svg(image, size, stroke_width=0)

    assert svg is not None
    root = ElementTree.fromstring(svg)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.attrib == {
        "width": str(width),
        "height": str(height),
        "viewBox": f"0 0 {width} {height}",
    }
    assert count == len(root) > 0
    if size == 20:
        assert count == 2
    outlines = []
    orientations = set()
    edges = Counter()
    for polygon in root:
        assert polygon.tag == "{http://www.w3.org/2000/svg}polygon"
        assert polygon.attrib["fill"] == "rgb(10,20,30)"
        assert polygon.attrib["stroke-width"] == "0"
        vertices = [
            tuple(map(float, point.split(","))) for point in polygon.attrib["points"].split()
        ]
        assert len(vertices) == 3
        outlines.append(vertices)
        ys = Counter(y for _, y in vertices)
        base = next(y for y, occurrences in ys.items() if occurrences == 2)
        orientations.add(base == min(ys))
        for a, b in pairwise([*vertices, vertices[0]]):
            assert math.dist(a, b) == pytest.approx(size, abs=0.002)
            edges[tuple(sorted((a, b)))] += 1
    assert orientations == {True, False}
    assert max(edges.values()) == 2
    if size < height and width > size:
        assert any(a[1] == b[1] and n == 2 for (a, b), n in edges.items())
    assert_viewport_covered(outlines, width, height, disjoint=True)


def test_triangles_average_only_pixel_centres_inside_the_tile() -> None:
    image = Image.new("RGB", (3, 2), (255, 255, 255))
    image.putpixel((0, 0), (10, 21, 30))
    image.putpixel((1, 0), (50, 61, 90))
    svg, _ = png2svg.generate_triangular_mosaic_svg(image, side_length=2, stroke_width=0.75)

    assert svg is not None
    tile = next(
        p
        for p in ElementTree.fromstring(svg)
        if set(p.attrib["points"].split()) == {"0.000,0.000", "2.000,0.000", "1.000,1.732"}
    )
    assert tile.attrib["fill"] == "rgb(30,41,60)"
    assert tile.attrib["stroke-width"] == "0.75"


def test_triangles_colour_sample_free_boundary_and_normalize_rgba() -> None:
    image = Image.new("RGBA", (2, 1), (10, 20, 30, 255))
    image.putpixel((1, 0), (110, 120, 130, 0))
    svg, _ = png2svg.generate_triangular_mosaic_svg(image, side_length=0.5)

    assert svg is not None
    # This right-edge tile is visible but contains neither source pixel centre.
    tile = next(
        p
        for p in ElementTree.fromstring(svg)
        if set(p.attrib["points"].split()) == {"1.750,0.433", "2.000,0.000", "2.250,0.433"}
    )
    assert tile.attrib["fill"] == "rgb(110,120,130)"


def test_triangle_fallback_on_integer_base_uses_pixel_on_visible_side() -> None:
    image = Image.new("RGB", (1, 2), (10, 20, 30))
    image.putpixel((0, 1), (110, 120, 130))
    svg, _ = png2svg.generate_triangular_mosaic_svg(image, side_length=2 / math.sqrt(3))

    assert svg is not None
    tile = next(
        p
        for p in ElementTree.fromstring(svg)
        if set(p.attrib["points"].split()) == {"-0.577,1.000", "0.577,1.000", "0.000,0.000"}
    )
    assert tile.attrib["fill"] == "rgb(10,20,30)"


@pytest.mark.parametrize("size", [0, -1, float("nan"), float("inf"), True, 0.005, 0.05])
def test_triangle_rejects_invalid_or_excessive_size(size: float) -> None:
    with pytest.raises(ValueError, match="side length"):
        png2svg.generate_triangular_mosaic_svg(Image.new("RGB", (30, 30)), size)


def test_mosaic_api_dispatch() -> None:
    image = Image.new("RGB", (3, 2))
    assert png2svg.generate_mosaic_svg(image) == generate_hexagonal_mosaic_svg(image)
    assert png2svg.generate_mosaic_svg(image, geometry="triangle", size=4) == (
        png2svg.generate_triangular_mosaic_svg(image, side_length=4)
    )
    assert png2svg.generate_mosaic_svg(None, geometry="triangle") == (None, 0)
    assert png2svg.generate_triangular_mosaic_svg(None) == (None, 0)
    with pytest.raises(ValueError, match="geometry"):
        png2svg.generate_mosaic_svg(image, geometry="square")


def test_path_api_selects_triangle_with_legacy_positional_options(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    Image.new("RGB", (3, 2)).save(source)

    output = png2svg.convert_png_to_svg(source, None, 4, 0, geometry="triangle")

    assert output == source.with_suffix(".svg")
    assert all(len(p.attrib["points"].split()) == 3 for p in ElementTree.parse(output).getroot())


def test_polygon_serializer_rejects_unsupported_vertex_count() -> None:
    with pytest.raises(ValueError, match="vertices"):
        create_svg_polygon([(0, 0)] * 4, (0, 0, 0))
