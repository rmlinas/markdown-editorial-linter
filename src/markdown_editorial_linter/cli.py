from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .config import ConfigError, load_config
from .rules import Finding, ReadError, lint_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="markdown-editorial-linter",
        description="Check a local Markdown file against editorial rules",
    )
    parser.add_argument("file", type=Path, help="Markdown file to read")
    parser.add_argument("--config", type=Path, help="YAML rules file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def _sorted(findings: Sequence[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda item: (item.line, item.code))


def render_text(path: Path, findings: Sequence[Finding]) -> str:
    lines = [f"{path}:{item.line}: {item.code}" for item in _sorted(findings)]
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def render_json(path: Path, findings: Sequence[Finding]) -> str:
    payload = {
        "file": str(path),
        "findings": [{"code": item.code, "line": item.line} for item in _sorted(findings)],
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        code = error.code
        return 2 if code not in (0, None) else 0
    try:
        config = load_config(args.config)
        findings = lint_file(args.file, config)
    except (ConfigError, ReadError) as error:
        print(str(error), file=sys.stderr)
        return 2
    if args.format == "json":
        output = render_json(args.file, findings)
    else:
        output = render_text(args.file, findings)
    if output:
        sys.stdout.write(output)
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
