import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import io
    import math
    from pathlib import Path
    from xml.etree import ElementTree

    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import Polygon
    from PIL import Image, ImageDraw

    return ElementTree, Image, ImageDraw, Path, Polygon, io, math, mo, np, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # PNG to SVG — Triangular Mosaic Explorer

    Upload an image and convert it into a vector mosaic made of
    coloured triangles.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    image_file = mo.ui.file(
        filetypes=[".png", ".jpg", ".jpeg"],
        kind="area",
        label="Upload a PNG or JPG image",
    )
    image_file
    return (image_file,)


@app.cell(hide_code=True)
def _(Image, image_file, io, mo):
    image = None
    uploaded_file = image_file.value[0] if image_file.value else None
    _output = mo.md("Upload an image to see its preview.")
    if uploaded_file is not None:
        try:
            with Image.open(io.BytesIO(uploaded_file.contents)) as _source:
                image = _source.convert("RGB")
        except (OSError, Image.DecompressionBombError):
            _output = mo.md("This file could not be opened as an image.")
        else:
            _output = mo.vstack(
                [
                    mo.md(f"**File name:** `{uploaded_file.name}`"),
                    mo.md(f"**Dimensions:** {image.width} × {image.height} pixels"),
                    mo.image(image, width=600),
                ]
            )
    _output
    return image, uploaded_file


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 3 — Calculate the vertices of one triangle

    An equilateral triangle of side $s$ has height $h=\sqrt{3}s/2$.
    The tip sits above or below the midpoint of the horizontal base.
    In image coordinates, larger $y$ means lower on the page.
    """)
    return


@app.cell(hide_code=True)
def _(math):
    def calculate_triangle_vertices(x, top, side_length, points_down=True):
        height = math.sqrt(3) * side_length / 2
        bottom = top + height
        base, tip = (top, bottom) if points_down else (bottom, top)
        return [(x, base), (x + side_length, base), (x + side_length / 2, tip)]

    return (calculate_triangle_vertices,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test Step 3
    """)
    return


@app.cell(hide_code=True)
def _(Polygon, calculate_triangle_vertices, math, plt):
    _down = calculate_triangle_vertices(0, 0, 2)
    _up = calculate_triangle_vertices(1, 0, 2, points_down=False)
    assert len(_down) == 3
    for _i in range(3):
        assert math.isclose(math.dist(_down[_i - 1], _down[_i]), 2)
    assert set(_down) & set(_up) == {_down[1], _down[2]}

    _fig, _ax = plt.subplots(figsize=(5, 2.5))
    _ax.add_patch(Polygon(_down, facecolor="#c6dbef", edgecolor="black"))
    _ax.add_patch(Polygon(_up, facecolor="#f3d29c", edgecolor="black"))
    _ax.plot([1, 1], [0, math.sqrt(3)], "--", color="black")
    _ax.autoscale()
    _ax.set_aspect("equal")
    _ax.invert_yaxis()
    print("Vertex and shared-edge tests passed.")
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 4 — Generate the triangular grid

    Repeat a down/up pair across each strip of height $h$. Shift alternate
    strips by half a side so their horizontal edges line up. Start one pair
    to the left to cover the left edge. The SVG will crop the extra triangles.
    """)
    return


@app.cell(hide_code=True)
def _(calculate_triangle_vertices, math):
    def calculate_triangle_grid(width, height, side_length):
        strip_height = math.sqrt(3) * side_length / 2
        triangles = []
        for row in range(math.ceil(height / strip_height)):
            top = row * strip_height
            for column in range(-1, math.ceil(width / side_length)):
                x = (2 * column + row % 2) * (side_length / 2)
                triangles.append(calculate_triangle_vertices(x, top, side_length))
                triangles.append(
                    calculate_triangle_vertices(x + side_length / 2, top, side_length, False)
                )
        return triangles

    return (calculate_triangle_grid,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test Step 4
    """)
    return


@app.cell(hide_code=True)
def _(calculate_triangle_grid):
    _triangles = calculate_triangle_grid(7, 5, 2)
    assert len(_triangles) == 30
    assert any(x < 0 for triangle in _triangles for x, _ in triangle)
    assert max(x for triangle in _triangles for x, _ in triangle) >= 7
    assert max(y for triangle in _triangles for _, y in triangle) >= 5
    print("Grid tests passed.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 5 — Sample colours from the image

    The centroid is the average of the three vertices. **Centre pixel** uses
    the pixel containing that point, clamped to the image. **Average RGB**
    samples all in-bounds pixel centres inside the triangle.

    The horizontal slice starts at the tip and widens linearly toward the
    base. For each row, interpolate the left and right edges and check which
    pixel centres $(x+0.5,y+0.5)$ lie between them. If no centres fit, use the
    clamped centroid pixel.
    """)
    return


@app.cell(hide_code=True)
def _(math):
    def sample_triangle_colours(image, triangles, average=True):
        samples = []
        pixels = image.load()
        for vertices in triangles:
            (left, base_y), (right, _), (tip_x, tip_y) = vertices
            colours = []
            if average:
                top = max(0, math.ceil(min(base_y, tip_y) - 0.5))
                bottom = min(image.height - 1, math.floor(max(base_y, tip_y) - 0.5))
                for y in range(top, bottom + 1):
                    fraction = (y + 0.5 - tip_y) / (base_y - tip_y)
                    first = max(0, math.ceil(tip_x + (left - tip_x) * fraction - 0.5))
                    last = min(
                        image.width - 1, math.floor(tip_x + (right - tip_x) * fraction - 0.5)
                    )
                    for x in range(first, last + 1):
                        colours.append(pixels[x, y])

            if not colours:
                x = math.floor((left + right + tip_x) / 3)
                y = math.floor((base_y + base_y + tip_y) / 3)
                x = min(image.width - 1, max(0, x))
                y = min(image.height - 1, max(0, y))
                colours.append(pixels[x, y])

            colour = tuple(
                round(sum(channel) / len(colours)) for channel in zip(*colours, strict=True)
            )
            samples.append((vertices, colour))
        return samples

    return (sample_triangle_colours,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test Step 5
    """)
    return


@app.cell(hide_code=True)
def _(Image, calculate_triangle_vertices, sample_triangle_colours):
    _example = Image.new("RGB", (3, 2), "white")
    _example.putpixel((0, 0), (10, 21, 30))
    _example.putpixel((1, 0), (50, 61, 90))
    _triangle = calculate_triangle_vertices(0, 0, 2)
    assert sample_triangle_colours(_example, [_triangle]) == [(_triangle, (30, 41, 60))]
    assert sample_triangle_colours(_example, [_triangle], average=False) == [
        (_triangle, (50, 61, 90))
    ]
    _small = calculate_triangle_vertices(0, 0, 0.25)
    assert sample_triangle_colours(_example, [_small]) == [(_small, (10, 21, 30))]
    print("Average, centre-pixel and fallback tests passed.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 6 — Create one SVG polygon

    Write the three coordinate pairs and the RGB fill. A stroke in the same
    colour can hide thin rendering seams. Set it to zero to see the fills alone.
    """)
    return


@app.cell(hide_code=True)
def _():
    def create_svg_polygon(vertices, colour, stroke_width=1.2):
        points = " ".join(f"{x:.6f},{y:.6f}" for x, y in vertices)
        red, green, blue = colour
        fill = f"rgb({red},{green},{blue})"
        return (
            f'<polygon points="{points}" fill="{fill}" stroke="{fill}" '
            f'stroke-width="{stroke_width:g}" stroke-linejoin="round"/>'
        )

    return (create_svg_polygon,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test Step 6
    """)
    return


@app.cell(hide_code=True)
def _(ElementTree, calculate_triangle_vertices, create_svg_polygon):
    _polygon = ElementTree.fromstring(
        create_svg_polygon(calculate_triangle_vertices(0, 0, 2), (10, 20, 30), 0)
    )
    assert len(_polygon.attrib["points"].split()) == 3
    assert _polygon.attrib["fill"] == "rgb(10,20,30)"
    assert _polygon.attrib["stroke-width"] == "0"
    print("Polygon tests passed.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 7 — Assemble the SVG document

    The root width, height, and viewBox match the image. The viewport clips
    the parts of the triangles that extend beyond it.
    """)
    return


@app.cell(hide_code=True)
def _():
    def assemble_svg(width, height, polygons):
        header = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        )
        return "\n".join([header, *polygons, "</svg>"])

    return (assemble_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 8 — Generate and display the mosaic

    Combine the sampled triangles into a mosaic. Start with a side length of
    13 pixels, then use the controls below to see how the image changes.
    """)
    return


@app.cell(hide_code=True)
def _(assemble_svg, create_svg_polygon):
    def generate_triangular_mosaic_svg(image, samples, stroke_width=1.2):
        polygons = [
            create_svg_polygon(vertices, colour, stroke_width) for vertices, colour in samples
        ]
        return assemble_svg(image.width, image.height, polygons), len(polygons)

    return (generate_triangular_mosaic_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test Step 8
    """)
    return


@app.cell(hide_code=True)
def _(
    ElementTree,
    Image,
    calculate_triangle_grid,
    generate_triangular_mosaic_svg,
    sample_triangle_colours,
):
    _example = Image.new("RGB", (7, 5), "red")
    _samples = sample_triangle_colours(_example, calculate_triangle_grid(7, 5, 3))
    _svg, _count = generate_triangular_mosaic_svg(_example, _samples)
    _root = ElementTree.fromstring(_svg)
    assert _root.attrib["viewBox"] == "0 0 7 5"
    assert len(_root) == _count > 0
    print("SVG assembly tests passed.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Step 8.1 — Side Length Slider
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    side_length_start_input = mo.ui.number(
        start=1,
        stop=100,
        step=0.5,
        value=2,
        label="Starting side length",
    )

    side_length_end_input = mo.ui.number(
        start=1,
        stop=100,
        step=0.5,
        value=50,
        label="Ending side length",
    )

    side_length_default_input = mo.ui.number(
        start=1,
        stop=100,
        step=0.5,
        value=13,
        label="Default side length",
    )

    mo.vstack(
        [
            mo.md("### Configure the triangle side length"),
            mo.hstack(
                [
                    side_length_start_input,
                    side_length_end_input,
                    side_length_default_input,
                ],
                gap=1,
            ),
        ]
    )
    return side_length_default_input, side_length_end_input, side_length_start_input


@app.cell(hide_code=True)
def _(mo, side_length_default_input, side_length_end_input, side_length_start_input):
    side_length_min = float(side_length_start_input.value or 2)
    side_length_max = float(side_length_end_input.value or 50)
    side_length_default = float(side_length_default_input.value or 13)

    if side_length_min < side_length_max:
        # Keep the default value inside the selected range.
        side_length_default = max(
            side_length_min,
            min(side_length_default, side_length_max),
        )

        side_length_slider = mo.ui.slider(
            start=side_length_min,
            stop=side_length_max,
            step=0.5,
            value=side_length_default,
            label="Triangle side length (pixels)",
            show_value=True,
            full_width=True,
        )

        side_length_slider_output = side_length_slider

    else:
        # Prevent an invalid range from being used.
        side_length_slider = mo.ui.slider(
            start=1,
            stop=100,
            step=0.5,
            value=13,
            label="Triangle side length (pixels)",
            disabled=True,
            show_value=True,
            full_width=True,
        )

        side_length_slider_output = mo.vstack(
            [
                mo.md(
                    "**Invalid range:** the starting side length must be smaller "
                    "than the ending side length."
                ),
                side_length_slider,
            ]
        )

    side_length_slider_output
    return (side_length_slider,)


@app.cell(hide_code=True)
def _(mo):
    stroke_slider = mo.ui.slider(
        0, 3, step=0.1, value=1.2, show_value=True, label="Stroke width (px)"
    )
    sampling_method = mo.ui.dropdown(
        ["Average RGB", "Centre pixel"], value="Average RGB", label="Sampling"
    )
    mo.hstack([stroke_slider, sampling_method], gap=1)
    return sampling_method, stroke_slider


@app.cell(hide_code=True)
def _(
    calculate_triangle_grid,
    image,
    sample_triangle_colours,
    sampling_method,
    side_length_slider,
):
    triangle_samples = []
    if image is not None:
        _triangles = calculate_triangle_grid(image.width, image.height, side_length_slider.value)
        triangle_samples = sample_triangle_colours(
            image, _triangles, average=sampling_method.value == "Average RGB"
        )
    return (triangle_samples,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Step 8.2 — Comparison
    """)
    return


@app.cell(hide_code=True)
def _(
    generate_triangular_mosaic_svg,
    image,
    mo,
    side_length_slider,
    stroke_slider,
    triangle_samples,
):
    comparison_svg = None
    _comparison = mo.md("Upload an image to compare it with the mosaic.")
    if image is not None:
        comparison_svg, triangle_count = generate_triangular_mosaic_svg(
            image, triangle_samples, stroke_slider.value
        )
        _responsive = comparison_svg.replace(
            "<svg ", '<svg style="width:100%;height:auto;display:block;" ', 1
        )
        _comparison = mo.vstack(
            [
                mo.md(
                    f"**Selected side length:** {side_length_slider.value:g} pixels\n\n"
                    f"**Number of triangles:** {triangle_count:,}"
                ),
                mo.hstack(
                    [
                        mo.vstack([mo.md("### Original image"), mo.image(image, width=420)]),
                        mo.vstack([mo.md("### Generated SVG"), mo.Html(_responsive)]),
                    ],
                    gap=1,
                    align="start",
                ),
            ]
        )
    _comparison
    return (comparison_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Step 8.3 — Coverage percentage

    Draw the triangles on an RGB image with Pillow, as in the hexagon notebook.
    Compare exact matches, pixels with a mean RGB error of at most 20, and the
    overall mean RGB error. The score is an estimate from the raster drawing.
    It does not account for the SVG stroke or browser antialiasing.
    """)
    return


@app.cell(hide_code=True)
def _(Image, ImageDraw, np):
    def calculate_mosaic_similarity(image, samples, tolerance=20):
        rendered_image = Image.new("RGB", image.size, "white")
        draw = ImageDraw.Draw(rendered_image)
        for vertices, colour in samples:
            points = [(round(x), round(y)) for x, y in vertices]
            draw.polygon(points, fill=colour)

        source = np.asarray(image, dtype=np.int16)
        rendered = np.asarray(rendered_image, dtype=np.int16)
        errors = np.abs(source - rendered)
        mean_error = float(errors.mean())
        return {
            "rendered_image": rendered_image,
            "exact_match": float(np.all(errors == 0, axis=2).mean() * 100),
            "approximate_match": float((errors.mean(axis=2) <= tolerance).mean() * 100),
            "mean_error": mean_error,
            "colour_similarity": (1 - mean_error / 255) * 100,
        }

    return (calculate_mosaic_similarity,)


@app.cell(hide_code=True)
def _(
    Image,
    calculate_mosaic_similarity,
    calculate_triangle_grid,
    sample_triangle_colours,
):
    _example = Image.new("RGB", (7, 5), (10, 20, 30))
    _samples = sample_triangle_colours(_example, calculate_triangle_grid(7, 5, 3))
    _scores = calculate_mosaic_similarity(_example, _samples)
    assert _scores["exact_match"] == 100
    assert _scores["mean_error"] == 0
    print("Similarity tests passed.")
    return


@app.cell(hide_code=True)
def _(calculate_mosaic_similarity, image, mo, side_length_slider, triangle_samples):
    mosaic_similarity_result = (
        calculate_mosaic_similarity(image, triangle_samples) if image is not None else None
    )

    if mosaic_similarity_result is None:
        similarity_output = mo.md("Upload an image to calculate similarity.")
    else:
        similarity_output = mo.vstack(
            [
                mo.md(
                    f"""
                ### Image similarity results

                **Exact pixel match:** {mosaic_similarity_result["exact_match"]:.2f}%

                **Approximate pixel match:** {mosaic_similarity_result["approximate_match"]:.2f}%

                **Colour similarity score:** {mosaic_similarity_result["colour_similarity"]:.2f}%

                **Mean RGB error:** {mosaic_similarity_result["mean_error"]:.2f} / 255

                **Triangle side length:** {side_length_slider.value} pixels
                """
                ),
                mo.hstack(
                    [
                        mo.vstack(
                            [
                                mo.md("### Original image"),
                                mo.image(image, width=420),
                            ]
                        ),
                        mo.vstack(
                            [
                                mo.md("### Mosaic preview"),
                                mo.image(
                                    mosaic_similarity_result["rendered_image"],
                                    width=420,
                                ),
                            ]
                        ),
                    ],
                    gap=1,
                    align="start",
                ),
            ]
        )

    similarity_output
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Step 8.4 — Side-length evaluation
    """)
    return


@app.cell(hide_code=True)
def _(
    calculate_mosaic_similarity,
    calculate_triangle_grid,
    image,
    sample_triangle_colours,
    sampling_method,
):
    side_length_scan_data = []
    if image is not None:
        for _side in range(8, 20):
            _grid = calculate_triangle_grid(image.width, image.height, _side)
            _samples = sample_triangle_colours(image, _grid, sampling_method.value == "Average RGB")
            _scores = calculate_mosaic_similarity(image, _samples)
            side_length_scan_data.append(
                {
                    "side_length": _side,
                    **{key: value for key, value in _scores.items() if key != "rendered_image"},
                }
            )
        _best = max(side_length_scan_data, key=lambda row: row["colour_similarity"])
        print(
            f"Best side length by colour similarity: {_best['side_length']} pixels "
            f"({_best['colour_similarity']:.2f}%)"
        )
        _reference = next(row for row in side_length_scan_data if row["side_length"] == 13)
        print(f"Side length 13 colour similarity: {_reference['colour_similarity']:.2f}%")
    else:
        print("Upload an image before comparing side lengths.")
    return (side_length_scan_data,)


@app.cell(hide_code=True)
def _(mo, plt, side_length_scan_data):
    if side_length_scan_data:
        side_length_values = [row["side_length"] for row in side_length_scan_data]

        exact_scores = [row["exact_match"] for row in side_length_scan_data]

        approximate_scores = [row["approximate_match"] for row in side_length_scan_data]

        colour_scores = [row["colour_similarity"] for row in side_length_scan_data]

        side_length_chart, side_length_axes = plt.subplots(
            1,
            2,
            figsize=(14, 5),
        )

        # Panel 1: Approximate match and colour similarity.
        side_length_axes[0].plot(
            side_length_values,
            approximate_scores,
            marker="o",
            label="Approximate pixel match",
        )

        side_length_axes[0].plot(
            side_length_values,
            colour_scores,
            marker="s",
            label="Colour similarity",
        )

        side_length_axes[0].axvline(
            x=13,
            linestyle="--",
            label="Reference side length: 13",
        )

        side_length_axes[0].set_title("Approximate Match and Colour Similarity")
        side_length_axes[0].set_xlabel("Triangle side length (pixels)")
        side_length_axes[0].set_ylabel("Score (%)")
        side_length_axes[0].set_xticks(side_length_values)
        side_length_axes[0].set_ylim(
            max(
                0,
                min(min(approximate_scores), min(colour_scores)) - 1,
            ),
            100,
        )
        side_length_axes[0].grid(True, alpha=0.3)
        side_length_axes[0].legend()

        # Panel 2: Exact pixel match.
        side_length_axes[1].plot(
            side_length_values,
            exact_scores,
            marker="o",
            label="Exact pixel match",
        )

        side_length_axes[1].axvline(
            x=13,
            linestyle="--",
            label="Reference side length: 13",
        )

        side_length_axes[1].set_title("Exact Pixel Match")
        side_length_axes[1].set_xlabel("Triangle side length (pixels)")
        side_length_axes[1].set_ylabel("Score (%)")
        side_length_axes[1].set_xticks(side_length_values)
        side_length_axes[1].set_ylim(0, 100)
        side_length_axes[1].grid(True, alpha=0.3)
        side_length_axes[1].legend()

        side_length_chart.tight_layout()
        _chart_output = side_length_chart
    else:
        _chart_output = mo.md("Upload an image to generate the side-length comparison chart.")
    _chart_output
    return


@app.cell(hide_code=True)
def _(mo, side_length_scan_data):
    if side_length_scan_data:
        side_length_results_table = mo.vstack(
            [
                mo.md("### Similarity results for each side length"),
                mo.ui.table(
                    [
                        {
                            "Side length (px)": row["side_length"],
                            "Exact match (%)": round(row["exact_match"], 2),
                            "Approximate match (%)": round(row["approximate_match"], 2),
                            "Colour similarity (%)": round(row["colour_similarity"], 2),
                            "Mean RGB error": round(row["mean_error"], 2),
                        }
                        for row in side_length_scan_data
                    ],
                    selection=None,
                ),
            ]
        )
    else:
        side_length_results_table = mo.md("Upload an image to display the results.")

    side_length_results_table
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 9 — Download the SVG
    """)
    return


@app.cell(hide_code=True)
def _(Path, comparison_svg, mo, side_length_slider, uploaded_file):
    if comparison_svg is not None:
        original_name = Path(uploaded_file.name).stem
        side_length = side_length_slider.value
        download_control = mo.download(
            data=comparison_svg.encode("utf-8"),
            filename=f"{original_name}_side_{side_length:g}px.svg",
            mimetype="image/svg+xml",
            label=f"Download {original_name} — side length {side_length:g}px",
        )
    else:
        download_control = mo.md("Upload an image to enable the SVG download.")
    download_control
    return


if __name__ == "__main__":
    app.run()
