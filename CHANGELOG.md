# Changelog

All notable changes to this project are documented here.

## [1.2.1] - 2026-12-27

### Added
- `--dump-notes-template` flag in `scripts/build_bib.py` to generate `.cache/notes_batch.json` pre-populated with every `cite_key`, title, year, `source_scope`, `abstract_status`, full abstract (or `NO_ABSTRACT`), and `off_topic_suspect` flag (preserving any existing `.cache/analysis_notes.json` values).
- `--verify-report <REPORT>` blocking gate in `scripts/build_bib.py` locking the `Closest Prior Art Comparison` table to **exact 7 columns** (rejecting forbidden benchmark/metrics columns, `[NEEDS FULL-TEXT CHECK]` spam, unfinished placeholders, and missing/retracted `cite_key`s).
- `--allow-untranslated` opt-out flag for `--lang vi` preview runs.
- Lightweight off-topic detection (`flag_off_topic_records()`) in `scripts/search_papers.py` tagging zero-overlap query results with `[OFF-TOPIC?]` in stdout and `off_topic_suspect: true` in `.cache/search_results.json`.
- Priority sorting in `<topic-slug>_matrix.md` (on-topic full abstract / `full-text` first → short abstract → `NO_ABSTRACT` → `off_topic_suspect` last).
- Expanded offline unit test suite (**96/96 passing**).

### Changed
- `--lang vi` in `scripts/build_bib.py` is now **strict by default**: exits with code `1` and refuses to write `_[Chưa dịch sang tiếng Việt]_` raw English snippets unless `--allow-untranslated` is explicitly passed.
- Default workflow in `SKILL.md` (**80 lines**) now runs the full 3-phase pipeline (`search` → `matrix` → 7-column `report` + `--verify-report`) unless the user explicitly asks for a quick list only, and standardizes the EN/VI bullet closing note format.
- Unified all 3-layer path references across `SKILL.md`, `references/paper_outline.md`, `README.md`, `README.vi.md`, and `scripts/build_bib.py` help text.

### Fixed
- Increased default `fetch_url()` retry/backoff to `max_retries=3, backoff_base=2.0` with jitter on live `HTTP 429` responses (numeric `Retry-After` clamped to 15s).
- Consolidated macOS CI onto a single `macos-latest` runner with `timeout-minutes: 10`, eliminating GitHub runner queue timeouts (**7/7 jobs green**).

## [1.2.0] - 2026-12-24

### Added
- Hybrid systematic search and controlled multi-hop snowballing (`--snowball` with approximate title resolution, anti-hallucination match/margin gate, `--pick <index>`, `--depth 1..3`, `--direction both|backward|forward`, `--max-per-hop`, `--max-nodes`, `visited_ids` cycle protection, OpenAlex `|` batching with per-ID fallback, and BM25 prioritization between hops).
- Dual-branch PRISMA 2020 screening telemetry and export (`--export-prisma`), separating *Identification via databases & registers* from *Identification via other methods (citation searching / snowballing)* without double-counting overlap.
- Excel / Rayyan / ASReview CSV export (`--export-csv`, `--csv-file`, default `papers.csv`) using pure stdlib `csv`, UTF-8 BOM (`utf-8-sig`), 16 structured columns, RFC 4180 quoting, spreadsheet formula-injection guard, and consistent `retracted` status.
- Standardized 3-layer topic layout (`paper-research/<topic-slug>/`) with `<slug>_report.md`, `<slug>_matrix.md`, `<slug>_log.md`, and `exports/` (`references.bib`, `papers.ris`, `papers.csv`, `prisma_summary.md`, `references_submission.bib`), plus metadata blocks under H1 and `%` headers in `exports/references.bib`.
- Mandatory topic subfolder auto-inference (`infer_topic_slug()`) so outputs never dump directly into `paper-research/` even when `--topic` is omitted.
- Blocking `--strict-notes` flag in `build_bib.py` and `_[Chưa dịch sang tiếng Việt]_` warnings for untranslated English abstract fallbacks under `--lang vi`.
- Expanded deterministic offline unit test suite (90/90 passing) with `SKILL.md` trimmed to 75 lines.

### Fixed
- Enforced pure `en` / `vi` labels, headings, and ASCII PRISMA diagram text (default `--lang en`).
- Removed sparse `Datasets / Benchmarks` and `Key Metrics` columns and leftover mentions from `references/paper_outline.md`.
- Backported `url_host_is(url, domain)` hostname check and reused `build_user_agent()` in `scripts/_venue_rank.py`.
- Simplified repository licensing to MIT-only (`CITATION.cff` removed).

## [1.1.2] - 2026-12-18

### Added
- Structured analytical note injection via `build_bib.py --notes-json <path>` accepting `{cite_key: {method, limitations, relevance}}` (and optional `source_scope`), escaping Markdown table pipes (`\|`) and newlines (`<br>`), supporting standalone updates against `references.bib`, and persisting merged notes durably in `.cache/analysis_notes.json` (cleaned by `search_papers.py --clear-cache`).
- Stdout coverage diagnostics after matrix generation reporting unmatched `--notes-json` keys, remaining unanalyzed entries, missing-abstract entries, and short-abstract (`<250` chars) entries.
- Clear distinction between missing API abstracts (`_No open abstract from API (title/metadata only)_` / `_Không có abstract mở từ API (chỉ có tiêu đề/metadata)_`) vs. unanalyzed entries, plus automatic `[Inferred: Title + Snippet]` / `[NEEDS FULL-TEXT CHECK]` caveats for short-abstract (`<250` chars) non-`full-text` entries.
- Tightened `SKILL.md` (77 lines) requiring `--tag` on search runs, mandatory `--notes-json` matrix completion before replying, and clear two-mode workflow guidance (Quick Search vs. Novelty Check / Deep Survey).
- Expanded offline unit tests covering `--notes-json`, Markdown escaping, durable note cache rebuilds, unmatched/unanalyzed warnings, and empty/short abstract handling (78/78 passing).

## [1.1.1] - 2026-12-18

### Added
- Retracted paper and retraction-notice detection across OpenAlex (`is_retracted`), Crossref (`updated-by`, `relation.is-retracted-by`, `update-to`, excluding normal errata/corrections), and Europe PMC (`pubTypeList`), with `[RETRACTED]` prefixes in stdout/matrix, `% [RETRACTED]` persistence in `references.bib`, optional `--exclude-retracted`, and blocking `[CRITICAL WARNING]` enforcement (exit code `1`) in `--verify-draft`.
- Expanded free keyless academic sources: OpenReview API v2 (`--source openreview`, unwrapping `{"value": ...}` fields, root-submission filtering with `replyto is None`, HTTP 429 retry/backoff) and Europe PMC REST API (`--source epmc`, `resultType=core&format=json`, PMID/PMCID/DOI/OA metadata), while keeping `--source all` fast on `arxiv,openalex,crossref`.
- Structured PRISMA 2020 screening telemetry in `.cache/screening_stats.json` and `build_bib.py --export-prisma` exporting `paper-research/prisma_summary.md` (summary table + ASCII flow diagram, `--lang vi|en|auto`, with `research_log.md` fallback).
- On-demand academic peer-review & rebuttal checklist in `references/reviewer_rubric.md` with a 1-line pointer in `SKILL.md` (75 lines total).
- `CITATION.cff` (CFF 1.2.0) for native GitHub *"Cite this repository"* support and `npx skills add justluan1/paper-research` ecosystem install documentation.
- Expanded deterministic offline fixtures (`openreview_sample.json`, `epmc_sample.json`) and unit test suite (74/74 passing).

### Fixed
- Prevent non-accepted/withdrawn OpenReview submissions from matching static CORE conference rankings in `scripts/_venue_rank.py`.
- Resolve `fetch_url` `sleep_fn` dynamically at call time so retry/backoff tests remain fully deterministic and instantaneous.
- Include `ISSN`, `updated-by`, `update-to`, and `relation` in Crossref `select=` queries and `is_retracted` in OpenAlex `select=` queries.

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
