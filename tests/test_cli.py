"""Tests for the installed command's parser and conversion adapter."""

from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import Image

from png2svg import main as package_main
from png2svg.cli import build_parser, main
from png2svg.core import generate_hexagonal_mosaic_svg


@pytest.fixture
def source_png(tmp_path: Path) -> Path:
    source = tmp_path / "source image.png"
    Image.new("RGB", (11, 7), (12, 34, 56)).save(source)
    return source


def test_parser_defaults() -> None:
    args = build_parser().parse_args(["source image.png"])

    assert args.input == Path("source image.png")
    assert args.output is None
    assert args.geometry == "hexagon"
    assert args.size == 13
    assert args.stroke_width == 1.2


@pytest.mark.parametrize("output_flag", ["-o", "--output"])
def test_parser_custom_options(output_flag: str) -> None:
    args = build_parser().parse_args(
        ["source.png", output_flag, "wallpaper.svg", "--size", "2.5", "--stroke-width", "0"]
    )

    assert args.output == Path("wallpaper.svg")
    assert args.size == 2.5
    assert args.stroke_width == 0


def test_main_converts_to_default_output(
    source_png: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["png2svg", str(source_png)])

    main()

    output = source_png.with_suffix(".svg")
    root = ElementTree.parse(output).getroot()
    assert root.attrib["viewBox"] == "0 0 11 7"
    assert root[0].attrib["stroke-width"] == "1.2"
    assert capsys.readouterr().out == f"{output}\n"


def test_main_converts_with_custom_options(
    source_png: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    output = source_png.with_name("wallpaper.svg")
    monkeypatch.setattr(
        "sys.argv",
        ["png2svg", str(source_png), "-o", str(output), "--size", "2.5", "--stroke-width", "0"],
    )

    main()

    with Image.open(source_png) as image:
        expected, _ = generate_hexagonal_mosaic_svg(image, radius=2.5, stroke_width=0)
    assert output.read_text(encoding="utf-8") == expected
    assert capsys.readouterr().out == f"{output}\n"


def test_main_requires_input(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["png2svg"])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 2
    assert "INPUT" in capsys.readouterr().err


@pytest.mark.parametrize(("geometry", "vertices"), [("hexagon", 6), ("triangle", 3)])
def test_main_accepts_explicit_geometry(
    source_png: Path, monkeypatch: pytest.MonkeyPatch, geometry: str, vertices: int
) -> None:
    monkeypatch.setattr(
        "sys.argv", ["png2svg", str(source_png), "--geometry", geometry, "--size", "4"]
    )
    main()
    root = ElementTree.parse(source_png.with_suffix(".svg")).getroot()
    assert len(root) > 0
    assert all(len(tile.attrib["points"].split()) == vertices for tile in root)


def test_main_rejects_invalid_geometry(
    source_png: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["png2svg", str(source_png), "--geometry", "square"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("options", "code", "error"),
    [
        (["--size", "abc"], 2, "--size"),
        (["--stroke-width", "abc"], 2, "--stroke-width"),
        (["--size", "0"], 1, "radius"),
        (["--size", "nan"], 1, "radius"),
        (["--stroke-width", "-1"], 1, "stroke width"),
        (["--stroke-width", "inf"], 1, "stroke width"),
    ],
)
def test_main_rejects_invalid_parameters(
    source_png: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    options: list[str],
    code: int,
    error: str,
) -> None:
    monkeypatch.setattr("sys.argv", ["png2svg", str(source_png), *options])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == code
    captured = capsys.readouterr()
    assert error in captured.err.lower().replace("_", " ")
    assert not captured.out
    assert not source_png.with_suffix(".svg").exists()


@pytest.mark.parametrize("invalid_content", [False, True], ids=["missing", "invalid-image"])
def test_main_reports_input_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    invalid_content: bool,
) -> None:
    source = tmp_path / "bad.png"
    if invalid_content:
        source.write_bytes(b"not an image")
    monkeypatch.setattr("sys.argv", ["png2svg", str(source)])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert source.name in captured.err
    assert "error:" in captured.err
    assert not captured.out
    assert not source.with_suffix(".svg").exists()


def test_main_reports_output_write_failure(
    source_png: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    output = source_png.with_name("directory.svg")
    output.mkdir()
    monkeypatch.setattr("sys.argv", ["png2svg", str(source_png), "-o", str(output)])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert output.name in captured.err
    assert not captured.out
    assert output.is_dir()


@pytest.mark.parametrize("alias", ["same-path", "relative", "hard-link", "default-output"])
def test_main_preserves_input_when_output_refers_to_it(
    source_png: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    alias: str,
) -> None:
    before = source_png.read_bytes()
    monkeypatch.chdir(source_png.parent)
    input_path = source_png
    if alias == "relative":
        output = Path(source_png.name)
    elif alias in {"hard-link", "default-output"}:
        output = source_png.with_suffix(".svg")
        output.hardlink_to(source_png)
        if alias == "default-output":
            input_path = output
    else:
        output = source_png
    options = [] if alias == "default-output" else ["-o", str(output)]
    monkeypatch.setattr("sys.argv", ["png2svg", str(input_path), *options])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert "overwrite" in captured.err
    assert not captured.out
    assert source_png.read_bytes() == output.read_bytes() == before


def test_package_main_forwards_help(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["png2svg", "--help"])

    with pytest.raises(SystemExit) as exc:
        package_main()

    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert "usage: png2svg" in captured.out
    for option in ("INPUT", "--output", "--geometry", "--size", "--stroke-width"):
        assert option in captured.out
    assert not captured.err
