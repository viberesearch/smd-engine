"""Group packs behave exactly as before deal mode: the renders of the invented
example in cases/example/task/ are pinned by sha256. A change to them must be
deliberate; restamp with `shasum -a 256` on the files named in GOLDEN, written
by the commands in the test."""

from __future__ import annotations

import hashlib
from pathlib import Path

from smd_engine.cli import main

TASK = Path(__file__).resolve().parents[1] / "cases" / "example" / "task"

GOLDEN = {
    "pack.md": "1a7a82e804325b714e0899a953487e83d2bd9f51962bfcb12883b842a3ed881e",
    "pack.html": "f5c4e2ab3a303eb6cba7ce019ddd07f99f36a1eb3a3dc472e7640ea86ef0bfda",
    "diff.yaml": "49fed4970a2323cf75a1cf495e5d587da788c6c9e1a2a3d545dfc90ba9d16afc",
    "diff.md": "ea2bbf9310af5cc79e92549018af9a21a33e6701af60be700b6260d94f671558",
    "diff.html": "835a0dd2cfc7c3828c162a3eadde579ecff9de88c9e70e587b13d29479485f02",
    "agenda.md": "743849d6240b8d934ab3b52d6d37096a5acb0b540052beb013a8edc287e7bdcb",
    "agenda.yaml": "8f078a35bb15beae95f73e977a75cbc5ea648753afe12d885de48765b422ef37",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_example_task_renders_match_the_golden_shas(tmp_path: Path) -> None:
    answers = [str(TASK / f"answers_{m}.yaml") for m in ("ana", "ben", "cy")]
    replies = [str(TASK / f"replies_{m}.yaml") for m in ("ana", "ben")]
    assert main(["task", "render", str(TASK / "pack.yaml"), "-o", str(tmp_path)]) == 0
    assert (
        main(["task", "diff", str(TASK / "pack.yaml"), *answers, "-o", str(tmp_path)])
        == 0
    )
    args = ["task", "agenda", str(tmp_path / "diff.yaml"), *replies]
    assert (
        main([*args, "--members", "ana,ben,cy", "-o", str(tmp_path / "agenda.md")]) == 0
    )
    assert {name: sha(tmp_path / name) for name in GOLDEN} == GOLDEN
