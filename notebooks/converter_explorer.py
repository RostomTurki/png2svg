# /// script
# dependencies = ["pillow==12.2.0"]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    from io import BytesIO
    from pathlib import Path

    import marimo as mo
    from PIL import Image

    from png2svg import generate_mosaic_svg

    return BytesIO, Image, Path, generate_mosaic_svg, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # PNG to SVG — Mosaic Explorer

    Upload a PNG or JPG to create a hexagonal or triangular SVG mosaic.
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
def _(BytesIO, Image, image_file):
    image = None
    image_name = ""
    upload_error = ""
    if image_file.value:
        _upload = image_file.value[0]
        try:
            with Image.open(BytesIO(_upload.contents)) as _source:
                image = _source.copy()
            image_name = _upload.name
        except (OSError, Image.DecompressionBombError):
            upload_error = "This file could not be opened. Choose a readable PNG or JPG."
    return image, image_name, upload_error


@app.cell(hide_code=True)
def _(mo):
    geometry = mo.ui.radio(
        {"Hexagon": "hexagon", "Triangle": "triangle"},
        value="Hexagon",
        label="Geometry",
        inline=True,
    )
    size = mo.ui.slider(2, 100, step=0.5, value=13, show_value=True, full_width=True)
    stroke_width = mo.ui.slider(
        0, 3, step=0.1, value=1.2, show_value=True, label="Stroke width (px)"
    )
    return geometry, size, stroke_width


@app.cell(hide_code=True)
def _(geometry, mo, size, stroke_width):
    _size_label = "Side length (px)" if geometry.value == "triangle" else "Radius (px)"
    mo.vstack(
        [
            mo.hstack([geometry, stroke_width], gap=1, align="start"),
            mo.vstack([mo.md(f"**{_size_label}**"), size]),
        ]
    )
    return


@app.cell(hide_code=True)
def _(generate_mosaic_svg, geometry, image, size, stroke_width):
    svg = None
    polygon_count = 0
    conversion_error = ""
    if image is not None:
        try:
            svg, polygon_count = generate_mosaic_svg(
                image,
                geometry=geometry.value,
                size=size.value,
                stroke_width=stroke_width.value,
            )
        except ValueError as _error:
            conversion_error = str(_error)
    return conversion_error, polygon_count, svg


@app.cell(hide_code=True)
def _(conversion_error, image, image_name, mo, polygon_count, svg, upload_error):
    if image is None:
        _preview = (
            mo.plain_text(upload_error) if upload_error else mo.md("Upload an image to begin.")
        )
    else:
        _original = mo.vstack(
            [mo.md("### Original image"), mo.plain_text(image_name), mo.image(image, width=420)]
        )
        if svg is None:
            _result = mo.plain_text(f"Could not generate the SVG. {conversion_error}")
        else:
            _responsive_svg = svg.replace(
                "<svg ", '<svg style="width:100%;height:auto;display:block;" ', 1
            )
            _result = mo.Html(_responsive_svg)
        _summary = f"**Dimensions:** {image.width} × {image.height} pixels"
        if svg is not None:
            _summary += f"\n\n**Polygons:** {polygon_count:,}"
        _preview = mo.vstack(
            [
                mo.md(_summary),
                mo.hstack(
                    [_original, mo.vstack([mo.md("### Generated SVG"), _result])],
                    widths="equal",
                    gap=1,
                    align="start",
                ),
            ]
        )
    _preview
    return


@app.cell(hide_code=True)
def _(Path, geometry, image_name, mo, size, svg):
    _download = None
    if svg is not None:
        _download = mo.download(
            data=svg.encode("utf-8"),
            filename=f"{Path(image_name).stem}_{geometry.value}_{size.value:g}px.svg",
            mimetype="image/svg+xml",
            label="Download SVG",
        )
    _download
    return


if __name__ == "__main__":
    app.run()
