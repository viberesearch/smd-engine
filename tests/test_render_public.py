"""The public profile (`--public`) of the board images and pages: the header
names the title, the version and the date, and not the case id or the record
status; the record itself is not changed. Without the flag the commands write
what they wrote before."""

from __future__ import annotations

from pathlib import Path

from smd_engine.cli import main
from smd_engine.records import load_record
from smd_engine.render.frames import reading_frames
from smd_engine.render.frames_page import render_frames_html
from smd_engine.render.index import render_index
from smd_engine.render.svg import render_svg

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "cases" / "example_ru" / "pekarni-c2.board.yaml"
TITLE = "Пекарни, экран после сессии 2"
CASE = "example-pekarni"


def header(svg: str) -> str:
    """The text of the screen's first line, the subtitle above the title."""
    return svg.split('font-weight="600" letter-spacing="2">', 1)[1].split("<", 1)[0]


def h1(page: str) -> str:
    return page.split("<h1>", 1)[1].split("</h1>", 1)[0]


def test_render_public_header_has_title_version_and_date_only(
    tmp_path: Path,
) -> None:
    before = BOARD.read_bytes()
    out = tmp_path / "screen.svg"
    assert main(["render", str(BOARD), "--public", "-o", str(out)]) == 0
    svg = out.read_text(encoding="utf-8")
    assert header(svg) == "ВЕРСИЯ 0.2 · 2026-01-17"
    assert f">{TITLE}<" in svg
    assert CASE not in svg.lower()
    assert "ЧЕРНОВИК" not in svg.upper()
    assert BOARD.read_bytes() == before  # the record stays a draft


def test_frames_public_header_has_title_version_and_date_only(
    tmp_path: Path,
) -> None:
    out = tmp_path / "frames.html"
    assert main(["frames", str(BOARD), "--zoom", "--public", "-o", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    assert h1(page) == f"{TITLE} · версия 0.2 · 2026-01-17"
    assert f"<title>{TITLE} · версия 0.2 · 2026-01-17</title>" in page
    assert CASE not in page.lower()
    assert "черновик" not in page.lower()


def test_without_public_render_and_frames_are_unchanged(tmp_path: Path) -> None:
    data = load_record(BOARD)
    svg, page = tmp_path / "screen.svg", tmp_path / "frames.html"
    assert main(["render", str(BOARD), "-o", str(svg)]) == 0
    assert main(["frames", str(BOARD), "-o", str(page)]) == 0
    assert svg.read_text(encoding="utf-8") == render_svg(data, "ru")
    assert header(svg.read_text(encoding="utf-8")) == (
        "EXAMPLE-PEKARNI · ЦИКЛ 0.2 · ЧЕРНОВИК · 2026-01-17"
    )
    assert page.read_text(encoding="utf-8") == render_frames_html(
        reading_frames(data, "ru"), "ru"
    )


def test_index_public_title_names_the_board_not_the_record_id() -> None:
    data = load_record(BOARD)
    page = render_index(data, BOARD, "ru", public=True)
    assert f"<title>{TITLE}: указатель</title>" in page
    assert "<title>pekarni-c2: указатель</title>" in render_index(data, BOARD, "ru")


def test_render_public_refuses_a_format_that_draws_no_board(tmp_path: Path) -> None:
    out = tmp_path / "digest.md"
    args = ["render", str(BOARD), "--format", "md", "--public", "-o", str(out)]
    assert main(args) == 2
    assert not out.exists()
