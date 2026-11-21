from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from smd_engine.apply import PatchError, apply_patch
from smd_engine.cli import main
from smd_engine.records import dump_record, load_record
from smd_engine.validate import validate_record

EXAMPLE = Path(__file__).resolve().parents[1] / "cases" / "example"
PATCH = EXAMPLE / "patches" / "bakeries-c2-1.patch.yaml"


def patch(**fields: Any) -> dict[str, Any]:
    return {
        "record": "board_patch",
        "schema_version": "0.1",
        "id": "bakeries-c2-9",
        "applies_to": "bakeries-c2",
        "version": "0.2.9",
        **fields,
    }


def errors(record: dict[str, Any]) -> list[Any]:
    return [f for f in validate_record(record) if f.level == "error"]


def test_apply_adds_sets_and_removes(board2: dict[str, Any]) -> None:
    new = apply_patch(board2, load_record(PATCH))
    els = {e["id"]: e for e in new["elements"]}
    assert els["fact-pledges"]["kind"] == "fact"
    assert els["place-mills"]["label_note"] == "regional mills"
    assert "gap-risk" not in els
    assert new["state"]["accepted"][-1] == "pledged members carry unsold dough"
    assert "gap-risk" in {e["id"] for e in board2["elements"]}
    assert errors(new) == []
    table = {"columns": ["who", "tier"], "rows": [["owner", "t1"]]}
    fact = {"id": "fact-t", "board": "s", "half": "small", "kind": "fact"}
    fact |= {"label": "who is where", "seen_from": "p-owner", "detail": table}
    new = apply_patch(
        board2,
        patch(
            add={"elements": [fact], "sources": ["s4", "s2"]},
            set=[
                {"id": "fact-t", "detail": {"keys": {"tier": "tier"}}},
                {"id": "m-coop", "move": {"from": ["f-new", "f-old"], "via": None}},
                {"id": "p-organiser", "epistemic": None},
            ],
            state={"remove_open": ["T3"], "next_move": "sign", "difficulty": "d"},
        ),
    )
    els = {e["id"]: e for e in new["elements"]}
    assert els["fact-t"]["detail"] == table | {"keys": {"tier": "tier"}}
    assert els["m-coop"]["move"] == {
        "op": "glue",
        "from": ["f-new", "f-old"],
        "status": "accepted",
    }
    assert "epistemic" not in els["p-organiser"]
    assert new["sources"] == ["s1", "s3", "s4", "s2"]
    assert new["state"]["open"] == ["K1"]
    assert new["state"]["next_move"] == "sign" and new["state"]["difficulty"] == "d"
    assert errors(new) == []


def test_remove_drops_links_and_records_the_reason(board2: dict[str, Any]) -> None:
    gone = ("p-owner", "p-reflect", "coop-plant", "K2")
    new = apply_patch(board2, patch(remove=[{"id": i, "reason": "x"} for i in gone]))
    els = {e["id"]: e for e in new["elements"]}
    assert not set(gone) & set(els) and "seen_from" not in els["f-old"]
    assert not [r for r in new["relations"] if {r["from"], r["to"]} & set(gone)]
    assert len(new["relations"]) == 3 and "reflected_from" not in new
    # Transition 1 named p-reflect; the one after it moves up to 1.
    assert new["transitions"] == [{"n": 1, "from": "f-new", "to": "s-big"}]
    o1 = new["ontology"][0]
    assert o1["valid_for"] == ["p-organiser"] and "cooperation" not in o1
    assert [s["position"] for s in o1["subjects"]] == ["p-organiser"]
    assert [q["id"] for q in new["qualifications"]] == ["K1"]
    assert all(s.get("target") != "K2" for s in new["signoffs"])
    assert new["notes"].splitlines() == [
        "bakeries-c2-9: removed p-owner: x",
        "bakeries-c2-9: removed p-reflect: x",
        "bakeries-c2-9: removed coop-plant: x",
        "bakeries-c2-9: removed K2: x; dropped sign-off close_k K2 (group, 2026-01-17)",
    ]
    assert errors(new) == []


def test_remove_drops_the_links_of_a_goal(board2: dict[str, Any]) -> None:
    goal = {"id": "g-1", "board": "od", "kind": "goal", "label": "a shared plant"}
    goal |= {"seen_from": "p-owner", "arises_from": ["gap-risk", "T1"]}
    goal |= {"goal_source": "assigned", "assigned_by": "place-bank"}
    board2["elements"].append(goal)
    gone = ("gap-risk", "T1", "place-bank")
    new = apply_patch(board2, patch(remove=[{"id": i, "reason": "x"} for i in gone]))
    left = next(e for e in new["elements"] if e["id"] == "g-1")
    assert "arises_from" not in left and "assigned_by" not in left
    assert errors(new) == []


def test_apply_refuses_to_write_an_invalid_result(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.patch.yaml"
    relation = {"from": "p-owner", "to": "ghost", "kind": "refers"}
    bad.write_text(yaml.safe_dump(patch(add={"relations": [relation]})), "utf-8")
    out = tmp_path / "out.board.yaml"
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    assert main(["apply", board, str(bad), "-o", str(out)]) == 1
    assert not out.exists()
    assert main(["apply", board, str(bad), "-o", str(out), "--force"]) == 1
    assert out.exists()
    # Items of a wrong shape reach the schema check, not a traceback.
    broken = patch(
        add={
            "elements": [{"id": "x-bad", "board": "zz", "kind": "fact", "label": "x"}],
            "relations": [{"to": "p-owner"}],
            "transitions": [{"from": "p-owner"}],
        },
        remove=[{"id": "p-reflect", "reason": "x"}],
    )
    bad.write_text(yaml.safe_dump(broken), "utf-8")
    capsys.readouterr()
    assert main(["apply", board, str(bad), "-o", str(tmp_path / "x.yaml")]) == 1
    assert "x-bad: unknown board 'zz'" in capsys.readouterr().err


def test_apply_sets_version_and_notes(board2: dict[str, Any]) -> None:
    new = apply_patch(board2, patch(title="Bakeries, after the pledges"))
    assert new["state"]["version"] == "0.2.9"
    assert new["applied"] == ["bakeries-c2-9"]
    assert list(new).index("applied") == list(new).index("elements") - 1
    assert new["title"] == "Bakeries, after the pledges" and "notes" not in new
    with pytest.raises(ValueError, match="already applied"):
        apply_patch(new, patch())


@pytest.mark.parametrize(
    "fields",
    [
        {"set": [{"id": "no-such", "label": "x"}]},
        {"remove": [{"id": "K9", "reason": "x"}]},
        {"applies_to": "bakeries-c1"},
    ],
)
def test_unknown_id_is_an_error(board2: dict[str, Any], fields: Any) -> None:
    with pytest.raises(PatchError):
        apply_patch(board2, patch(**fields))


def test_cli_apply(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "b.board.yaml"
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    sources = str(EXAMPLE / "sources.yaml")
    args = ["apply", board, str(PATCH), "-o", str(out), "--sources", sources]
    assert main(args) == 0
    assert load_record(out)["applied"] == ["bakeries-c2-1"]
    unknown = tmp_path / "unknown.patch.yaml"
    unknown.write_text(yaml.safe_dump(patch(set=[{"id": "nope", "label": "x"}])))
    assert main(["apply", board, str(unknown), "-o", str(out)]) == 2
    assert "'nope'" in capsys.readouterr().err
    assert main(["apply", str(out), str(PATCH), "-o", str(out)]) == 1
    other = tmp_path / "other.patch.yaml"
    # An unquoted version is kept as text.
    other.write_text(yaml.safe_dump(patch(version=5.8)), "utf-8")
    assert main(["apply", board, str(other), "-o", str(out)]) == 0
    assert load_record(out)["state"]["version"] == "5.8"
    # Sources and cites are checked against the manifest.
    other.write_text(yaml.safe_dump(patch(add={"sources": ["s9"]})), "utf-8")
    assert main(["apply", board, str(other), "-o", str(out), "--sources", sources]) == 1
    other.write_text(yaml.safe_dump(patch(cites=["s9#p=2"])), "utf-8")
    assert main(["apply", board, str(other), "-o", str(out), "--sources", sources]) == 2
    assert "'s9#p=2'" in capsys.readouterr().err
    # Tags are checked against the taxonomy file.
    taxonomies = tmp_path / "taxonomies.yaml"
    tiers = {"tier": [{"id": "t1"}]}
    taxonomies.write_text(
        yaml.safe_dump(
            {"record": "taxonomies", "schema_version": "0.1", "taxonomies": tiers}
        ),
        "utf-8",
    )
    tagged = {"id": "p-owner", "tags": {"tier": ["t7"]}}
    other.write_text(yaml.safe_dump(patch(set=[tagged])), "utf-8")
    args = ["apply", board, str(other), "-o", str(out), "--taxonomies", str(taxonomies)]
    assert main(args) == 1
    assert "'t7' is not a value of taxonomy 'tier'" in capsys.readouterr().err


def test_set_a_transition_by_n(board2: dict[str, Any]) -> None:
    change = {"n": 1, "to": "s-small", "label": None, "voice": "ai"}
    new = apply_patch(board2, patch(set=[change]))
    assert new["transitions"][0] == {
        "n": 1,
        "from": "p-reflect",
        "to": "s-small",
        "voice": "ai",
    }
    assert new["transitions"][1] == board2["transitions"][1]
    assert board2["transitions"][0]["to"] == "f-new"
    assert errors(new) == []


def test_unknown_transition_is_an_error(
    board2: dict[str, Any], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    changes = {"set": {"n": 9, "label": "x"}, "remove": {"n": 9, "reason": "x"}}
    for field, change in changes.items():
        with pytest.raises(PatchError, match="unknown transition 9"):
            apply_patch(board2, patch(**{field: [change]}))
    bad = tmp_path / "bad.patch.yaml"
    bad.write_text(yaml.safe_dump(patch(set=[changes["set"]])), "utf-8")
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    assert main(["apply", board, str(bad), "-o", str(tmp_path / "o.yaml")]) == 2
    assert "unknown transition 9" in capsys.readouterr().err


def test_remove_a_transition_by_n_renumbers_and_notes(board2: dict[str, Any]) -> None:
    new = apply_patch(board2, patch(remove=[{"n": 1, "reason": "not a trajectory"}]))
    assert new["transitions"] == [{"n": 1, "from": "f-new", "to": "s-big"}]
    assert new["notes"] == "bakeries-c2-9: removed transition 1: not a trajectory"
    assert len(board2["elements"]) == len(new["elements"]) and errors(new) == []


def test_board_notes_are_appended_before_removals(board2: dict[str, Any]) -> None:
    board2["notes"] = "kept"
    removal = {"id": "K2", "reason": "r"}
    new = apply_patch(
        board2, patch(board_notes="The group chose X.\n", remove=[removal])
    )
    assert new["notes"].splitlines() == [
        "kept",
        "The group chose X.",
        "bakeries-c2-9: removed K2: r; dropped sign-off close_k K2 (group, 2026-01-17)",
    ]


def test_patch_with_both_is_deterministic(board2: dict[str, Any]) -> None:
    fields = {
        "set": [{"n": 2, "label": "to the future"}],
        "remove": [{"n": 1, "reason": "x"}],
        "board_notes": "Decided after session 3.",
    }
    new = apply_patch(board2, patch(**fields))
    assert dump_record(new) == dump_record(apply_patch(board2, patch(**fields)))
    # `set` addresses transition 2 before the removal of 1 renumbers it.
    assert new["transitions"] == [
        {"n": 1, "from": "f-new", "to": "s-big", "label": "to the future"}
    ]
    assert new["notes"].splitlines()[0] == "Decided after session 3."


def test_split_a_hypothesis_into_lettered_parts(board2: dict[str, Any]) -> None:
    old = next(h for h in board2["hypotheses"] if h["id"] == "H2")
    parts = [
        {k: v for k, v in old.items() if k != "id"} | {"id": "H2a", "type": "claim"},
        {"id": "H2b", "assumes": "second part", "status": "untested"},
    ]
    p = patch(
        add={"hypotheses": parts},
        remove=[{"id": "H2", "reason": "split into H2a and H2b"}],
        set=[{"id": "H2b", "type": "estimate"}],
    )
    assert errors(p) == []
    new = apply_patch(board2, p)
    hyps = {h["id"]: h for h in new["hypotheses"]}
    assert "H2" not in hyps and hyps["H2a"]["type"] == "claim"
    assert hyps["H2b"]["type"] == "estimate"
    assert errors(new) == []


SHIFT = {"from": "p-owner", "to": "p-organiser", "kind": "shift"}
FLOW = {"from": "p-owner", "to": "fn-dough", "kind": "flow"}


def test_set_a_relation_by_from_to_and_kind(board2: dict[str, Any]) -> None:
    changes = [
        {**SHIFT, "carries": "information", "voice": "ai", "cites": ["s3#p=2"]},
        {**FLOW, "carries": "product", "label": "pays per tonne of flour"},
    ]
    new = apply_patch(board2, patch(set=changes))
    shift, _, mills, owner = new["relations"][:4]
    # A field already there is replaced in place, a new one goes to the end
    # in the order carries, label, voice, cites.
    assert list(shift) == ["from", "to", "kind", "label", "carries", "voice", "cites"]
    assert shift["carries"] == "information" and shift["cites"] == ["s3#p=2"]
    assert owner["carries"] == "product" and owner["label"] == "pays per tonne of flour"
    assert list(owner) == ["from", "to", "kind", "carries", "label"]
    assert mills == board2["relations"][2]
    assert board2["relations"][0].get("carries") is None
    assert errors(new) == []


def test_set_a_relation_deletes_a_field_with_null(board2: dict[str, Any]) -> None:
    new = apply_patch(board2, patch(set=[{**FLOW, "carries": None, "label": None}]))
    assert new["relations"][3] == {**FLOW}
    assert errors(new) == []


def test_set_a_relation_after_add_and_with_a_transition_in_the_same_patch(
    board2: dict[str, Any],
) -> None:
    added = {"from": "p-owner", "to": "fn-logistics", "kind": "uses"}
    new = apply_patch(
        board2,
        patch(
            add={"relations": [added]},
            set=[{**added, "label": "uses it"}, {"n": 1, "label": "moved"}],
        ),
    )
    assert new["relations"][-1]["label"] == "uses it"
    assert new["transitions"][0]["label"] == "moved"


def test_set_a_relation_names_the_candidates_when_several_fit(
    board2: dict[str, Any],
) -> None:
    second = {**FLOW, "carries": "information", "label": "asks for a price"}
    board2["relations"].append(second)
    with pytest.raises(PatchError) as raised:
        apply_patch(board2, patch(set=[{**FLOW, "carries": "money"}]))
    text = str(raised.value)
    assert "2 relations p-owner -> fn-dough (flow)" in text
    assert "'pays per tonne'" in text and "'asks for a price'" in text
    assert "match_label" in text
    # `match_label` is the label a relation has now; `label` sets the new one.
    new = apply_patch(
        board2,
        patch(set=[{**FLOW, "match_label": "asks for a price", "label": "asks"}]),
    )
    owner_flows = [
        r for r in new["relations"] if (r["from"], r["to"]) == ("p-owner", "fn-dough")
    ]
    assert [r["label"] for r in owner_flows] == ["pays per tonne", "asks"]


@pytest.mark.parametrize(
    "entry, message",
    [
        (
            {"from": "p-owner", "to": "p-organiser", "kind": "flow", "voice": "x"},
            "no relation",
        ),
        ({**SHIFT, "match_label": "other", "voice": "x"}, "with label 'other'"),
        ({**SHIFT, "label_note": "x"}, "takes carries, label, voice, cites"),
    ],
)
def test_set_a_relation_that_fits_nothing_is_an_error(
    board2: dict[str, Any], entry: dict[str, Any], message: str
) -> None:
    with pytest.raises(PatchError, match=message):
        apply_patch(board2, patch(set=[entry]))


def test_set_entry_with_an_id_and_a_relation_key_is_refused(
    board2: dict[str, Any],
) -> None:
    with pytest.raises(PatchError, match="not both"):
        apply_patch(board2, patch(set=[{"id": "entry", **FLOW, "carries": "money"}]))


def test_set_a_relation_is_reproducible(tmp_path: Path) -> None:
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    changes = [
        {**SHIFT, "carries": "information", "voice": "ai"},
        {**FLOW, "voice": "ai"},
    ]
    given = tmp_path / "rel.patch.yaml"
    given.write_text(yaml.safe_dump(patch(set=changes)), "utf-8")
    first, second = tmp_path / "1.board.yaml", tmp_path / "2.board.yaml"
    assert main(["apply", board, str(given), "-o", str(first)]) == 0
    assert main(["apply", board, str(given), "-o", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert "kind: shift, label: other position, carries: information, voice: ai}" in (
        first.read_text("utf-8")
    )
    # A patch applies once; its relation changes do not apply a second time.
    assert main(["apply", str(first), str(given), "-o", str(second)]) == 1


def test_the_schema_checks_a_relation_entry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    out = tmp_path / "out.board.yaml"
    given = tmp_path / "rel.patch.yaml"
    for entry in (
        {**SHIFT, "carries": "gold"},
        {**SHIFT},
        {**SHIFT, "label_note": "x", "voice": "ai"},
    ):
        given.write_text(yaml.safe_dump(patch(set=[entry])), "utf-8")
        assert main(["apply", board, str(given), "-o", str(out)]) == 2
    assert not out.exists()
    # A set entry for an element may still set its `kind`.
    given.write_text(
        yaml.safe_dump(patch(set=[{"id": "gap-risk", "kind": "gap"}])), "utf-8"
    )
    assert main(["apply", board, str(given), "-o", str(out)]) == 0


def test_apply_sets_the_state_date_to_the_patch_date(board2: dict[str, Any]) -> None:
    new = apply_patch(board2, patch(date="2026-03-14"))
    assert list(new["state"])[:2] == ["version", "date"]
    assert new["state"]["date"] == "2026-03-14" and errors(new) == []
    later = apply_patch(new, patch(id="bakeries-c2-10", date="2026-03-20"))
    assert later["state"]["date"] == "2026-03-20"
    # A patch without a date leaves the state date as it is.
    assert "date" not in apply_patch(board2, patch())["state"]
    kept = apply_patch(new, patch(id="bakeries-c2-10"))
    assert kept["state"]["date"] == "2026-03-14"


def test_the_schema_takes_a_state_date(board2: dict[str, Any]) -> None:
    board2["state"]["date"] = "2026-03-14"
    assert errors(board2) == []
    board2["state"]["date"] = "14.03.2026"
    assert [f.ref for f in errors(board2)] == ["state/date"]


def test_apply_with_a_date_is_reproducible(tmp_path: Path) -> None:
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    first, second = tmp_path / "1.board.yaml", tmp_path / "2.board.yaml"
    assert main(["apply", board, str(PATCH), "-o", str(first)]) == 0
    assert main(["apply", board, str(PATCH), "-o", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    state = load_record(first)["state"]
    assert state["version"] == "0.2.1" and state["date"] == "2026-01-18"
    # The written board reads back and writes the same bytes.
    assert dump_record(load_record(first)) == first.read_text("utf-8")


# A sign-off has no id: a `set` entry names it under `signoff` by its current
# function, target, date and by.
K2_SIGNOFF = {"function": "close_k", "target": "K2"}


def test_set_a_signoff_changes_by_and_note(board2: dict[str, Any]) -> None:
    new = apply_patch(
        board2,
        patch(
            set=[
                {"signoff": K2_SIGNOFF, "by": "organiser", "note": "kept"},
                {
                    "signoff": {"function": "accept_move", "date": "2026-01-17"},
                    "by": "x",
                },
            ]
        ),
    )
    first, second = new["signoffs"][0], new["signoffs"][1]
    assert (first["by"], first["note"], first["target"]) == ("organiser", "kept", "K2")
    assert list(first) == list(board2["signoffs"][0])  # fields stay where they are
    assert second["by"] == "x" and second["target"] == "m-coop"
    assert len(new["signoffs"]) == len(board2["signoffs"])
    assert new["applied"][-1] == "bakeries-c2-9"
    assert board2["signoffs"][0]["by"] == "group"  # the board itself is not changed
    assert not errors(new)
    # null deletes the note; the sign-off stays
    gone = apply_patch(board2, patch(set=[{"signoff": K2_SIGNOFF, "note": None}]))
    assert "note" not in gone["signoffs"][0] and gone["signoffs"][0]["by"] == "group"


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"signoff": K2_SIGNOFF, "by": "AI"}, "human point"),
        ({"signoff": K2_SIGNOFF, "by": None}, "keeps a `by`"),
        ({"signoff": K2_SIGNOFF, "target": "K3"}, "takes by, note, cites"),
        (
            {"signoff": {"function": "close_k", "target": "K9"}, "by": "x"},
            "no sign-off",
        ),
        ({"signoff": {"function": "close_k", "by": "group"}, "note": "x"}, "fit"),
        ({"signoff": {"function": "accept_result"}, "id": "H1", "by": "x"}, "only"),
    ],
)
def test_set_a_signoff_is_refused_when_it_does_not_fit(
    board2: dict[str, Any], entry: dict[str, Any], message: str
) -> None:
    board2["signoffs"].append(
        {"function": "close_k", "target": "K3", "by": "group", "date": "2026-01-18"}
    )
    with pytest.raises(PatchError, match=message):
        apply_patch(board2, patch(set=[entry]))


def test_set_a_signoff_is_reproducible(tmp_path: Path) -> None:
    board = str(EXAMPLE / "bakeries-c2.board.yaml")
    changes = [
        {"signoff": K2_SIGNOFF, "by": "organiser"},
        {"signoff": {"function": "accept_thesis", "target": "T4"}, "note": "new note"},
    ]
    given = tmp_path / "signoffs.patch.yaml"
    given.write_text(yaml.safe_dump(patch(set=changes), allow_unicode=True), "utf-8")
    first, second = tmp_path / "1.board.yaml", tmp_path / "2.board.yaml"
    assert main(["apply", board, str(given), "-o", str(first)]) == 0
    assert main(["apply", board, str(given), "-o", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    text = first.read_text("utf-8")
    assert "target: K2, by: organiser" in text and "note: new note}" in text
    # A patch applies once.
    assert main(["apply", str(first), str(given), "-o", str(second)]) == 1
    # The schema refuses a sign-off entry that changes a field it does not take.
    bad = patch(set=[{"signoff": K2_SIGNOFF, "function": "reopen_k"}])
    given.write_text(yaml.safe_dump(bad), "utf-8")
    assert main(["apply", board, str(given), "-o", str(tmp_path / "x.yaml")]) == 2
