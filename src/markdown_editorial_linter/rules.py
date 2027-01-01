from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import EditorialConfig
from .prose import ProseView, extract_prose


class ReadError(OSError):
    """Raised when a Markdown file cannot be read as UTF-8 text."""


@dataclass(frozen=True)
class Finding:
    code: str
    line: int


def read_markdown(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ReadError("Markdown file could not be read") from error
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ReadError("Markdown file is not valid UTF-8") from error


def _first_content_line(view: ProseView, start: int, end: int) -> int:
    for index in range(start, min(end, len(view.line_at))):
        if not view.text[index].isspace():
            return view.line_at[index]
    if 0 <= start < len(view.line_at):
        return view.line_at[start]
    return 1


def _word_count(sentence: str) -> int:
    return len(sentence.split())


def _sentences(view: ProseView) -> list[tuple[str, int]]:
    text = view.text
    results: list[tuple[str, int]] = []
    paragraph_start = 0
    index = 0
    length = len(text)

    def emit(chunk: str, abs_start: int) -> None:
        stripped = chunk.strip()
        if not stripped:
            return
        leading = len(chunk) - len(chunk.lstrip())
        start = abs_start + leading
        results.append((stripped, _first_content_line(view, start, start + len(stripped))))

    def emit_paragraph(paragraph: str, abs_start: int) -> None:
        cursor = 0
        for offset, char in enumerate(paragraph):
            if char in ".!?":
                emit(paragraph[cursor : offset + 1], abs_start + cursor)
                cursor = offset + 1
        emit(paragraph[cursor:], abs_start + cursor)

    while index < length:
        if text.startswith("\n\n", index):
            emit_paragraph(text[paragraph_start:index], paragraph_start)
            index += 2
            paragraph_start = index
            continue
        index += 1
    emit_paragraph(text[paragraph_start:], paragraph_start)
    return results


def _phrase_hits(view: ProseView, phrase: str) -> list[int]:
    haystack = view.text
    needle = phrase.casefold()
    if not needle:
        return []
    folded = haystack.casefold()
    hits: list[int] = []
    if len(folded) == len(haystack) and len(view.line_at) == len(haystack):
        start = 0
        while True:
            found = folded.find(needle, start)
            if found < 0:
                break
            hits.append(view.line_at[found])
            start = found + max(len(needle), 1)
        return hits
    # Full Unicode case folding can expand one character into several.
    # Map each folded position to the original source line.
    folded_lines = [
        view.line_at[index]
        for index, char in enumerate(haystack)
        for _ in char.casefold()
    ]
    start = 0
    while True:
        found = folded.find(needle, start)
        if found < 0:
            break
        hits.append(folded_lines[found])
        start = found + len(needle)
    return hits


def prose_findings(view: ProseView, config: EditorialConfig) -> list[Finding]:
    findings: list[Finding] = []
    for phrase in config.forbidden_phrases:
        for line in _phrase_hits(view, phrase):
            findings.append(Finding("FORBIDDEN_PHRASE", line))
    maximum = config.max_sentence_words
    if maximum is not None:
        for sentence, line in _sentences(view):
            if _word_count(sentence) > maximum:
                findings.append(Finding("MAX_SENTENCE_WORDS", line))
    return findings


def lint_source(source: str, config: EditorialConfig) -> list[Finding]:
    from .headings import lint_headings

    findings = prose_findings(extract_prose(source), config)
    findings.extend(lint_headings(source, config))
    findings.sort(key=lambda item: (item.line, item.code))
    return findings


def lint_file(path: Path, config: EditorialConfig) -> list[Finding]:
    return lint_source(read_markdown(path), config)
