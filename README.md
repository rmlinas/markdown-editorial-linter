# markdown-editorial-linter

Offline editorial checks for one local Markdown file. The command reads the file and an optional YAML rules document, then reports findings without changing the input.

## Screenshot

![Markdown Editorial Linter report for the example article](docs/screenshots/markdown-editorial-linter.png)

Captured from the included example article.

## Install

Python 3.11 or newer is required.

```bash
python -m pip install .
markdown-editorial-linter --help
```

A wheel can be built with `python -m build --wheel` and installed in a clean environment. No network access or API keys are required at runtime.

## Usage

```bash
markdown-editorial-linter FILE --config RULES --format text
markdown-editorial-linter FILE --config RULES --format json
```

`--config` is optional. With no configuration, every rule stays disabled and a readable file produces no findings. `--format` defaults to `text`.

Findings are sorted by source line and then by rule code. JSON output is stable across repeated runs.

### Exit codes

- `0`: the file was read and no findings were reported
- `1`: one or more findings were reported
- `2`: the Markdown file or rules file could not be read, or the rules file is invalid

## Rules

Rules live under an `editorial` mapping:

```yaml
editorial:
  forbidden_phrases:
    - very unique
  max_sentence_words: 8
  require_single_h1: true
  no_heading_skips: true
```

Unspecified rules are disabled. Unknown keys and invalid types are rejected.

| Code | Meaning |
| --- | --- |
| `FORBIDDEN_PHRASE` | A configured phrase appears in visible prose, compared with Unicode case folding |
| `MAX_SENTENCE_WORDS` | A prose sentence exceeds the configured word limit |
| `MISSING_H1` | No level-1 heading is present |
| `EXTRA_H1` | More than one level-1 heading is present |
| `HEADING_SKIP` | A heading increases the level by more than one |

Visible link text is checked. Link destinations, YAML frontmatter, fenced and indented code, inline code and HTML comments are ignored. Heading levels and lines come from a CommonMark parser, so a `#` inside code is not treated as a heading.

Sentences end at `.`, `!`, `?` or a paragraph boundary. A sentence whose word count equals `max_sentence_words` is accepted.

See [the synthetic example](examples/README.md).
