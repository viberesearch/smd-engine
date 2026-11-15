"""Text measurement, wrapping and interface labels for renderers.

Board and kind labels are profile data (profiles/*.yaml); LABELS holds the
engine's own strings."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any
from xml.sax.saxutils import escape

from smd_engine.redline import last_observed, outside
from smd_engine.verdict import rule_line

if TYPE_CHECKING:
    from smd_engine.profile import Profile

CHAR_WIDTH = 0.56  # average glyph width as a share of font size, Latin and Cyrillic
SCREEN_CHARS = 60  # a screen label longer than this is cut unless `short` is given

LABELS: dict[str, dict[str, Any]] = {
    "ru": {
        "small": "малая",
        "big": "большая",
        "cycle": "цикл",
        "version": "версия",
        "transitions": "Переходы",
        "qualifications": "Квалификации",
        "lineage": "жёлтым — элементы с происхождением",
        "epistemic": "курсивом — гипотеза или не проверено",
        "state": "Состояние",
        "accepted": "принято",
        "open": "открыто",
        "next": "следующий ход",
        "status": {"open": "открыто", "partly": "частично", "closed": "закрыто"},
        "moves": "Структурные ходы",
        "more": "ещё на доске",
        "fillers": "кто может занять",
        "pace": "меняется за",
        # Field names of elements and records, one table for every renderer:
        # the page, the index and the frames put them before the value, the
        # graph and the vault before an `extra` entry, the digest on the line.
        "fields": {
            "pace": "темп изменения",
            "vsm_system": "системы (Бир)",
            "threshold": "порог",
            "recovery_time": "срок восстановления",
            "of_whole": "модель целого (Бир)",
            "written": "записана",
            "ai": "участие ИИ",
            "red_line": "красная линия",
            "acts_as": "занимает место",
            "stance": "позиция",
            "lives_in": "живёт в",
            "tempos": "темпы",
            "horizon": "горизонт",
            "covers": "охватывает",
            "action": "чем проверяем",
            "observe": "что наблюдаем",
            "revise_if": "что пересмотрим",
            "competes": "что с чем конкурирует",
            "test": "проверяется гипотезой",
            "cooperation": "кооперация",
            "result": "результат",
            "changes": "что меняет на досках",
            "type": "тип гипотезы",
            "rule": "правило решения",
            "observed": "наблюдено",
            "basis": "основание порога",
        },
        # Words of the fixed values of a record, by field (value_word); a value
        # with no word here is shown as recorded.
        "values": {
            "acts_as": {
                "organiser": "организатор",
                "leader": "руководитель",
                "manager": "управляющий",
                "politician": "политик",
                "functionary": "функционер",
            },
            "stance": {
                "inside": "внутренняя",
                "reflexive": "рефлексивная",
                "external": "внешняя",
            },
            # how AI takes part in a role or a function
            "ai": {"assists": "ИИ помогает", "performs": "выполняет ИИ"},
            # who brought an element or a thesis in (`voice`)
            "voice": {
                "group": "группа",
                "participant": "участник",
                "moderator": "модератор",
                "expert": "эксперт",
                "organisers": "организаторы",
                "ai": "ИИ",
            },
            "epistemic": {
                "stated": "заявлено",
                "hypothesis": "гипотеза",
                "unverified": "не проверено",
                "checked": "проверено",
            },
            "frame_state": {"old": "старая", "new": "новая"},
            "move_status": {
                "candidate": "кандидат",
                "accepted": "принят",
                "rejected": "отклонён",
            },
            "record_status": {
                "draft": "черновик",
                "extracted": "извлечено",
                "verified": "сверено",
            },
            # what a `flow` carries (functional-plan.md §4)
            "carries": {
                "money": "деньги",
                "material": "материал",
                "product": "продукт",
                "information": "информация",
            },
            # a hypothesis's `type` (field-result.md §0.1)
            "hyp_type": {
                "core": "ядро программы",
                "product": "методологический продукт",
                "claim": "эмпирическое утверждение",
                "estimate": "оценка",
                "probe": "разведка",
                "design": "проектное решение",
            },
            # a thesis: its belt (GP1987) and its kind
            "belt": {"md": "мД", "mk": "М-К", "m": "М"},
            "thesis_kind": {
                "statement": "утверждение",
                "difficulty": "затруднение",
                "task": "задача",
                "problem": "проблема",
                "question": "вопрос",
            },
        },
        # words of the Markdown digest's element line
        "line": {
            "in": "в",
            "fillers": "кто может занять",
            "seen_from": "с позиции",
            "lineage": "происхождение",
            "move": "ход",
            "from": "из",
            "via": "через",
            "return": "путь назад",
        },
        # other words of the Markdown digest; record fields (`action`,
        # `cooperation`, `test`, ...) take their labels from "fields"
        "digest": {
            "board_of": "доска по шаблону",
            "unfolds": "развёртывает",
            "revises": "пересматривает",
            "version": "версия",
        },
        # words of the core view (`smd status`, status.py)
        "core": {
            "open_k": "Открытые и частично закрытые K",
            "testing": "Гипотезы в проверке",
            "untested": "Непроверенные гипотезы по охвату (предложение; выбирает группа)",
            "reach": "охват",
            "waiting": "Ждут подписи человека",
            "w_variants": "варианты тезисов от ИИ",
            "w_moves": "ходы-кандидаты",
            "w_k": "K от ИИ",
            "w_h": "H от ИИ",
            "counts": "Счёт",
            "boards": "по доскам",
            "kinds": "по видам",
            "more": "и ещё {n}",
            "none": "нет",
            "verdicts": "Вердикт по правилу решения (предложение; подписывает группа)",
            "verdict": {
                "too_few": "мало случаев, остаётся в проверке",
                "refuted": "опровергнуто",
                "confirmed": "подтверждено",
                "inconclusive": "не решено, остаётся в проверке",
                "outside_domain": "выборка вне области правила, предложения нет",
            },
            "no_share": "порог не доля строго между 0 и 1, предложения нет",
            "ai_share": "функции: выполняет ИИ {n}, ИИ помогает {k}, из {m}",
            "breaches": "Красные линии с нарушением",
            "breach": "вне линии с {start} по {end} ({days})",
            "still": "и сейчас",
        },
        # words of a red line's `line` and its last observation
        "line_words": {
            "between": "от {min} до {max}",
            "at_least": "не ниже {min}",
            "at_most": "не выше {max}",
            "yes": "да",
            "no": "нет",
            "expected": "ожидается",
            "since_until": "с {since} по {until}",
            "until": "по {until}",
            "recovery": "восстановление {days}",
            "on": "{value} на {date}",
            "inside": "в коридоре",
            "outside": "вне коридора",
            "kept": "соблюдается",
            "broken": "нарушено",
        },
        "details": "Таблицы элементов",
        "relations": "Связи",
        "elements": "Элементы",
        "record_boards": "Доски записи",
        "columns": ["К", "статус", "текст", "кто", "источники"],
        "el_columns": ["id", "доска", "вид", "подпись", "источники"],
        "theses": "Тезисы",
        "signoffs": "Подписи",
        "hypotheses": "Гипотезы",
        "ontology": "Онтология",
        "valid_for": "для позиций",
        "o_columns": ["О", "объект", "для позиций", "кооперация", "проверка"],
        "difficulty": "что не получилось",
        "hyp_status": {
            "untested": "не проверено",
            "testing": "проверяем",
            "confirmed": "подтверждено",
            "refuted": "опровергнуто",
        },
        "th_columns": ["тезис", "адрес источника", "чей голос", "статус"],
        "h_columns": ["Г", "статус", "что предполагаем", "чем проверяем", "результат"],
        "s_columns": ["функция", "цель", "кто", "основания"],
        "index": {
            "suffix": "указатель",
            "file": "Файл записи",
            "hint": "«YAML:N» открывает строку в VS Code; ссылки на PDF открывают страницу.",
            "hint_relative": "«YAML:N» — номер строки в файле записи; "
            "ссылки на PDF открывают страницу.",
            "web": "сеть",
            "no_file": "локального файла нет",
            "no_entry": "нет в реестре",
            "k_columns": ["id", "статус", "текст", "цели", "заметка", "источники"],
            "t_columns": [
                "id",
                "голос, статус",
                "утверждение",
                "питает / о чём",
                "заметка",
                "источники",
            ],
            "h_columns": [
                "id",
                "статус",
                "что предполагаем",
                "чем проверяем",
                "что пересмотрим",
                "цели, К",
                "охват (предложение)",
                "источники",
            ],
            "o_columns": [
                "id",
                "объект",
                "для позиций",
                "кооперация, проверка",
                "заметка",
                "источники",
            ],
            "s_columns": ["функция", "цель", "кто, когда", "заметка", "источники"],
            "e_columns": [
                "id",
                "доска",
                "вид",
                "экран",
                "полный текст",
                "исполнители",
                "источники",
            ],
            "b_columns": [
                "id",
                "шаблон",
                "доска",
                "с позиции",
                "развёртывает",
                "источники",
            ],
            "f_title": "Потоки: что по ним передаётся",
            "f_columns": ["откуда", "куда", "передаётся", "подпись", "источники"],
            "src_title": "Источники, на которые ссылается запись",
            "src_columns": ["id", "название", "где лежит"],
        },
        # SessionFlow frame 03, the six labels verbatim.
        "thesis_status": {
            "voiced": "Прозвучало в группе",
            "assumption": "Предположение участников",
            "proposal": "Предложение модератора / эксперта",
            "ai_variant": "Вариант формулировки от ИИ",
            "refined": "Уточнено группой после записи",
            "open": "Оставляем открытым",
        },
        # One per sign-off function of the board_set schema (tests check the enum).
        "signoff": {
            "close_k": "закрыть квалификацию",
            "partly_k": "частично закрыть квалификацию",
            "reopen_k": "вновь открыть квалификацию",
            "accept_move": "принять ход",
            "reject_move": "отклонить ход",
            "accept_thesis": "принять уточнение тезиса",
            "accept_result": "принять результат проверки",
            "verify_record": "запись сверена с источником",
        },
    },
    "en": {
        "small": "small",
        "big": "big",
        "cycle": "cycle",
        "version": "version",
        "transitions": "Transitions",
        "qualifications": "Qualifications",
        "lineage": "yellow: elements with a lineage tag",
        "epistemic": "italic: hypothesis or unverified",
        "state": "State",
        "accepted": "accepted",
        "open": "open",
        "next": "next move",
        "status": {"open": "open", "partly": "partly", "closed": "closed"},
        "moves": "Structural moves",
        "more": "more on this board",
        "fillers": "who can occupy",
        "pace": "changes every",
        "fields": {
            "pace": "pace",
            "vsm_system": "systems (Beer)",
            "threshold": "threshold",
            "recovery_time": "recovery time",
            "of_whole": "model of the whole (Beer)",
            "written": "written down",
            "ai": "AI's part",
            "red_line": "red line",
            "acts_as": "acts as",
            "stance": "stance",
            "lives_in": "lives in",
            "tempos": "tempos",
            "horizon": "horizon",
            "covers": "covers",
            "action": "test",
            "observe": "observe",
            "revise_if": "revise if",
            "competes": "competes",
            "test": "tested by hypothesis",
            "cooperation": "cooperation",
            "result": "result",
            "changes": "changes",
            "type": "type",
            "rule": "decision rule",
            "observed": "observed",
            "basis": "threshold basis",
        },
        "values": {
            "acts_as": {
                "organiser": "organiser",
                "leader": "leader",
                "manager": "manager",
                "politician": "politician",
                "functionary": "functionary",
            },
            "stance": {
                "inside": "inside",
                "reflexive": "reflexive",
                "external": "external",
            },
            "ai": {"assists": "AI assists", "performs": "AI performs"},
            "carries": {
                "money": "money",
                "material": "material",
                "product": "product",
                "information": "information",
            },
            "hyp_type": {
                "core": "core of the programme",
                "product": "methodological product",
                "claim": "empirical claim",
                "estimate": "estimate",
                "probe": "probe",
                "design": "design choice",
            },
            # the other fixed values (voice, epistemic status, move status,
            # ...) are shown by their ids on the English pages
        },
        "line": {
            "in": "in",
            "fillers": "fillers",
            "seen_from": "seen from",
            "lineage": "lineage",
            "move": "move",
            "from": "from",
            "via": "via",
            "return": "way back",
        },
        # the English digest names `action` and `test` by the field names, as
        # it always has; the page labels them "test" and "tested by hypothesis"
        "digest": {
            "board_of": "board of",
            "unfolds": "unfolds",
            "revises": "revises",
            "version": "version",
            "action": "action",
            "test": "test",
        },
        # words of the core view (`smd status`, status.py)
        "core": {
            "open_k": "Open and partly answered K",
            "testing": "Hypotheses in testing",
            "untested": "Untested hypotheses by reach (a proposal; the group chooses)",
            "reach": "reach",
            "waiting": "Waiting for a human sign-off",
            "w_variants": "AI variants of theses",
            "w_moves": "candidate moves",
            "w_k": "K drafted by AI",
            "w_h": "H drafted by AI",
            "counts": "Counts",
            "boards": "by board",
            "kinds": "by kind",
            "more": "and {n} more",
            "none": "none",
            "verdicts": "Verdicts by the decision rule (a proposal; the group signs)",
            "verdict": {
                "too_few": "too few cases, stays testing",
                "refuted": "refuted",
                "confirmed": "confirmed",
                "inconclusive": "inconclusive, stays testing",
                "outside_domain": "the sample is outside the rule's domain, no proposal",
            },
            "no_share": "the threshold is not a share strictly between 0 and 1, no proposal",
            "ai_share": "functions: AI performs {n}, AI assists {k}, of {m}",
            "breaches": "Red lines breached",
            "breach": "outside the line from {start} to {end} ({days})",
            "still": "still outside",
        },
        "line_words": {
            "between": "from {min} to {max}",
            "at_least": "at least {min}",
            "at_most": "at most {max}",
            "yes": "yes",
            "no": "no",
            "expected": "expected",
            "since_until": "from {since} to {until}",
            "until": "until {until}",
            "recovery": "recovery {days}",
            "on": "{value} on {date}",
            "inside": "inside the corridor",
            "outside": "outside the corridor",
            "kept": "kept",
            "broken": "broken",
        },
        "details": "Element tables",
        "relations": "Relations",
        "elements": "Elements",
        "record_boards": "Record boards",
        "columns": ["K", "status", "text", "by", "cites"],
        "el_columns": ["id", "board", "kind", "label", "cites"],
        "theses": "Theses",
        "signoffs": "Sign-offs",
        "hypotheses": "Hypotheses",
        "ontology": "Ontology",
        "valid_for": "valid for",
        "o_columns": ["O", "object", "valid for", "cooperation", "test"],
        "difficulty": "what failed",
        "hyp_status": {
            "untested": "untested",
            "testing": "testing",
            "confirmed": "confirmed",
            "refuted": "refuted",
        },
        "th_columns": ["thesis", "source address", "voice", "status"],
        "h_columns": ["H", "status", "assumes", "test", "result"],
        "s_columns": ["function", "target", "by", "grounds"],
        "index": {
            "suffix": "index",
            "file": "Record file",
            "hint": '"YAML:N" opens the line in VS Code; PDF links open the page.',
            "hint_relative": '"YAML:N" is the line in the record file; '
            "PDF links open the page.",
            "web": "web",
            "no_file": "no local file",
            "no_entry": "not in the manifest",
            "k_columns": ["id", "status", "text", "targets", "note", "cites"],
            "t_columns": [
                "id",
                "voice, status",
                "claim",
                "feeds / about",
                "note",
                "cites",
            ],
            "h_columns": [
                "id",
                "status",
                "assumes",
                "test",
                "revise if",
                "targets, K",
                "reach (proposal)",
                "cites",
            ],
            "o_columns": [
                "id",
                "object",
                "valid for",
                "cooperation, test",
                "note",
                "cites",
            ],
            "s_columns": ["function", "target", "by, date", "note", "cites"],
            "e_columns": [
                "id",
                "board",
                "kind",
                "screen",
                "full text",
                "fillers",
                "cites",
            ],
            "b_columns": ["id", "template", "board", "seen from", "unfolds", "cites"],
            "f_title": "Flows: what they carry",
            "f_columns": ["from", "to", "carries", "label", "cites"],
            "src_title": "Sources the record cites",
            "src_columns": ["id", "title", "where it is"],
        },
        "thesis_status": {
            "voiced": "voiced in the group",
            "assumption": "participants' assumption",
            "proposal": "moderator or expert proposal",
            "ai_variant": "AI wording variant",
            "refined": "refined by the group after the recording",
            "open": "left open",
        },
        "signoff": {
            "close_k": "close the qualification",
            "partly_k": "partly close the qualification",
            "reopen_k": "reopen the qualification",
            "accept_move": "accept the move",
            "reject_move": "reject the move",
            "accept_thesis": "accept the refined thesis",
            "accept_result": "accept the test result",
            "verify_record": "record checked against the source",
        },
    },
}

# The Russian pages name the sign-off functions by the words of "signoff".
LABELS["ru"]["values"]["function"] = LABELS["ru"]["signoff"]
# The graph's details panel names the status of a thesis, a hypothesis and a K
# by the words the page and the index use, in both languages.
for _lang in ("ru", "en"):
    LABELS[_lang]["values"]["thesis_status"] = LABELS[_lang]["thesis_status"]
    LABELS[_lang]["values"]["hyp_status"] = LABELS[_lang]["hyp_status"]
    LABELS[_lang]["values"]["k_status"] = LABELS[_lang]["status"]

# Names of the structural moves (docs/method/structural-moves.md) by language.
MOVE_NAMES: dict[str, dict[str, str]] = {
    "ru": {
        "adjoin": "добавить измерение (α)",
        "rescale": "сменить масштаб (ρ)",
        "respecify": "переопределить связи (τ)",
        "glue": "склеить с другой областью (γ)",
    },
    "en": {
        "adjoin": "adjoin a dimension (α)",
        "rescale": "rescale (ρ)",
        "respecify": "re-specify (τ)",
        "glue": "glue across domains (γ)",
    },
}


def value_word(field: str, value: str, lang: str) -> str:
    """A fixed value of a record (`voice`, `epistemic`, `move.status` as
    `move_status`, the record's `status` as `record_status`, a thesis's `belt`
    and `kind` as `thesis_kind`, a sign-off's `function`, the `status` of a
    thesis, a hypothesis and a K as `thesis_status`, `hyp_status`, `k_status`)
    as its word in the language; a value the language has no word for is shown
    as recorded, as the English pages show the ids."""
    words: dict[str, str] = LABELS[lang]["values"].get(field, {})
    return words.get(value, value)


def rule_text(rule: dict[str, Any], lang: str) -> str:
    """A decision rule as `доля 55+ < 0.2, n >= 30 (основание порога: ...)`."""
    basis = rule.get("basis")
    words = LABELS[lang]["fields"]
    return rule_line(rule) + (f" ({words['basis']}: {basis})" if basis else "")


def observed_text(obs: dict[str, Any], lang: str = "ru") -> str:
    """What the field gave for the rule: `12/40 (s7)`, and `, unknown 9` when
    cases with a missing outcome are named."""
    out = f"{obs['k']}/{obs['n']} ({obs['artefact']})"
    if obs.get("unknown"):
        word = "неизвестно" if lang == "ru" else "unknown"
        out += f", {word} {obs['unknown']}"
    return out


def hypothesis_parts(h: dict[str, Any], lang: str) -> dict[str, str]:
    """The typed-standard fields of a hypothesis as plain text, by field:
    `type` as its word, `rule` and `observed`; fields it lacks are left out."""
    out: dict[str, str] = {}
    if "type" in h:
        out["type"] = value_word("hyp_type", h["type"], lang)
    if "rule" in h:
        out["rule"] = rule_text(h["rule"], lang)
    if "observed" in h:
        out["observed"] = observed_text(h["observed"], lang)
    return out


def board_text(
    profile: Profile, el: dict[str, Any], lang: str, short: bool = False
) -> str:
    """The board an element stands on, by its label (by its short name with
    `short`), and its half in the language: `Ситуация / малая`."""
    half = el.get("half")
    name = profile.board_short if short else profile.board_label
    label = name(el["board"], lang)
    return label + (f" / {LABELS[lang][half]}" if half else "")


def state_cycle(data: dict[str, Any]) -> str:
    """The cycle a header names: `state.version` when set (a patched board is at
    5.31, not 5), else the record's cycle."""
    version = (data.get("state") or {}).get("version")
    return str(version) if version else str(data["cycle"])


def state_date(data: dict[str, Any]) -> Any:
    """The date a header names: `state.date` when set (the date of the last
    patch applied), else the record's date."""
    return (data.get("state") or {}).get("date") or data.get("date")


def public_version(data: dict[str, Any], lang: str = "ru") -> str:
    """The public profile's words for the board's state, `версия 2.31 · 2026-03-14`:
    the version (`state.version`, else the cycle) and the date when there is one;
    no case id and no record status."""
    words = [f"{LABELS[lang]['version']} {state_cycle(data)}", state_date(data)]
    return " · ".join(str(w) for w in words if w)


def header_line(data: dict[str, Any], lang: str = "ru", public: bool = False) -> str:
    """The screen's first line, above the title: case, cycle, record status and
    date (`example-bakeries · цикл 2.31 · черновик · 2026-03-14` before upper
    case); with
    `public`, only the version and the date. The record is not changed."""
    if public:
        return public_version(data, lang)
    return " · ".join(
        str(v)
        for v in (
            data.get("case"),
            f"{LABELS[lang]['cycle']} {state_cycle(data)}",
            value_word("record_status", data["status"], lang),
            state_date(data),
        )
        if v
    )


def title_line(data: dict[str, Any], lang: str = "ru", public: bool = False) -> str:
    """The record's title and, when `state.version` is set, its cycle: `title · цикл 0.2`.
    With `public`, the title, the version and the date: `title · версия 0.2 · 2026-03-14`.
    """
    if public:
        return f"{data['title']} · {public_version(data, lang)}"
    version = (data.get("state") or {}).get("version")
    if not version:
        return str(data["title"])
    return f"{data['title']} · {LABELS[lang]['cycle']} {version}"


def cut(text: str, limit: int = SCREEN_CHARS) -> str:
    """The text, or its first words up to `limit` characters and an ellipsis."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    head = text[: limit - 1]
    if " " in head:
        head = head[: head.rfind(" ")]
    return head.rstrip(" ,;:—-") + "…"


def screen_label(item: dict[str, Any], field: str = "label") -> str:
    """What the screen shows for an element (`label`) or a K (`text`): `short`
    when given, otherwise the full text, cut to SCREEN_CHARS."""
    return cut(str(item.get("short") or item[field]))


def text_width(text: str, size: float) -> float:
    return len(text) * size * CHAR_WIDTH


def wrap(text: str, max_width: float, size: float) -> list[str]:
    """Greedy word wrap by estimated width; long words are cut."""
    limit = max(4, int(max_width / (size * CHAR_WIDTH)))
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            while len(word) > limit:
                if line:
                    lines.append(line)
                    line = ""
                lines.append(word[:limit])
                word = word[limit:]
            candidate = f"{line} {word}".strip()
            if len(candidate) <= limit:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return [ln for ln in lines if ln] or [""]


def esc(text: str) -> str:
    return escape(text, {'"': "&quot;"})


CONTINUUM = ("lives_in", "tempos", "horizon", "covers")


def years_text(n: float, lang: str) -> str:
    """A number of years with the word in its form: in Russian 1 год, 2 года,
    5 лет, 21 год, 2.5 года; in English 1 year, 5 years."""
    if lang != "ru":
        return f"{n:g} {'year' if n == 1 else 'years'}"
    if n != int(n):
        return f"{n:g} года"
    k = int(n)
    if k % 10 == 1 and k % 100 != 11:
        return f"{k} год"
    if 2 <= k % 10 <= 4 and not 12 <= k % 100 <= 14:
        return f"{k} года"
    return f"{k} лет"


def _ref(entry: dict[str, Any]) -> str:
    """An entry of `lives_in` or `tempos`: its element id, else its text."""
    return str(entry["id"] if "id" in entry else entry["text"])


def continuum_parts(o: dict[str, Any], lang: str = "en") -> dict[str, str]:
    """The continuum fields of an ontology record as plain text, by field:
    `lives_in` and `covers` joined by commas, `tempos` as "<what> <n years>",
    `horizon` as "<n years>"; fields the record lacks are left out."""
    out: dict[str, str] = {}
    if o.get("lives_in"):
        out["lives_in"] = ", ".join(_ref(x) for x in o["lives_in"])
    if o.get("tempos"):
        out["tempos"] = ", ".join(
            f"{_ref(t)} {years_text(t['years'], lang)}" for t in o["tempos"]
        )
    if "horizon" in o:
        out["horizon"] = years_text(o["horizon"], lang)
    if o.get("covers"):
        out["covers"] = ", ".join(o["covers"])
    return out


def field_lines(parts: dict[str, str], lang: str) -> list[str]:
    """Fields given as plain text by field name, as "<label>: <text>" with the
    labels of LABELS[lang]["fields"]."""
    words = LABELS[lang]["fields"]
    return [f"{words.get(k, k)}: {v}" for k, v in parts.items()]


def continuum_lines(o: dict[str, Any], lang: str) -> list[str]:
    """The continuum fields as "<label>: <text>", labels in the language."""
    return field_lines(continuum_parts(o, lang), lang)


def pace_text(el: dict[str, Any], lang: str) -> str:
    """An element's `pace` as "<label> <n years>", empty without it."""
    if "pace" not in el:
        return ""
    return f"{LABELS[lang]['pace']} {years_text(el['pace'], lang)}"


def days_text(n: float, lang: str) -> str:
    """A number of days with the word in its form: in Russian 1 день, 2 дня,
    5 дней, 21 день, 0.5 дня; in English 1 day, 5 days."""
    if lang != "ru":
        return f"{n:g} {'day' if n == 1 else 'days'}"
    if n != int(n):
        return f"{n:g} дня"
    k = int(n)
    if k % 10 == 1 and k % 100 != 11:
        return f"{k} день"
    if 2 <= k % 10 <= 4 and not 12 <= k % 100 <= 14:
        return f"{k} дня"
    return f"{k} дней"


def beer_parts(el: dict[str, Any], lang: str = "en") -> dict[str, str]:
    """The Beer fields of an element as plain text, by field: `vsm_system`
    joined by commas, `threshold` as written, `recovery_time` as "<n days>",
    `of_whole` and `written` as yes when true; fields the element lacks are
    left out."""
    out: dict[str, str] = {}
    if el.get("vsm_system"):
        out["vsm_system"] = ", ".join(str(n) for n in el["vsm_system"])
    if el.get("threshold"):
        out["threshold"] = str(el["threshold"])
    if "recovery_time" in el:
        out["recovery_time"] = days_text(el["recovery_time"], lang)
    if el.get("of_whole") is True:
        out["of_whole"] = "да" if lang == "ru" else "yes"
    if el.get("written") is True:
        out["written"] = "да" if lang == "ru" else "yes"
    return out


def date_text(iso: str, lang: str) -> str:
    """An ISO date as 01.01.2027 on the Russian pages, as recorded otherwise."""
    if lang != "ru":
        return str(iso)
    y, m, d = str(iso)[:10].split("-")
    return f"{d}.{m}.{y}"


def number_text(n: float, lang: str) -> str:
    """A number in plain digits, never in scientific notation; in Russian the
    thousands are set off by a thin space and the decimal mark is a comma
    («1 000 000», «2,5»)."""
    text = format(Decimal(repr(n)).normalize(), "f")
    whole, _, frac = text.partition(".")
    if lang == "ru":
        sign = "-" if whole.startswith("-") else ""
        digits = whole.lstrip("-")
        groups: list[str] = []
        while digits:
            groups.insert(0, digits[-3:])
            digits = digits[:-3]
        whole = sign + "\u2009".join(groups)
    return whole + ((("," if lang == "ru" else ".") + frac) if frac else "")


def _value_text(line: dict[str, Any], value: Any, lang: str) -> str:
    words = LABELS[lang]["line_words"]
    if isinstance(value, bool):
        return str(words["yes" if value else "no"])
    unit = f" {line['unit']}" if line.get("unit") else ""
    return number_text(value, lang) + unit


def line_text(line: dict[str, Any], lang: str) -> str:
    """A red line in words: «доля ФОТ от 18 до 25 %, с 01.01.2027 по
    31.12.2031, восстановление 90 дней»."""
    words = LABELS[lang]["line_words"]
    metric = line.get("metric", "")
    if "expect" in line:
        value = _value_text(line, line["expect"], lang)
        head = f"{metric or words['expected']}: {value}"
    else:
        lo = number_text(line["min"], lang) if "min" in line else ""
        hi = _value_text(line, line["max"], lang) if "max" in line else ""
        if lo and hi:
            span = words["between"].format(min=lo, max=hi)
        elif lo:
            span = words["at_least"].format(min=_value_text(line, line["min"], lang))
        else:
            span = words["at_most"].format(max=hi)
        head = f"{metric} {span}".strip()
    parts = [head]
    until = date_text(line["until"], lang)
    if "since" in line:
        since = date_text(line["since"], lang)
        parts.append(words["since_until"].format(since=since, until=until))
    else:
        parts.append(words["until"].format(until=until))
    if "recovery_days" in line:
        parts.append(
            words["recovery"].format(days=days_text(line["recovery_days"], lang))
        )
    return ", ".join(parts)


def observed_value_text(line: dict[str, Any], obs: dict[str, Any], lang: str) -> str:
    """The last observation of a red line: «27 % на 01.03.2027, вне коридора»."""
    words = LABELS[lang]["line_words"]
    said = words["on"].format(
        value=_value_text(line, obs["value"], lang), date=date_text(obs["date"], lang)
    )
    out = outside(line, obs["value"])
    if "expect" in line:
        verdict = words["broken" if out else "kept"]
    else:
        verdict = words["outside" if out else "inside"]
    return f"{said}, {verdict}"


def ai_text(share: tuple[int, int, int], lang: str) -> str:
    """The AI share of the functions (validate/ai.py ai_share) as one line."""
    n, k, m = share
    return str(LABELS[lang]["core"]["ai_share"]).format(n=n, k=k, m=m)


def element_parts(el: dict[str, Any], lang: str = "en") -> dict[str, str]:
    """The fields of an element that the renderers show beside its label, as
    plain text by field: `pace` as "<n years>", the Beer fields (beer_parts),
    `acts_as`, `stance` and `ai` as their words in the language; a red line
    as its `line` in words (line_text) with the last observation, or as yes
    when it has no `line`; fields the element lacks are left out."""
    out: dict[str, str] = {}
    if "pace" in el:
        out["pace"] = years_text(el["pace"], lang)
    out |= beer_parts(el, lang)
    values = LABELS[lang]["values"]
    for key in ("acts_as", "stance", "ai"):
        if el.get(key):
            out[key] = values[key].get(el[key], str(el[key]))
    if el.get("line"):
        out["red_line"] = line_text(el["line"], lang)
        last = last_observed(el)
        if last is not None:
            out["observed"] = observed_value_text(el["line"], last, lang)
    elif el.get("red_line") is True:
        out["red_line"] = "да" if lang == "ru" else "yes"
    return out


def element_lines(el: dict[str, Any], lang: str) -> list[str]:
    """The fields of element_parts but `pace` as "<label>: <text>"; the page,
    the index and the frames write `pace` by pace_text."""
    parts = element_parts(el, lang)
    parts.pop("pace", None)
    return field_lines(parts, lang)
