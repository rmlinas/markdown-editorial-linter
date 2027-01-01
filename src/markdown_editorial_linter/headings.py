from __future__ import annotations

from .config import EditorialConfig
from .prose import Heading, extract_headings
from .rules import Finding


def heading_findings(headings: tuple[Heading, ...], config: EditorialConfig) -> list[Finding]:
    findings: list[Finding] = []
    if config.require_single_h1:
        h1_lines = [item.line for item in headings if item.level == 1]
        if not h1_lines:
            findings.append(Finding("MISSING_H1", 1))
        for line in h1_lines[1:]:
            findings.append(Finding("EXTRA_H1", line))
    if config.no_heading_skips:
        previous: int | None = None
        for item in headings:
            if previous is not None and item.level > previous + 1:
                findings.append(Finding("HEADING_SKIP", item.line))
            previous = item.level
    return findings


def lint_headings(source: str, config: EditorialConfig) -> list[Finding]:
    return heading_findings(extract_headings(source), config)
