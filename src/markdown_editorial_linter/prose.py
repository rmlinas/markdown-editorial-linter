from __future__ import annotations

import re
from dataclasses import dataclass

from markdown_it import MarkdownIt
from markdown_it.token import Token

_PARSER = MarkdownIt("commonmark", {"html": False})
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_URL_TEXT = re.compile(r"^(?:https?://|mailto:)\S+$", re.IGNORECASE)
_FRONTMATTER_FENCE = re.compile(r"^---[ \t]*$")


@dataclass(frozen=True)
class ProseSpan:
    text: str
    line: int


@dataclass(frozen=True)
class ProseView:
    text: str
    line_at: tuple[int, ...]
    spans: tuple[ProseSpan, ...]


@dataclass(frozen=True)
class Heading:
    level: int
    line: int


def _strip_bom(source: str) -> str:
    if source.startswith("\ufeff"):
        return source[1:]
    return source


def _blank_match(match: re.Match[str]) -> str:
    return "".join("\n" if char == "\n" else " " for char in match.group(0))


def _mask_comments(source: str) -> str:
    return _HTML_COMMENT.sub(_blank_match, source)


def split_frontmatter(source: str) -> tuple[str, int]:
    """Return body text and the 1-based file line where the body starts."""
    lines = source.splitlines(keepends=True)
    if not lines or not _FRONTMATTER_FENCE.match(lines[0].rstrip("\r\n")):
        return source, 1
    for index in range(1, len(lines)):
        if lines[index].rstrip("\r\n") in {"---", "..."}:
            return "".join(lines[index + 1 :]), index + 2
    return source, 1


def _append_prose(
    chars: list[str], lines: list[int], spans: list[ProseSpan], text: str, line: int
) -> None:
    if not text:
        return
    start_line = line
    buffer: list[str] = []
    current = line
    for char in text:
        chars.append(char)
        lines.append(current)
        buffer.append(char)
        if char == "\n":
            current += 1
    spans.append(ProseSpan("".join(buffer), start_line))


def _parse(source: str) -> list[Token]:
    return _PARSER.parse(source)


def extract_prose(source: str) -> ProseView:
    """Extract visible prose and map each character to an original file line.

    YAML frontmatter, fenced and indented code, inline code, HTML comments and
    link destinations are omitted. Visible link text is kept. Heading markers
    are omitted, while heading text remains available as prose.
    """
    source = _strip_bom(source)
    body, body_line = split_frontmatter(source)
    masked = _mask_comments(body)
    tokens = _parse(masked)
    chars: list[str] = []
    lines: list[int] = []
    spans: list[ProseSpan] = []
    block_open = False
    for token in tokens:
        if token.type in {"fence", "code_block", "html_block"}:
            continue
        if token.type != "inline":
            continue
        if block_open:
            separator_line = lines[-1] if lines else body_line
            _append_prose(chars, lines, spans, "\n\n", separator_line)
        block_open = True
        start = token.map[0] if token.map else 0
        current_line = body_line + start
        in_link = False
        link_href = ""
        for child in token.children or []:
            if child.type in {"softbreak", "hardbreak"}:
                _append_prose(chars, lines, spans, " ", current_line)
                current_line += 1
                continue
            if child.type == "code_inline":
                continue
            if child.type == "html_inline":
                continue
            if child.type == "link_open":
                in_link = True
                href = child.attrGet("href")
                link_href = href if isinstance(href, str) else ""
                continue
            if child.type == "link_close":
                in_link = False
                link_href = ""
                continue
            if child.type == "image":
                alt = child.content.strip()
                if alt and not _URL_TEXT.match(alt):
                    _append_prose(chars, lines, spans, alt, current_line)
                continue
            if child.type != "text":
                continue
            text = child.content
            if _URL_TEXT.match(text.strip()):
                continue
            if in_link and text.strip() == link_href.strip():
                continue
            _append_prose(chars, lines, spans, text, current_line)
    return ProseView("".join(chars), tuple(lines), tuple(spans))


def extract_headings(source: str) -> tuple[Heading, ...]:
    """Collect heading levels and original file lines from the CommonMark parser."""
    source = _strip_bom(source)
    body, body_line = split_frontmatter(source)
    masked = _mask_comments(body)
    tokens = _parse(masked)
    headings: list[Heading] = []
    for token in tokens:
        if token.type != "heading_open":
            continue
        map_start = token.map[0] if token.map else 0
        headings.append(Heading(level=int(token.tag[1:]), line=body_line + map_start))
    return tuple(headings)
