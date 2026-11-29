# PNG2SVG

PNG2SVG turns raster images into SVG mosaics made of flat-top hexagons or equilateral triangles. This Master's project explores tessellation, colour sampling, and test-driven development. The original goal was to turn low-resolution images into scalable wallpaper artwork that can be edited in a vector editor such as Inkscape. Each tile is a solid-colour vector polygon, so tile size controls how much detail the mosaic retains.

[Open the live PNG2SVG Explorer](https://rostomturki.github.io/png2svg/)

## Features

- Generate hexagonal mosaics from images of different dimensions, with a configurable radius and stroke width.
- **Bonus feature** — Generate equilateral triangular mosaics with a configurable side length. Both geometries are available through the CLI, Python API, and Explorer.
- Upload a PNG or JPEG in the Explorer, adjust the geometry and tile size, compare the source with the SVG, and download the result. The hosted Explorer runs in the browser with WebAssembly.
- Explore the geometry and sampling step by step in two Marimo notebooks. Their charts compare rasterized mosaic previews with the original image across a range of tile sizes.

## Install with uv

Use Python 3.12 or newer and run these commands from a terminal with `uv` installed.

```sh
git clone https://github.com/RostomTurki/png2svg.git
cd png2svg
uv sync --locked
```

The default environment includes the package, test tools, and notebook dependencies. Pillow is the package's only runtime dependency.

## Command line

```sh
uv run png2svg --help
uv run png2svg input.png
uv run png2svg input.png --geometry triangle --size 20 --stroke-width 0 -o mosaic.svg
```

| Argument | Meaning | Default |
| --- | --- | --- |
| `INPUT` | Source image path | Required |
| `-o`, `--output` | Destination SVG path | Input path with an `.svg` extension |
| `--geometry` | `hexagon` or `triangle` | `hexagon` |
| `--size` | Hexagon circumradius or triangle side length, in source pixels. Accepts fractional values. | `13` |
| `--stroke-width` | Width of the same-colour outline, in source pixels. Use `0` to disable it. | `1.2` |
| `-h`, `--help` | Show usage and options | |

The CLI prints the output path on success and rejects an output path that refers to the source image.

### Example mosaics

These two conversions use the same 596 × 380 PNG, `assets/image1.png`, so you can open the SVGs side by side and compare the shapes. The local sample directory is Git-ignored. After cloning, substitute a PNG of your own or place your copy of the sample at that path.

```sh
uv run png2svg assets/image1.png --geometry hexagon --size 13 -o hexagon.svg
uv run png2svg assets/image1.png --geometry triangle --size 20 -o triangle.svg
```

| Output | Geometry | Tile size | Polygon count |
| --- | --- | --- | ---: |
| `hexagon.svg` | Hexagon | 13 px radius | 560 |
| `triangle.svg` | Triangle | 20 px side length | 1,342 |

## Python API

Convert a file and get the output path. The file API keeps the `radius` parameter for both geometries. In triangle mode its value is the side length.

```python
from png2svg import convert_png_to_svg

output = convert_png_to_svg(
    "input.png", "mosaic.svg", radius=20, stroke_width=0, geometry="triangle"
)
print(output)
```

Use a Pillow image when you want the SVG text and polygon count in memory.

```python
from PIL import Image
from png2svg import generate_mosaic_svg

with Image.open("input.png") as image:
    svg, count = generate_mosaic_svg(image, geometry="hexagon", size=13)

print(f"{count:,} polygons")
```

`generate_mosaic_svg(None)` returns `(None, 0)`. The package also exposes `generate_hexagonal_mosaic_svg()` and `generate_triangular_mosaic_svg()` for geometry-specific calls.

## Marimo notebooks

Run these from the repository root.

```sh
uv run marimo edit notebooks/notebook.py
uv run marimo edit notebooks/triangle_notebook.py
uv run marimo run notebooks/converter_explorer.py --no-sandbox
```

- [Hexagon experiments](notebooks/notebook.py) develop the grid, sampling, SVG output, and radius comparisons. A follow-up compares the original centre-pixel approach with area sampling and boundary handling.
- [Triangle experiments](notebooks/triangle_notebook.py) develop the triangular grid and compare centre-pixel and average RGB sampling. A side-length scan reports exact and approximate pixel matches, colour similarity, and mean RGB error.
- [Interactive Explorer](notebooks/converter_explorer.py) calls the installed package directly. `--no-sandbox` uses the uv project environment, where the local package is installed. Upload an image to see the SVG update when you switch geometry or change a slider.

## How conversion works

1. Pillow opens the image and the converter normalizes it to RGB.
2. The converter builds a grid over the image. Hexagon columns stagger vertically. Triangle strips alternate upward and downward triangles and shift every other strip by half a side.
3. Each visible tile gets the average RGB colour of the in-bounds pixel centres it contains. A visible tile without a sample takes a representative pixel colour.
4. The converter writes the tiles as SVG polygons. The SVG uses the source dimensions and viewBox, which crop the tiles at the image boundary. Smaller tiles generally retain more detail and produce more polygons.

## Repository structure

```text
.github/workflows/
  tests.yml                  Quality checks on Python 3.12 and 3.13
  deploy-pages.yml            WebAssembly export and GitHub Pages deployment
  publish.yml                 Release-triggered package publishing
notebooks/
  notebook.py                 Hexagon experiments
  triangle_notebook.py        Triangle experiments
  converter_explorer.py       Interactive Explorer
  layouts/                   Saved layout files for the hexagon notebook
src/png2svg/
  __init__.py                Public Python API
  core.py                    Geometry, colour sampling, and SVG conversion
  cli.py                     Command-line interface
tests/
  test_core.py               Geometry, sampling, and SVG tests
  test_cli.py                Argument handling and file conversion tests
pyproject.toml               Project metadata and quality settings
uv.lock                      Locked dependencies
```

## TDD and quality checks

The project follows the Fibonacci Kata's **Red–Green–Refactor** method. Small tests specify expected geometry, pixel colours, viewport coverage, or CLI behaviour. Once a test passes, the implementation can be simplified while the suite continues to protect existing behaviour. The Marimo notebooks let you reproduce small experiments, and the pytest suite checks the production package.

```sh
uv run pytest --cov=src --cov-report=term-missing
uv run mypy src
uv run ruff check .
uv run ruff format --check .
uv build
```

The suite enforces at least **90% statement coverage** for `src/`. Mypy runs in strict mode.

## CI/CD and GitHub Pages

GitHub Actions checks formatting, strict typing, lint, tests, and coverage on Python 3.12 and 3.13. The Pages workflow runs on pushes to `main` or by manual dispatch and follows **Tests → Build → Deploy**. Marimo exports the Explorer and generates a wheel for the local package. The workflow checks that the HTML, frontend assets, and wheel exist before uploading the Pages artifact. The browser runs the converter with Pyodide and Pillow. A separate release workflow builds and publishes the package after the same quality checks.

To preview the WASM export locally:

```sh
uv run marimo check notebooks/converter_explorer.py --select MW --strict
uv run marimo export html-wasm notebooks/converter_explorer.py -o site --mode run --no-sandbox
uv run python -m http.server -d site
```

Open `http://localhost:8000/` and try a conversion. The generated `site/` directory is ignored by Git.
