# Editorial example

Synthetic English article and YAML rules. From the package root:

```bash
markdown-editorial-linter examples/article.md --config examples/rules.yml --format text
markdown-editorial-linter examples/article.md --config examples/rules.yml --format json
```

The configuration enables forbidden phrases, a sentence word limit, a single H1 requirement and heading-skip checks. Phrases inside comments, code, URLs and YAML metadata are ignored. Reports include the rule code and source line without copying the matching sentence or phrase. The command is read-only.
