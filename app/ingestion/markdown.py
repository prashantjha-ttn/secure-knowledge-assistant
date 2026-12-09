"""Split Markdown into heading sections without a parser dependency."""

import re
from dataclasses import dataclass

_FRONT_MATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)
_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$")


@dataclass(frozen=True)
class ParsedSection:
    """One embeddable slice of a Markdown document."""

    section_heading: str
    heading_path: str
    content: str
    part: int | None


@dataclass
class _OpenHeading:
    level: int
    title: str


def parse_markdown(
    text: str,
    *,
    max_chars: int,
    overlap_chars: int,
) -> list[ParsedSection]:
    """Return heading sections, splitting only oversized bodies on blank lines."""
    body = _FRONT_MATTER.sub("", text, count=1)
    sections: list[ParsedSection] = []
    for heading, path, content in _heading_sections(body):
        parts = _split_content(content, max_chars, overlap_chars)
        if len(parts) == 1:
            sections.append(ParsedSection(heading, path, parts[0], None))
            continue
        sections.extend(
            ParsedSection(heading, path, part, index)
            for index, part in enumerate(parts, start=1)
        )
    return sections


def _heading_sections(text: str) -> list[tuple[str, str, str]]:
    stack: list[_OpenHeading] = []
    body: list[str] = []
    sections: list[tuple[str, str, str]] = []
    in_fence = False

    def flush() -> None:
        content = "\n".join(body).strip()
        body.clear()
        if not stack or not content:
            return
        path = " / ".join(item.title for item in stack)
        sections.append((stack[-1].title, path, content))

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            body.append(line)
            continue
        if not in_fence:
            match = _HEADING.match(line)
            if match is not None:
                flush()
                level = len(match.group(1))
                title = match.group(2).strip()
                while stack and stack[-1].level >= level:
                    stack.pop()
                stack.append(_OpenHeading(level, title))
                continue
        body.append(line)
    flush()
    return sections


def _split_content(content: str, max_chars: int, overlap_chars: int) -> list[str]:
    if max_chars < 1 or len(content) <= max_chars:
        return [content]
    blocks = [block.strip() for block in re.split(r"\n\s*\n", content) if block.strip()]
    if len(blocks) <= 1:
        return [content]
    chunks: list[list[str]] = [[]]
    for block in blocks:
        candidate = "\n\n".join([*chunks[-1], block]) if chunks[-1] else block
        if chunks[-1] and len(candidate) > max_chars:
            chunks.append([block])
        else:
            chunks[-1].append(block)
    rendered = ["\n\n".join(chunk) for chunk in chunks if chunk]
    if len(rendered) <= 1 or overlap_chars <= 0:
        return rendered
    overlapped = [rendered[0]]
    for index in range(1, len(rendered)):
        tail = rendered[index - 1][-overlap_chars:]
        overlapped.append(f"{tail}\n\n{rendered[index]}")
    return overlapped
