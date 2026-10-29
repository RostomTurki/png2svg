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


@app.cell
def _(mo):
    image_file = mo.ui.file(
        filetypes=[".png", ".jpg", ".jpeg"],
        kind="area",
        label="Upload a PNG or JPG image",
    )
    image_file
    return (image_file,)


@app.cell
def _(Image, image_file, io, mo):
    if image_file.value:
        uploaded_file = image_file.value[0]

        image = Image.open(io.BytesIO(uploaded_file.contents)).convert("RGB")

        result = mo.vstack(
            [
                mo.md(
                    f"**File name:** "
                    f"`{getattr(uploaded_file, 'name', 'Uploaded image')}`"
                ),
                mo.md(f"**Dimensions:** {image.width} × {image.height} pixels"),
                mo.image(image, width=600),
            ]
        )
    else:
        image = None
        result = mo.md("Upload an image to see its preview.")

    result
    return (image,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 3 — Calculate the vertices of one hexagon
    """)
    return


@app.cell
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


@app.cell
def _(calculate_hexagon_vertices, math):
    def test_calculate_hexagon_vertices():
        test_vertices = calculate_hexagon_vertices(100, 100, 10)

        assert len(test_vertices) == 6

        for vertex_x, vertex_y in test_vertices:
            distance = math.sqrt(
                (vertex_x - 100) ** 2
                + (vertex_y - 100) ** 2
            )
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


@app.cell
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


@app.cell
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


@app.function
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


@app.cell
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


@app.function
def create_svg_polygon(vertices, colour):
    """Create an SVG polygon without visible gaps between hexagons."""

    points = " ".join(
        f"{x:.6f},{y:.6f}"
        for x, y in vertices
    )

    red, green, blue = colour
    fill = f"rgb({red},{green},{blue})"

    return (
        f'<polygon points="{points}" '
        f'fill="{fill}" '
        f'stroke="{fill}" '
        f'stroke-width="1.2" '
        f'stroke-linejoin="round"/>'
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 6
    """)
    return


@app.cell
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


@app.function
def assemble_svg(width, height, polygons):
    """Combine polygon elements into a complete SVG document."""
    header = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
    )

    return "\n".join([
        header,
        *polygons,
        "</svg>",
    ])


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Test Step 7
    """)
    return


@app.cell
def _():
    def test_assemble_svg():
        test_svg = assemble_svg(
            100,
            80,
            ['<polygon points="0,0 10,0 5,10" fill="red"/>'],
        )

        assert '<svg ' in test_svg
        assert 'width="100" height="80"' in test_svg
        assert '<polygon ' in test_svg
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


@app.cell
def _(calculate_hexagon_centres, calculate_hexagon_vertices):
    def generate_hexagonal_mosaic_svg(image, radius):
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


@app.cell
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


@app.cell
def _(mo):
    radius_slider = mo.ui.slider(
        start=2,
        stop=20,
        step=1,
        value=13,
        label="Hexagon radius (pixels)",
        show_value=True,
        full_width=True,
    )

    radius_slider
    return (radius_slider,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ####Step 8.2 — Comparison
    """)
    return


@app.cell(hide_code=True)
def _(generate_hexagonal_mosaic_svg, image, mo, radius_slider):
    comparison_svg, comparison_hexagon_count = (
        generate_hexagonal_mosaic_svg(
            image,
            radius_slider.value,
        )
    )

    if image is not None and comparison_svg is not None:
        responsive_svg = comparison_svg.replace(
            "<svg ",
            '<svg style="width:100%;height:auto;display:block;" ',
            1,
        )

        original_panel = mo.vstack([
            mo.md("### Original image"),
            mo.image(image, width=420),
        ])

        mosaic_panel = mo.vstack([
            mo.md("### Generated SVG"),
            mo.Html(responsive_svg),
        ])

        comparison_result = mo.vstack([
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
        ])
    else:
        comparison_result = mo.md(
            "Upload an image to compare the original "
            "with the generated hexagonal mosaic."
        )

    comparison_result
    return (comparison_svg,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Step 9 — Download the SVG
    """)
    return


@app.cell
def _(comparison_svg, mo, radius_slider):
    if comparison_svg is not None:
        download_control = mo.download(
            data=comparison_svg.encode("utf-8"),
            filename=f"hexagonal_mosaic_r{radius_slider.value}.svg",
            mimetype="image/svg+xml",
            label=f"Download SVG — radius {radius_slider.value}",
        )
    else:
        download_control = mo.md(
    
            "Upload an image to enable the SVG download."
        )

    download_control
    return


@app.cell
def _():
    ###Test Step 9
    return


@app.cell
def _(comparison_svg, radius_slider):
    def test_svg_download_data():
        if comparison_svg is None:
            print("Upload an image before testing Step 9.")
            return

        test_filename = (
            f"hexagonal_mosaic_r{radius_slider.value}.svg"
        )

        assert test_filename.endswith(".svg")
        assert comparison_svg.startswith("<svg ")
        assert comparison_svg.endswith("</svg>")
        assert "<polygon " in comparison_svg

        print(
            f"Step 9 tests passed. Ready to download: "
            f"{test_filename}"
        )


    test_svg_download_data()
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
