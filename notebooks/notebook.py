import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import io
    import math

    import marimo as mo
    from PIL import Image

    return Image, io, math, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # PNG to SVG — Hexagonal Mosaic Explorer

    Upload an image and convert it into a vector mosaic made of
    coloured hexagons.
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
    uploaded_file = None
    if image_file.value:
        uploaded_file = image_file.value[0]

        try:
            with Image.open(io.BytesIO(uploaded_file.contents)) as _source:
                image = _source.convert("RGB")
        except (OSError, Image.DecompressionBombError):
            result = mo.md("This file could not be opened as an image.")
        else:
            result = mo.vstack(
                [
                    mo.md(f"**File name:** `{uploaded_file.name}`"),
                    mo.md(f"**Dimensions:** {image.width} × {image.height} pixels"),
                    mo.image(image, width=600),
                ]
            )
    else:
        result = mo.md("Upload an image to see its preview.")

    result
    return image, uploaded_file


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 3 — Calculate the vertices of one hexagon
    """)
    return


@app.cell(hide_code=True)
def _(math):
    def calculate_hexagon_vertices(x, y, radius):
        """Return the six vertices of a flat-top hexagon."""
        vertices = []

        for corner in range(6):
            angle = math.radians(60 * corner)

            vertex_x = x + radius * math.cos(angle)
            vertex_y = y + radius * math.sin(angle)

            vertices.append((vertex_x, vertex_y))

        return vertices

    return (calculate_hexagon_vertices,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test step 3
    """)
    return


@app.cell(hide_code=True)
def _(calculate_hexagon_vertices, math):
    def test_calculate_hexagon_vertices():
        test_vertices = calculate_hexagon_vertices(100, 100, 10)

        assert len(test_vertices) == 6

        for vertex_x, vertex_y in test_vertices:
            distance = math.sqrt((vertex_x - 100) ** 2 + (vertex_y - 100) ** 2)
            assert math.isclose(distance, 10, abs_tol=1e-9)

        print("Step 3 tests passed.")

    test_calculate_hexagon_vertices()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 4 — Calculate the centres of all hexagons
    """)
    return


@app.cell(hide_code=True)
def _(math):
    def calculate_hexagon_centres(width, height, radius):
        """Return hexagon centres covering the entire rectangular canvas."""

        horizontal_step = 1.5 * radius
        vertical_step = math.sqrt(3) * radius

        centres = []

        column = 0
        x = 0.0

        # Extend columns beyond the right edge.
        while x < width + radius:
            # Start above the canvas to cover the top edge.
            y = -vertical_step

            # Stagger alternate columns vertically.
            if column % 2 == 1:
                y += vertical_step / 2

            # Extend rows beyond the bottom edge.
            while y < height + vertical_step:
                centres.append((x, y))
                y += vertical_step

            x += horizontal_step
            column += 1

        return centres

    return (calculate_hexagon_centres,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test step 4
    """)
    return


@app.cell(hide_code=True)
def _(calculate_hexagon_centres):
    def test_calculate_hexagon_centres():
        width = 900
        height = 506
        radius = 13

        centres = calculate_hexagon_centres(
            width,
            height,
            radius,
        )

        assert len(centres) > 0

        # The grid includes a centre at the top-left corner.
        assert (0.0, 0.0) in centres

        # The grid extends above and below the canvas.
        assert any(y < 0 for x, y in centres)
        assert any(y > height for x, y in centres)

        # At least one hexagon reaches beyond the right edge.
        assert max(x for x, y in centres) + radius >= width

        print("Step 4 tests passed.")

    test_calculate_hexagon_centres()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 5 — Sample colours from the image
    """)
    return


@app.function(hide_code=True)
def sample_hexagon_colours(image, centres):
    """Associate each hexagon centre with its sampled RGB colour."""
    samples = []

    for x, y in centres:
        pixel_x = round(x)
        pixel_y = round(y)

        # Keep pixel coordinates within the image.
        pixel_x = max(0, min(pixel_x, image.width - 1))
        pixel_y = max(0, min(pixel_y, image.height - 1))

        red, green, blue = image.getpixel((pixel_x, pixel_y))

        samples.append((x, y, (red, green, blue)))

    return samples


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 5
    """)
    return


@app.cell(hide_code=True)
def _(Image):
    def test_sample_hexagon_colours():
        test_image = Image.new("RGB", (10, 10), (255, 0, 0))
        test_centres = [(5, 5), (2, 2)]

        test_samples = sample_hexagon_colours(
            test_image,
            test_centres,
        )

        assert len(test_samples) == 2
        assert test_samples[0] == (5, 5, (255, 0, 0))
        assert test_samples[1] == (2, 2, (255, 0, 0))

        print("Step 5 tests passed.")

    test_sample_hexagon_colours()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 6 — Create one SVG polygon
    """)
    return


@app.function(hide_code=True)
def create_svg_polygon(vertices, colour, stroke_width=1.2):
    """Create an SVG polygon without visible gaps between hexagons."""

    points = " ".join(f"{x:.6f},{y:.6f}" for x, y in vertices)

    red, green, blue = colour
    fill = f"rgb({red},{green},{blue})"

    return (
        f'<polygon points="{points}" '
        f'fill="{fill}" '
        f'stroke="{fill}" '
        f'stroke-width="{stroke_width:g}" '
        f'stroke-linejoin="round"/>'
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 6
    """)
    return


@app.cell(hide_code=True)
def _(calculate_hexagon_vertices):
    def test_create_svg_polygon():
        test_vertices = calculate_hexagon_vertices(20, 20, 10)

        test_polygon = create_svg_polygon(
            test_vertices,
            (255, 0, 0),
        )

        assert 'fill="rgb(255,0,0)"' in test_polygon
        assert 'stroke="rgb(255,0,0)"' in test_polygon
        assert 'stroke-width="1.2"' in test_polygon

        print("Step 6 tests passed.")

    test_create_svg_polygon()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 7 — Assemble the SVG document
    """)
    return


@app.function(hide_code=True)
def assemble_svg(width, height, polygons):
    """Combine polygon elements into a complete SVG document."""
    header = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
    )

    return "\n".join(
        [
            header,
            *polygons,
            "</svg>",
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 7
    """)
    return


@app.cell(hide_code=True)
def _():
    def test_assemble_svg():
        test_svg = assemble_svg(
            100,
            80,
            ['<polygon points="0,0 10,0 5,10" fill="red"/>'],
        )

        assert "<svg " in test_svg
        assert 'width="100" height="80"' in test_svg
        assert "<polygon " in test_svg
        assert test_svg.endswith("</svg>")

        print("Step 7 tests passed.")

    test_assemble_svg()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 8 — Generate and display the mosaic
    """)
    return


@app.cell(hide_code=True)
def _(calculate_hexagon_centres, calculate_hexagon_vertices):
    def generate_hexagonal_mosaic_svg(image, radius, stroke_width=1.2):
        """Generate an SVG mosaic for a given hexagon radius."""

        if image is None:
            return None, 0

        grid_centres = calculate_hexagon_centres(
            image.width,
            image.height,
            radius,
        )

        colour_samples = sample_hexagon_colours(
            image,
            grid_centres,
        )

        svg_polygons = []

        for x, y, colour in colour_samples:
            vertices = calculate_hexagon_vertices(
                x,
                y,
                radius,
            )

            polygon = create_svg_polygon(
                vertices,
                colour,
                stroke_width,
            )

            svg_polygons.append(polygon)

        svg_content = assemble_svg(
            image.width,
            image.height,
            svg_polygons,
        )

        return svg_content, len(svg_polygons)

    return (generate_hexagonal_mosaic_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 8
    """)
    return


@app.cell(hide_code=True)
def _(Image, generate_hexagonal_mosaic_svg):
    def test_generate_mosaic():
        test_image = Image.new(
            "RGB",
            (120, 80),
            (255, 0, 0),
        )

        test_svg, hexagon_count = generate_hexagonal_mosaic_svg(
            test_image,
            13,
        )

        assert test_svg is not None
        assert test_svg.startswith("<svg ")
        assert test_svg.endswith("</svg>")
        assert "<polygon " in test_svg
        assert hexagon_count > 0

        print("Step 8 tests passed.")

    test_generate_mosaic()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ####Step 8.1 — Radius Slider
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    radius_start_input = mo.ui.number(
        start=1,
        stop=100,
        step=1,
        value=2,
        label="Starting radius",
    )

    radius_end_input = mo.ui.number(
        start=1,
        stop=100,
        step=1,
        value=50,
        label="Ending radius",
    )

    radius_default_input = mo.ui.number(
        start=1,
        stop=100,
        step=1,
        value=13,
        label="Default radius",
    )

    mo.vstack(
        [
            mo.md("### Configure the hexagon radius"),
            mo.hstack(
                [
                    radius_start_input,
                    radius_end_input,
                    radius_default_input,
                ],
                gap=1,
            ),
        ]
    )
    return radius_default_input, radius_end_input, radius_start_input


@app.cell(hide_code=True)
def _(mo, radius_default_input, radius_end_input, radius_start_input):
    radius_min = int(radius_start_input.value)
    radius_max = int(radius_end_input.value)
    radius_default = int(radius_default_input.value)

    if radius_min < radius_max:
        # Keep the default value inside the selected range.
        radius_default = max(
            radius_min,
            min(radius_default, radius_max),
        )

        radius_slider = mo.ui.slider(
            start=radius_min,
            stop=radius_max,
            step=1,
            value=radius_default,
            label="Hexagon radius (pixels)",
            show_value=True,
            full_width=True,
        )

        radius_slider_output = radius_slider

    else:
        # Prevent an invalid range from being used.
        radius_slider = mo.ui.slider(
            start=1,
            stop=2,
            step=1,
            value=1,
            label="Hexagon radius (pixels)",
            disabled=True,
            show_value=True,
            full_width=True,
        )

        radius_slider_output = mo.vstack(
            [
                mo.md(
                    "**Invalid range:** the starting radius must be smaller than the ending radius."
                ),
                radius_slider,
            ]
        )

    radius_slider_output
    return (radius_slider,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ####Step 8.2 — Comparison
    """)
    return


@app.cell(hide_code=True)
def _(generate_hexagonal_mosaic_svg, image, mo, radius_slider):
    comparison_svg, comparison_hexagon_count = generate_hexagonal_mosaic_svg(
        image,
        radius_slider.value,
    )

    if image is not None and comparison_svg is not None:
        responsive_svg = comparison_svg.replace(
            "<svg ",
            '<svg style="width:100%;height:auto;display:block;" ',
            1,
        )

        original_panel = mo.vstack(
            [
                mo.md("### Original image"),
                mo.image(image, width=420),
            ]
        )

        mosaic_panel = mo.vstack(
            [
                mo.md("### Generated SVG"),
                mo.Html(responsive_svg),
            ]
        )

        comparison_result = mo.vstack(
            [
                mo.md(
                    f"**Selected radius:** {radius_slider.value} pixels\n\n"
                    f"**Number of hexagons:** "
                    f"{comparison_hexagon_count:,}"
                ),
                mo.hstack(
                    [original_panel, mosaic_panel],
                    gap=1,
                    align="start",
                ),
            ]
        )
    else:
        comparison_result = mo.md(
            "Upload an image to compare the original with the generated hexagonal mosaic."
        )

    comparison_result
    return (comparison_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ####step 8.3 - Coverage percentage
    """)
    return


@app.cell
def _():
    import numpy as np
    from PIL import ImageDraw

    return ImageDraw, np


@app.cell(hide_code=True)
def _(Image, ImageDraw, calculate_hexagon_centres, calculate_hexagon_vertices):
    def render_hexagonal_mosaic(image, radius):
        """Render a raster preview using the SVG mosaic geometry."""

        if image is None:
            return None

        mosaic = Image.new(
            "RGB",
            image.size,
            (255, 255, 255),
        )

        draw = ImageDraw.Draw(mosaic)

        centres = calculate_hexagon_centres(
            image.width,
            image.height,
            radius,
        )

        colour_samples = sample_hexagon_colours(
            image,
            centres,
        )

        for x, y, colour in colour_samples:
            vertices = calculate_hexagon_vertices(
                x,
                y,
                radius,
            )

            points = [(round(vertex_x), round(vertex_y)) for vertex_x, vertex_y in vertices]

            draw.polygon(
                points,
                fill=colour,
                outline=colour,
                width=2,
            )

        return mosaic

    return (render_hexagonal_mosaic,)


@app.cell(hide_code=True)
def _(np, render_hexagonal_mosaic):
    def calculate_mosaic_similarity(
        source_image,
        radius,
        tolerance=20,
    ):
        """Compare the original image with the raster mosaic preview."""

        if source_image is None:
            return None

        rendered_image = render_hexagonal_mosaic(
            source_image,
            radius,
        )

        source_array = np.asarray(
            source_image.convert("RGB"),
            dtype=np.int16,
        )

        rendered_array = np.asarray(
            rendered_image,
            dtype=np.int16,
        )

        pixel_errors = np.abs(source_array - rendered_array)

        # Percentage of pixels with identical RGB values.
        exact_pixels = np.all(
            pixel_errors == 0,
            axis=2,
        )

        exact_match = float(np.mean(exact_pixels) * 100)

        # Percentage of pixels with an average RGB error <= tolerance.
        average_pixel_error = np.mean(
            pixel_errors,
            axis=2,
        )

        approximate_pixels = average_pixel_error <= tolerance

        approximate_match = float(np.mean(approximate_pixels) * 100)

        # Average absolute error across all RGB channels.
        mean_error = float(np.mean(pixel_errors))

        colour_similarity = (1 - mean_error / 255) * 100

        return {
            "rendered_image": rendered_image,
            "exact_match": exact_match,
            "approximate_match": approximate_match,
            "mean_error": mean_error,
            "colour_similarity": colour_similarity,
        }

    print("Similarity functions defined successfully.")
    return (calculate_mosaic_similarity,)


@app.cell(hide_code=True)
def _(calculate_mosaic_similarity, image, mo, radius_slider):
    mosaic_similarity_result = calculate_mosaic_similarity(
        image,
        radius_slider.value,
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

                **Hexagon radius:** {radius_slider.value} pixels
                """
                ),
                mo.hstack(
                    [
                        mo.vstack(
                            [
                                mo.md("### Original PNG"),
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
    ####Step 8.4 - Radius evaluation
    """)
    return


@app.cell(hide_code=True)
def _(calculate_mosaic_similarity, image):
    radius_scan_data = []

    if image is not None:
        for radius in range(8, 20):
            scores = calculate_mosaic_similarity(
                image,
                radius,
            )

            radius_scan_data.append(
                {
                    "radius": radius,
                    "exact_match": scores["exact_match"],
                    "approximate_match": scores["approximate_match"],
                    "colour_similarity": scores["colour_similarity"],
                    "mean_error": scores["mean_error"],
                }
            )

        best_radius_by_colour = max(
            radius_scan_data,
            key=lambda row: row["colour_similarity"],
        )

        selected_radius_scores = next(row for row in radius_scan_data if row["radius"] == 13)

        print(
            f"Best radius by colour similarity: "
            f"{best_radius_by_colour['radius']} pixels "
            f"({best_radius_by_colour['colour_similarity']:.2f}%)"
        )

        print(f"Radius 13 colour similarity: {selected_radius_scores['colour_similarity']:.2f}%")
    else:
        print("Upload an image before comparing radii.")
    return (radius_scan_data,)


@app.cell(hide_code=True)
def _(mo, radius_scan_data):
    import matplotlib.pyplot as plt

    if radius_scan_data:
        radius_values = [row["radius"] for row in radius_scan_data]

        exact_scores = [row["exact_match"] for row in radius_scan_data]

        approximate_scores = [row["approximate_match"] for row in radius_scan_data]

        colour_scores = [row["colour_similarity"] for row in radius_scan_data]

        radius_chart, radius_axes = plt.subplots(
            1,
            2,
            figsize=(14, 5),
        )

        # Panel 1: Approximate match and colour similarity.
        radius_axes[0].plot(
            radius_values,
            approximate_scores,
            marker="o",
            label="Approximate pixel match",
        )

        radius_axes[0].plot(
            radius_values,
            colour_scores,
            marker="s",
            label="Colour similarity",
        )

        radius_axes[0].axvline(
            x=13,
            linestyle="--",
            label="Selected radius: 13",
        )

        radius_axes[0].set_title("Approximate Match and Colour Similarity")
        radius_axes[0].set_xlabel("Hexagon radius (pixels)")
        radius_axes[0].set_ylabel("Score (%)")
        radius_axes[0].set_xticks(radius_values)
        radius_axes[0].set_ylim(
            max(
                0,
                min(min(approximate_scores), min(colour_scores)) - 1,
            ),
            100,
        )
        radius_axes[0].grid(True, alpha=0.3)
        radius_axes[0].legend()

        # Panel 2: Exact pixel match.
        radius_axes[1].plot(
            radius_values,
            exact_scores,
            marker="o",
            label="Exact pixel match",
        )

        radius_axes[1].axvline(
            x=13,
            linestyle="--",
            label="Selected radius: 13",
        )

        radius_axes[1].set_title("Exact Pixel Match")
        radius_axes[1].set_xlabel("Hexagon radius (pixels)")
        radius_axes[1].set_ylabel("Score (%)")
        radius_axes[1].set_xticks(radius_values)
        radius_axes[1].set_ylim(0, 100)
        radius_axes[1].grid(True, alpha=0.3)
        radius_axes[1].legend()

        radius_chart.tight_layout()
        _chart_output = radius_chart
    else:
        _chart_output = mo.md("Upload an image to generate the radius comparison chart.")
    _chart_output
    return


@app.cell(hide_code=True)
def _(mo, radius_scan_data):
    if radius_scan_data:
        radius_results_table = mo.vstack(
            [
                mo.md("### Similarity results for each radius"),
                mo.ui.table(
                    [
                        {
                            "Radius (px)": row["radius"],
                            "Exact match (%)": round(row["exact_match"], 2),
                            "Approximate match (%)": round(row["approximate_match"], 2),
                            "Colour similarity (%)": round(row["colour_similarity"], 2),
                            "Mean RGB error": round(row["mean_error"], 2),
                        }
                        for row in radius_scan_data
                    ],
                    selection=None,
                ),
            ]
        )
    else:
        radius_results_table = mo.md("Upload an image to display the results.")

    radius_results_table
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 9 — Download the SVG
    """)
    return


@app.cell(hide_code=True)
def _(comparison_svg, mo, radius_slider, uploaded_file):
    from pathlib import Path

    if comparison_svg is not None:
        original_name = Path(uploaded_file.name).stem

        download_control = mo.download(
            data=comparison_svg.encode("utf-8"),
            filename=(f"{original_name}_radius_{radius_slider.value}px.svg"),
            mimetype="image/svg+xml",
            label=f"Download {original_name} — radius {radius_slider.value}px",
        )
    else:
        download_control = mo.md("Upload an image to enable the SVG download.")

    download_control
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 9
    """)
    return


@app.cell(hide_code=True)
def _(comparison_svg, radius_slider):
    def test_svg_download_data():
        if comparison_svg is None:
            print("Upload an image before testing Step 9.")
            return

        test_filename = f"hexagonal_mosaic_r{radius_slider.value}.svg"

        assert test_filename.endswith(".svg")
        assert comparison_svg.startswith("<svg ")
        assert comparison_svg.endswith("</svg>")
        assert "<polygon " in comparison_svg

        print(f"Step 9 tests passed. Ready to download: {test_filename}")

    test_svg_download_data()
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Follow-up experiment — image dimensions, colour averages and edges

    This experiment was added after the package implementation. The original
    steps above still use one rounded and clamped centre pixel per hexagon.

    A flat-top grid can cover any rectangle by extending its staggered columns
    beyond the canvas. With radius $r$, a horizontal slice at distance $d$
    from the centre has half-width $r-d/\sqrt{3}$ for
    $d\leq\sqrt{3}r/2$. This lets us test both pixel centres and whether a tile
    intersects the canvas. A visible sliver can contain no pixel centres, so
    it takes the colour of the pixel nearest the tile centre.

    Try a narrow canvas or a 1×1 image at radius 0.5. The zero-width stroke
    lets you inspect the fills directly. The SVG viewport crops the partial tiles.
    """)
    return


@app.cell
def _(mo):
    follow_width = mo.ui.slider(1, 30, value=9, label="Width")
    follow_height = mo.ui.slider(1, 30, value=5, label="Height")
    follow_radius = mo.ui.slider(0.5, 12, step=0.25, value=2.5, label="Radius")
    mo.hstack([follow_width, follow_height, follow_radius])
    return follow_height, follow_radius, follow_width


@app.cell
def _(calculate_hexagon_centres, calculate_hexagon_vertices, math):
    def area_sampled_hexagons(image, radius):
        """Small-canvas version of the sampling experiment."""
        tiles = []
        fallback_count = 0
        for x, y in calculate_hexagon_centres(image.width, image.height, radius):
            nearest_x = min(image.width, max(0, x))
            nearest_y = min(image.height, max(0, y))
            half_height = math.sqrt(3) * radius / 2
            dy = abs(nearest_y - y)
            if dy >= half_height or abs(nearest_x - x) >= radius - dy / math.sqrt(3):
                continue

            samples = []
            for py in range(image.height):
                dy = abs(py + 0.5 - y)
                if dy <= half_height:
                    for px in range(image.width):
                        if abs(px + 0.5 - x) <= radius - dy / math.sqrt(3):
                            samples.append(image.getpixel((px, py)))

            if not samples:
                px = min(image.width - 1, math.floor(nearest_x))
                py = min(image.height - 1, math.floor(nearest_y))
                samples.append(image.getpixel((px, py)))
                fallback_count += 1
            colour = tuple(
                round(sum(channel) / len(samples)) for channel in zip(*samples, strict=True)
            )
            tiles.append((calculate_hexagon_vertices(x, y, radius), colour))
        return tiles, fallback_count

    return (area_sampled_hexagons,)


@app.cell
def _(Image, area_sampled_hexagons):
    _tiny = Image.new("RGB", (1, 1), (12, 34, 56))
    _tiles, _fallbacks = area_sampled_hexagons(_tiny, 0.5)
    assert len(_tiles) == 4 and _fallbacks == 3
    assert all(colour == (12, 34, 56) for _, colour in _tiles)
    return


@app.cell
def _(
    Image,
    area_sampled_hexagons,
    follow_height,
    follow_radius,
    follow_width,
    generate_hexagonal_mosaic_svg,
    mo,
):
    from png2svg import generate_hexagonal_mosaic_svg as package_hexagons

    _canvas = Image.new("RGB", (follow_width.value, follow_height.value))
    for _y in range(_canvas.height):
        for _x in range(_canvas.width):
            _canvas.putpixel((_x, _y), (255 * (_x % 2), 255 * (_y % 2), 255 * ((_x + _y) % 2)))
    _radius = follow_radius.value
    _before, _ = generate_hexagonal_mosaic_svg(_canvas, _radius, stroke_width=0)
    _panels = [
        mo.vstack(
            [
                mo.md("Original centre sampling"),
                mo.Html(_before.replace("<svg ", '<svg style="width:100%;height:auto" ', 1)),
            ]
        )
    ]
    for _trial in (_radius, _radius * 2):
        _tiles, _fallbacks = area_sampled_hexagons(_canvas, _trial)
        _svg = assemble_svg(
            _canvas.width,
            _canvas.height,
            [create_svg_polygon(v, c, stroke_width=0) for v, c in _tiles],
        )
        _package_svg, _package_count = package_hexagons(_canvas, _trial, stroke_width=0)
        _panels.append(
            mo.vstack(
                [
                    mo.md(
                        f"**Radius {_trial:g}** · {len(_tiles)} tiles · "
                        f"{_fallbacks} fallback colours"
                    ),
                    mo.Html(_svg.replace("<svg ", '<svg style="width:100%;height:auto" ', 1)),
                    mo.md(f"Package reference · {_package_count} tiles"),
                    mo.Html(
                        _package_svg.replace("<svg ", '<svg style="width:100%;height:auto" ', 1)
                    ),
                ]
            )
        )
    mo.hstack(_panels, widths="equal", align="start")
    return


if __name__ == "__main__":
    app.run()
