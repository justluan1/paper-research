# Changelog

All notable changes to this project are documented here.

## [1.1.0] - 2026-12-18

### Fixed
- Avoid unsupported `Path.write_text(newline=...)` usage and pin the Ubuntu runner to 22.04 for stable CI.

### Added
- Conservative venue ranking with OpenAlex journal quartiles and a built-in CORE conference map; unknown and preprint rankings remain `None`.
- BM25 result re-ranking, arXiv-ID snowballing, three-tier source scope, cache controls, and `--doctor` diagnostics.
- Draft citation pruning, IEEE/APA/ACM reference styles, and a 13-column literature matrix.
- Multi-IDE installers with `--ide` and `--uninstall`, governance templates, and expanded offline unit tests.

## [1.0.0] - 2026-12-17

### Added
- Initial multi-source academic paper search, BibTeX/RIS export, matrix generation, and citation auditing.
