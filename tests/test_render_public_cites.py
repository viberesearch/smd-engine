"""Record addresses on public pages: with `--public` the frames pages, the
index and the graph show no line, page or time address of a source
(`s-log#l=27`, `s-spec#p=4`, `s-talk#t=00:02:10`). The frames panel leaves an
element's cites out, the index and the graph keep the source of a cite without
its address, and free texts (notes, grounds, source notes) lose the addresses
they carry. Without the flag every page is byte for byte what 0.7.12 wrote:
GOLDEN pins the pages of every example board, given notes with addresses."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

from smd_engine.cli import main
from smd_engine.records import dump_record, load_record
from smd_engine.render.frames import (
    cycle_frames,
    lighten_frames,
    reading_frames,
    zoom_frames,
)
from smd_engine.render.frames_page import render_frames_html
from smd_engine.render.graph import render_graph_html
from smd_engine.render.html import render_html
from smd_engine.render.light import lighten
from smd_engine.render.index import render_index
from smd_engine.render.public import FOUND, scrub
from smd_engine.render.svg import render_svg

ROOT = Path(__file__).resolve().parents[1]
BOARDS = sorted((ROOT / "cases").glob("*/*.board.yaml"))
SPECTRA = ROOT / "cases" / "spectra_coffee"
ADDRESS = re.compile(r"#[lpt]=")
L = "#l="  # a bare line address after a list comma, kept out of the source text
# answer letters of decision codes, put together so that the source text holds
# no code with its answer
A, B, V = " А", " Б", " В"
GATE = "ворота"

# addresses as case records write them: one, a list, a range, times, in
# parentheses and in a semicolon list
NOTE = (
    f"Подсчёт ИИ 01.11 (s-log{L}27, {L}31). Практика (s-spec#p=12), по оценке "
    "партнёра; основания: s-talk#t=00:12:29; гр-1 (вариант А, s-log#l=35): принять. "
    f"c1.4 (09.11): решение по воротам К7{A} и К8{B}."
)
# a relation and a transition label with addresses; the decision-log form is
# put together here so that the source text does not hold it
LINK_LABEL = f"передача (dz27{L}85; s-spec#p=4, s-talk#t=00:01:24)"
SOURCE_NOTE = (
    f"Лежит в закрытой папке. Адрес #l=N — строка файла. {L}14–22 — карта; "
    f"гл. 6: хозяин ({L}601)."
)

GOLDEN = {
    "bakeries-c1.board.yaml": "831c8afd0b3a668f3703df3a5594cfd408910f50c4b118cdb30217174ebc832d",
    "bakeries-c2.board.yaml": "73db15603edb747bdf7dce8eb089b657dec113ad57d4a90cdc48cfe6eab87848",
    "two-boards-c1.board.yaml": "18d2e14a0d08bac7dadd34325ef72399def51e9d1bc8f3e2c8ff337e5c65ba54",
    "pekarni-c1.board.yaml": "fbcb78b84973e0b585b0dd28ba7c05f5a1374b79d9e35fcbad24f9ed159f0498",
    "pekarni-c2.board.yaml": "8a2ae9fa6acca685129e58f6249383abc31b2ff7d01bc093997e0f28ddd1c8be",
    # restamped when the example took a forecast (hint forecast-in-oru-work);
    # the example without it renders as before
    "pekarni-oru-c1.board.yaml": "97cd2eb7b76182386c7fa5f6fdcec4c399464931486fb2009208c4eb7048de7e",
    # restamped when the example took a forecast (hint forecast-in-oru-work);
    # the example without it renders as before
    "pekarnya-holding-c1.board.yaml": "1f9d33eeab34094116ceebe14d0c1ab9844ecca1d91a92905461a91e16a52b9d",
    "spectra-coffee-c1.board.yaml": "90e33019cad77c76dd537ba232746ec726ff3edeeb83931c37da487f93bb37d2",
}


def with_addresses(data: dict[str, Any]) -> dict[str, Any]:
    """The record with addresses in the first element's note and cites and in
    the first thesis's note."""
    out = copy.deepcopy(data)
    first = out["elements"][0]
    first["label_note"] = NOTE
    first["cites"] = [*first.get("cites", []), "s-log#l=12", "s-talk#t=00:02:10"]
    for t in out.get("theses", [])[:1]:
        t["note"] = NOTE
    for r in out.get("relations", [])[:1]:
        r["label"] = LINK_LABEL
    for t in out.get("transitions", [])[:1]:
        t["label"] = LINK_LABEL
    return out


def with_source_notes(manifest: dict[str, Any] | None) -> dict[str, Any] | None:
    out = copy.deepcopy(manifest)
    for s in (out or {}).get("sources", []):
        s["note"] = SOURCE_NOTE
    return out


def pages(
    path: Path, public: bool = False
) -> tuple[dict[str, Any], dict[str, Any] | None, list[str]]:
    """The frames pages (plain and `--light --zoom`), the cycle frames, the
    index, the graph, the screen (full and lighter) and the page `<id>.html`
    (full and lighter screen) of a board given addresses, in both languages."""
    data = with_addresses(load_record(path))
    sources = path.parent / "sources.yaml"
    manifest = with_source_notes(load_record(sources) if sources.exists() else None)
    out = []
    for lang in ("ru", "en"):
        reading = reading_frames(data, lang)
        lighter = zoom_frames(lighten_frames(reading, lang), lang)
        for frames in (reading, lighter, cycle_frames([data], lang)):
            out.append(render_frames_html(frames, lang, public))
        out.append(
            render_index(data, path, lang, manifest, base=path.parent, public=public)
        )
        out.append(render_graph_html(data, lang, manifest, public=public))
        # the board images and the page `<id>.html`, full and lighter screen
        for screen in (data, lighten(data)):
            out.append(render_svg(screen, lang, public=public))
        out.append(render_html(data, lang, public=public))
        out.append(render_html(data, lang, screen=lighten(data), public=public))
    return data, manifest, out


def digest(texts: list[str]) -> str:
    h = hashlib.sha256()
    for text in texts:
        h.update(text.encode("utf-8"))
    return h.hexdigest()


@pytest.mark.parametrize("path", BOARDS, ids=lambda p: p.name)
def test_without_public_the_pages_are_unchanged(path: Path) -> None:
    assert digest(pages(path)[2]) == GOLDEN[path.name]


@pytest.mark.parametrize(
    ("text", "clean"),
    [
        (f"Сверка ИИ 01.11 (s-log{L}27, {L}31). Прежние", "Сверка ИИ 01.11. Прежние"),
        ("Практика группы (s-spec#p=12), по оценке", "Практика группы, по оценке"),
        ("место (вариант Б, s-log#l=35): своё", "место (вариант Б): своё"),
        ("(s-log#l=27, решение о выборке)", "(решение о выборке)"),
        (
            "без исполнителя; s-talk#t=00:12:29; gap-payer.",
            "без исполнителя; gap-payer.",
        ),
        ("юристы (s-talk#t=00:01:24, 00:02:03).", "юристы."),
        ("Ответы 05.11 (s-call#l=532–805; s-log#l=285): цель", "Ответы 05.11: цель"),
        ("(27.10, вечер; s-log#l=57, вариант В)", "(27.10, вечер; вариант В)"),
        ("на доску — s-log#l=133; патч p-13", "на доску; патч p-13"),
        ("(s-int#l=22: «не про продажу»)", "(«не про продажу»)"),
        (f"директора?; {L}27: входит ли", "директора?; входит ли"),
        ("основания: s-talk#t=00:12:29; гр-1", "основания: гр-1"),
        ("(s-cert#p=cc-121, s-cert#p=rd-264)", ""),
        (f"игротехник (с {L}316); подписи", "игротехник; подписи"),
        (SOURCE_NOTE, "Лежит в закрытой папке. Карта; гл. 6: хозяин."),
        # no address: the text as it is
        ("13:24–14:05 МСК (см. раздел 3)", "13:24–14:05 МСК (см. раздел 3)"),
        ("https://example.org/a.html#p=3", "https://example.org/a.html#p=3"),
        (f"ГК РФ; {L}100–{L}104 — доводы", "ГК РФ; доводы"),
        # decision answer codes and board version labels
        (
            f"предварительно 27.10 (Г7{A}+Б): своё место",
            "предварительно 27.10: своё место",
        ),
        (f"Вариант ИИ по воротам П3{A} и П3а{V}. Группа", "Вариант ИИ. Группа"),
        (f"(31.10; {GATE} Р1{B}, Р2{B}; на доску)", "(31.10; на доску)"),
        (f"(Ц1–Ц5{A}; ценности): полей", "(ценности): полей"),
        (
            f"рублях; ЦР1–ЦР3{A}; ЦР4{B}, ЦР5{A}; перерегистрация",
            "рублях; перерегистрация",
        ),
        (f"конфигуратора; гейт М5{A}; можно ли", "конфигуратора; можно ли"),
        (f"цен? {L}78 — ответы Ц1{A} (культура", "цен? Ответы (культура"),
        (f"(ворота 2a, T28); проверка", "(T28); проверка"),
        (f"Т56-1{V}, Г46-9{V}: место агента", "Место агента"),
        ("c1.25 (09.11): позиции", "09.11: позиции"),
        (
            f"имени; МН1{A} (только дописывать), РЛ1{A}; дальше",
            "имени; только дописывать; дальше",
        ),
        (
            f"приняты И2{A} и И6{A} (подписывают стейкхолдеры)",
            "приняты (подписывают стейкхолдеры)",
        ),
        (f"СРТ». c1.7 (Т2{A}), по исследованию", "СРТ». По исследованию"),
        ("в записи c1.25 выше", "в записи выше"),
        (f"(c1.16, Н1, s-log{L}84)", "(Н1)"),
        # ids of hypotheses and questions, money, dates, tiers and versions of
        # other documents stay
        ("Г4 и Г7 в матрице; В1 и В2", "Г4 и Г7 в матрице; В1 и В2"),
        (
            "500 млн ₽ в 2025 г., уровень 3, H105",
            "500 млн ₽ в 2025 г., уровень 3, H105",
        ),
        ("по матрице 0.5.20; патч p-13", "по матрице 0.5.20; патч p-13"),
    ],
)
def test_scrub_takes_addresses_out_and_leaves_the_text_clean(
    text: str, clean: str
) -> None:
    assert scrub(text) == clean


def panel(page: str) -> dict[str, Any]:
    data = page.split('id="smd-data">', 1)[1].split("</script>", 1)[0]
    loaded: dict[str, Any] = json.loads(data.replace("<\\/", "</"))
    return loaded


def test_public_pages_carry_no_record_address() -> None:
    path = SPECTRA / "spectra-coffee-c1.board.yaml"
    data, manifest, plain = pages(path)
    _, _, public = pages(path, public=True)
    assert all(ADDRESS.search(page) for page in plain)
    assert not any(ADDRESS.search(page) for page in public)
    assert all(FOUND.search(page) for page in plain)
    assert not any(FOUND.search(page) for page in public)
    first = data["elements"][0]["id"]
    # the frames panel: no cites, the note without its addresses
    shown = panel(public[0])[data["id"]]["el"][first]
    assert "cites" not in shown and "cites" in panel(plain[0])[data["id"]]["el"][first]
    assert shown["note"] == scrub(NOTE)
    # the index: each source once, its title kept; the source list stays
    index = public[3]
    assert "s-log</a>" in index and "s-log#" not in index
    assert index.count("<b>s-talk</b>") == 1
    # the graph: every source with its title, its note without addresses
    model = json.loads(
        public[4].split("const DATA = ", 1)[1].split(";\nconst UI_TEXT", 1)[0]
    )
    sources = [n for n in model["nodes"] if n["g"] == "source"]
    assert manifest and {n["label"] for n in sources} == {
        s["title"]
        for s in manifest["sources"]
        if f"src:{s['id']}" in {n["id"] for n in sources}
    }
    assert len(sources) >= 3 and all(n["note"] == scrub(SOURCE_NOTE) for n in sources)
    assert all(not e["l"] for e in model["edges"] if e["k"] == "cites")
    # relation and transition labels keep their words, not their addresses
    labels = [e["l"] for e in model["edges"] if e["k"] != "cites"]
    assert "передача" in labels and any(x.endswith(". передача") for x in labels)


def test_publish_public_writes_no_record_address(tmp_path: Path) -> None:
    board = tmp_path / "spectra-coffee-c1.board.yaml"
    data = with_addresses(load_record(SPECTRA / "spectra-coffee-c1.board.yaml"))
    board.write_text(dump_record(data), encoding="utf-8")
    sources = str(SPECTRA / "sources.yaml")
    out = tmp_path / "pub"
    args = ["publish", str(board), "--sources", sources, "--out", str(out)]
    assert main([*args, "--light", "--zoom", "--public"]) == 0
    for suffix in ("_frames", "_cycle_frames", "_index", "_graph", ""):
        page = (out / f"{data['id']}{suffix}.html").read_text(encoding="utf-8")
        assert not ADDRESS.search(page) and not FOUND.search(page), suffix
    image = tmp_path / "screen.svg"
    assert main(["render", str(board), "--light", "--public", "-o", str(image)]) == 0
    graph = tmp_path / "graph.html"
    assert (
        main(["graph", str(board), "--sources", sources, "--public", "-o", str(graph)])
        == 0
    )
    for page in (image, graph):
        assert not FOUND.search(page.read_text(encoding="utf-8")), page.name
