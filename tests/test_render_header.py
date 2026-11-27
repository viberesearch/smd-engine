"""The header of the screen and of the digest names the board's state: the
cycle label with `state.version` when the record has one, and `state.date`
when it has one, else the cycle and the record's date. A record without both
renders byte for byte as in 0.7.7: GOLDEN pins the renders of every example
board with `state.version` and `state.date` taken out; restamp with
`render_all` only when a render change is deliberate."""

from __future__ import annotations

import copy
import hashlib
from pathlib import Path
from typing import Any

import pytest

from smd_engine.cli_boards import RENDERERS
from smd_engine.profile import ProfileError
from smd_engine.records import load_record
from smd_engine.render.frames import cycle_frames, reading_frames
from smd_engine.render.frames_page import render_frames_html
from smd_engine.render.html import render_html
from smd_engine.render.light import lighten
from smd_engine.render.markdown import render_markdown
from smd_engine.render.svg import render_svg

ROOT = Path(__file__).resolve().parents[1]
BOARDS = sorted((ROOT / "cases").glob("*/*.board.yaml"))

GOLDEN = {
    "bakeries-c1.board.yaml": "b8b52ff9bcc6115eb86fbe701c656b9150a6ea5769e5a9bd69d1d66a927697ca",
    "bakeries-c2.board.yaml": "2e7c33e16fc5acfd30eb79339d7ee56612d292e721a47275c14cec109f1f5329",
    "two-boards-c1.board.yaml": "1687f3e55ac2e63f91b03c930c5a707f99697c68b2d02a1e50f1aaf5f7fe8dbf",
    "pekarni-c1.board.yaml": "43086b79107e0e94c02f1d27c8850dbc8dfa7634eae0a7aa9642f2288504e793",
    "pekarni-c2.board.yaml": "bbc93cef3d06a29077bb7ce7ca2fd45fff866bb63289c8deab9e63835032e9a4",
    # restamped when the example took a forecast (hint forecast-in-oru-work);
    # the example without it renders as before
    "pekarni-oru-c1.board.yaml": "06a8c281a253a7098a006b3f939d73721993b29d4e6d54401699d027fefe03ef",
    # restamped when the example took a forecast (hint forecast-in-oru-work);
    # the example without it renders as before
    "pekarnya-holding-c1.board.yaml": "8794cc284db7d0086cedb6a97744eff26022bc17149a763d55d640c888c4ff15",
    "spectra-coffee-c1.board.yaml": "d524cf735e204ec69dd6920674d7cd60d368ec0dc09095dd036234d2cb20dc57",
}


def bare(data: dict[str, Any]) -> dict[str, Any]:
    """The record without `state.version` and `state.date`."""
    out = copy.deepcopy(data)
    for key in ("version", "date"):
        out.get("state", {}).pop(key, None)
    return out


def render_all(data: dict[str, Any]) -> str:
    """sha256 of every render of the record: each format and its light screen
    in both languages, and the frames page."""
    digest = hashlib.sha256()
    for lang in ("ru", "en"):
        for name, render in RENDERERS.items():
            for light in (False, True):
                try:
                    if light and name == "html":
                        text = render_html(data, lang, screen=lighten(data))
                    else:
                        text = render(lighten(data) if light else data, lang)
                except ProfileError:
                    text = f"{name}: not in this profile"
                digest.update(f"{lang} {name} {light}\n{text}".encode())
        try:
            frames = reading_frames(data, lang)
        except ProfileError:
            frames = cycle_frames([data], lang)
        digest.update(render_frames_html(frames, lang).encode())
    return digest.hexdigest()


@pytest.mark.parametrize("path", BOARDS, ids=lambda p: p.name)
def test_a_record_without_state_version_and_date_renders_as_before(
    path: Path,
) -> None:
    assert render_all(bare(load_record(path))) == GOLDEN[path.name]


def header(svg: str) -> str:
    """The text of the screen's first line, the subtitle above the title."""
    return svg.split('font-weight="600" letter-spacing="2">', 1)[1].split("<", 1)[0]


def test_the_screen_and_the_digest_name_the_state_version_and_date(
    board2: dict[str, Any],
) -> None:
    board2["state"] |= {"version": "2.31", "date": "2026-03-14"}
    assert header(render_svg(board2, "en")) == (
        "EXAMPLE-BAKERIES · CYCLE 2.31 · DRAFT · 2026-03-14"
    )
    assert "ЦИКЛ 2.31 · " in header(render_svg(board2, "ru"))
    meta = render_markdown(board2, "en").split("\n")[2]
    assert "cycle 2.31 · " in meta and meta.endswith(" · 2026-03-14")
    # The light screen keeps them too.
    assert header(render_svg(lighten(board2), "en")).endswith(
        "2.31 · DRAFT · 2026-03-14"
    )


def test_without_state_the_header_names_the_cycle_and_the_record_date(
    board2: dict[str, Any],
) -> None:
    del board2["state"]
    assert header(render_svg(board2, "en")) == (
        f"EXAMPLE-BAKERIES · CYCLE 2 · DRAFT · {board2['date']}"
    )
