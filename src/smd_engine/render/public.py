"""Record addresses on public pages (`--public`).

A cite names a source and, after `#`, a place in it: a line `s-log#l=27`, a
page `s-spec#p=12` (also `s-book#p=cc-121`) or a time `s-talk#t=00:12:29`, each
also as a range (`s-log#l=14–22`). Free texts carry the same addresses, alone,
in comma or semicolon lists (`s-talk#t=00:01:24, 00:02:03`; a list may repeat
only the `#l=` part after the comma), in parentheses, or at the head of a
clause (`s-log#l=14–22 — карта`). `scrub` takes them out of a text and leaves
the text around them clean; `cite_sources` keeps the sources of a list of
cites without their addresses."""

from __future__ import annotations

import re
from typing import Any, Callable

# a source id right before `#`; never part of a word, a path or a URL
_ID = r"(?<![\w/#.\-])(?:[A-Za-z][\w.\-]*)?"
# one value: a number, a page with a prefix (`cc-121`) or a time (`00:12:29`)
_ONE = r"(?:[A-Za-z]{1,4}-)?\d+(?::\d{2}){0,2}"
_VALUE = rf"{_ONE}(?:[-–](?:#[lpt]=)?{_ONE})?(?!\w|:\d)"
_ADDRESS = rf"{_ID}#[lpt]={_VALUE}"
# a time alone after a list comma belongs to the time before it
_TIME = r"(?<![\w:])\d{1,2}:\d{2}(?::\d{2})?(?!\w|:\d)"
_LIST = rf"{_ADDRESS}(?:\s*[,;]\s*(?:{_ADDRESS}|{_TIME}))*"

# a sentence that explains the address form, `Адрес #l=N — строка файла.`: the
# value after `=` is not a number
PLACEHOLDER = re.compile(
    r"(?:^|(?<=[.!?]))[^.!?\n]*#[lpt]=(?!\d|[A-Za-z]{1,4}-\d)[^.!?\n]*(?:[.!?]|$)"
)

# An answer to a decision: a code of one to four Cyrillic letters, the first a
# capital, and a number (with a letter or `-<n>` after it, or a range to a
# second code), then a space and the answer letter, also two of them joined by
# `+`; a lower-case answer letter only before `,`, `;` or `)`. A code without
# an answer letter (the id of a hypothesis or of a question) stays.
_CODE_ONE = r"(?<![\w-])[А-ЯЁ][А-ЯЁа-яё]{0,3}\d+[а-я]?(?:-\d+)?"
_ANSWER = r" (?:[А-Г](?:\+[А-Г])?|[а-г](?=[,;)]))(?![\w+])"
_CODE = rf"{_CODE_ONE}(?:[-–]{_CODE_ONE})?{_ANSWER}"
# a decision named by its gate word and a Latin label, `ворота 2a`
_GATE = r"(?<!\w)ворот(?:а|ам|ах)?\s+\d+[a-z](?![\w])"
_GATES = r"(?:(?<!\w)(?:по\s+)?(?:ворот(?:а|ам|ах)?|гейт(?:а|ы|у|ом)?|gates?)\s+)?"
_CODE_LIST = rf"(?:{_GATE}|{_GATES}{_CODE}(?:(?:\s*[,;]\s*|\s+и\s+|\s+and\s+){_CODE})*)"
# a board version label, `c5.31`
_VERSION = r"(?<![\w.])c\d+\.\d+(?![\w]|\.\d)"


def _head(m: re.Match[str]) -> str:
    """The clause without its head; a sentence still starts with a capital."""
    before = m.string[: m.start()].rstrip()
    first = m.group(2)
    return m.group(1) + (first.upper() if before[-1:] in ("", ".", "?", "!") else first)


def _join(m: re.Match[str]) -> str:
    return "; " if ";" in (m.group(1), m.group(2)) else ", "


Step = tuple[re.Pattern[str], str | Callable[[re.Match[str]], str]]


def _steps(token: str) -> tuple[Step, ...]:
    """Where a token stands and what goes with it, in order; the last step
    marks any token left."""
    return (
        # a parenthesis of tokens only, with the space before it
        (re.compile(rf"\s*\(\s*{token}\s*\)"), ""),
        # the head of a clause, `s-log#l=14–22 — карта` or `s-log#l=22: «...»`:
        # the dash, the colon or the comma goes too
        (
            re.compile(rf"(^|(?<=[;.(?!])\s*){token}(?:\s+[—–]|\s*[:,])\s+(\w?)"),
            _head,
        ),
        # an item between two others: one separator stays, `;` if either was `;`
        (re.compile(rf"\s*([,;])\s*{token}\s*([,;])\s*"), _join),
        # the last item of a list or a parenthesis: the separator before it goes
        (re.compile(rf"\s*[,;]\s*{token}(?=\s*(?:[.:)\]»]|$))"), ""),
        # the first item of a parenthesis or after a colon: the separator after
        # it goes
        (re.compile(rf"(?<=\()\s*{token}\s*[,;]\s*"), ""),
        (re.compile(rf"(?<=:)(\s*){token}\s*[,;]\s*"), r"\1"),
        # a dash or a colon before a token that ends its clause, `на доску —
        # s-log#l=13;`
        (re.compile(rf"(?:\s+[—–]|:)\s*{token}(?=\s*(?:[,;.:)\]»]|$))"), ""),
        # any other, with a preposition right before it (`с s-log#l=316`)
        (
            re.compile(
                rf"(?:(?<!\w)(?:с|со|до|от|по|на|в|во|из|см\.|from|to|at|in|see)\s+)?"
                rf"{token}"
            ),
            MARK,
        ),
    )


MARK = "\x00"
ADDRESSES = _steps(_LIST)
CODES = (
    # a code and its answer with a parenthesis after them, `(только
    # дописывать)`: the parenthesis stays as words
    # (only where the code starts a list item; after a word the parenthesis stays)
    (re.compile(rf"(?:^|(?<=[;,.:—] )|(?<=\())\s*{_CODE_LIST}\s*\(([^()]*)\)"), r"\1"),
    *_steps(_CODE_LIST),
)
VERSIONS = (
    # a version with its parenthesis, `c5.25 (09.11):`: the parenthesis stays
    # as words
    (re.compile(rf"{_VERSION}\s*\(([^()]*)\)"), r"\1"),
    *_steps(rf"{_VERSION}(?:\s*,\s*{_VERSION})*"),
)
# where a removed token leaves no word on one side, no space either
CLOSE = re.compile(rf"[ \t]*{MARK}[ \t]*(?=[,.;:)\]»]|$)|(?<=[(\[«])[ \t]*{MARK}[ \t]*")
EMPTY = re.compile(r"\s*\(\s*\)")
FOUND = re.compile(rf"#[lpt]=|{_CODE}|{_GATE}|{_VERSION}")


def _remove(text: str, steps: tuple[Step, ...]) -> str:
    for pattern, repl in steps:
        text = pattern.sub(repl, text)
    text = CLOSE.sub("", text)
    text = re.sub(rf"[ \t]*{MARK}[ \t]*", " ", text)
    return EMPTY.sub("", text)


def scrub(text: str) -> str:
    """`text` without its record addresses, decision answer codes and board
    version labels; a text with none comes back as it is."""
    if not text or not FOUND.search(text):
        return text
    out = PLACEHOLDER.sub("", text)
    for steps in (ADDRESSES, VERSIONS, CODES):
        out = _remove(out, steps)
    return out.strip()


def cite_sources(cites: list[str]) -> list[str]:
    """The sources of the cites, in order and once each: `s-log#l=27` gives `s-log`."""
    return list(dict.fromkeys(c.partition("#")[0] for c in cites))


def scrub_all(value: Any) -> Any:
    """`scrub` on every string of a value: a text, a list, a table (`detail`)."""
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [scrub_all(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub_all(v) for k, v in value.items()}
    return value


def public_record(value: Any, key: str = "") -> Any:
    """A copy of a record for drawing on a public page: every text without its
    record addresses, codes and version labels, each list of `cites` by its
    sources only. A string without a space (an id, a reference) stays."""
    if key == "cites" and isinstance(value, list):
        return cite_sources(value)
    if isinstance(value, dict):
        return {k: public_record(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [public_record(v) for v in value]
    return scrub(value) if isinstance(value, str) and " " in value else value
