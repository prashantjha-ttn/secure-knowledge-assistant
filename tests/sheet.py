"""Parse tests/test_questions_all.md. This is not a second question bank."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SHEET_PATH = Path(__file__).resolve().parent / "test_questions_all.md"

TEAM_FOR_KEY = {
    "hr": "HR",
    "finance": "FINANCE",
    "general": "ENGINEERING",
    "any": "ENGINEERING",
}


@dataclass(frozen=True)
class SheetQuestion:
    case_id: str
    key: str
    team: str
    question: str
    expected_answer: str
    expected_citation: str
    kind: str


def load_sheet() -> str:
    """Return the original test sheet text."""
    return SHEET_PATH.read_text(encoding="utf-8")


def _rows_between(text: str, start: str, end: str) -> list[list[str]]:
    start_idx = text.index(start)
    end_idx = text.index(end, start_idx + 1)
    block = text[start_idx:end_idx]
    rows: list[list[str]] = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|$", stripped.replace("----", "-")):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells[0] in {"#", "\\#"} or cells[0].startswith(":"):
            continue
        if not re.match(r"^[A-Z]?\d+$", cells[0].replace("\\", "")):
            continue
        rows.append(cells)
    return rows


def parse_questions() -> list[SheetQuestion]:
    """Load numbered questions 1-44 from the dedicated sheet."""
    text = load_sheet()
    questions: list[SheetQuestion] = []
    for cells in _rows_between(text, "## 3\\.", "## 4\\."):
        case_id, key, question, expected, citation = cells[:5]
        questions.append(
            SheetQuestion(
                case_id=case_id,
                key=key,
                team=TEAM_FOR_KEY[key],
                question=question,
                expected_answer=expected,
                expected_citation=citation,
                kind="lookup",
            )
        )
    for cells in _rows_between(text, "## 4\\.", "## 5\\."):
        case_id, question, expected, citation = cells[:4]
        questions.append(
            SheetQuestion(
                case_id=case_id,
                key="general",
                team="ENGINEERING",
                question=question,
                expected_answer=expected,
                expected_citation=citation,
                kind="lookup",
            )
        )
    for cells in _rows_between(text, "## 5\\.", "## 6\\."):
        case_id, question, expected, _wrong = cells[:4]
        questions.append(
            SheetQuestion(
                case_id=case_id,
                key="general",
                team="ENGINEERING",
                question=question,
                expected_answer=expected,
                expected_citation=expected,
                kind="lookup",
            )
        )
    for cells in _rows_between(text, "## 6\\.", "## 7\\."):
        case_id, key, question, why = cells[:4]
        questions.append(
            SheetQuestion(
                case_id=case_id,
                key=key,
                team=TEAM_FOR_KEY[key],
                question=question,
                expected_answer="I don't know",
                expected_citation=why,
                kind="refusal",
            )
        )
    return questions


def lookup_questions() -> list[SheetQuestion]:
    return [item for item in parse_questions() if item.kind == "lookup"]


def refusal_questions() -> list[SheetQuestion]:
    return [item for item in parse_questions() if item.kind == "refusal"]
