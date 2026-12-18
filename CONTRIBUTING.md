# Contributing

## Requirements

- Keep all runtime code compatible with Python 3.10+ and the Python standard library.
- Do not add pip dependencies, paid API requirements, or network-dependent unit tests.
- Never infer venue ranks: persist `None` when a journal quartile or conference rank is not verified.
- Preserve existing metadata, cite keys, source scopes, and manual literature-matrix notes.

## Tests

Run the complete deterministic offline suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

Tests should use fixtures or mocked HTTP calls and must not require live APIs. Add focused
coverage for new behavior and keep the README test count synchronized with the suite.

## Changes

Keep `SKILL.md` below 85 lines, document user-facing CLI changes in both READMEs, and
update `CHANGELOG.md` for release-level changes. Use the existing shell and PowerShell
installer conventions; do not commit generated research outputs or credentials.
