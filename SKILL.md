---
name: paper-research
description: >-
  End-to-end academic research workflow for novelty checking, multi-source real paper
  discovery (arXiv, OpenAlex, Crossref, plus optional OpenReview & Europe PMC and OpenAlex
  snowballing), retracted-paper detection, deduplicated BibTeX/RIS, PRISMA 2020 export,
  IEEE/APA/ACM references, literature matrix maintenance inside paper-research/, and
  citation-verified paper drafting/review. Use when the user wants to check idea novelty,
  run a literature review, export BibTeX/RIS/PRISMA, critique a draft, or write a rebuttal.
---

# Paper Research Skill

Run evidence-grounded academic research inside a single `paper-research/` folder in the active workspace. **Never create stray files in the workspace root or spawn extra loose `.md` reports.**

- Scripts: [search_papers.py](./scripts/search_papers.py) · [build_bib.py](./scripts/build_bib.py)
- References (load on demand): [paper_outline.md](./references/paper_outline.md) (Phase 3–4) · [benchmark_insights.md](./references/benchmark_insights.md) (design rationale)
- Peer review & rebuttal (load on demand): read [reviewer_rubric.md](./references/reviewer_rubric.md) when asked to review/critique a draft, simulate Reviewer 2, or write a rebuttal.

## Output Layout & Anti-Sprawl Rule (`paper-research/<topic-slug>/`)

```text
paper-research/<topic-slug>/       # 3-layer isolated layout per topic (prevents mixing & overwrites)
├── <topic-slug>_report.md         # Single novelty/gap report per topic (update in place)
├── <topic-slug>_matrix.md         # Compact 8-col matrix (metadata block, auto summaries, real metrics)
├── <topic-slug>_log.md            # Auto-appended search log (metadata block + query history)
├── exports/                       # references.bib, papers.ris, papers.csv, prisma_summary.md
├── fulltext/                      # Clean Markdown extracted from arXiv HTML5 (--fetch-fulltext)
├── pdfs/                          # Downloaded Open Access PDFs (<cite_key>.pdf, --fetch-pdf)
├── drafts/                        # Create files ONLY when user explicitly asks to draft a section
└── .cache/                        # search_results.json, screening_stats.json, analysis_notes.json
```

## Non-Negotiable Guardrails

1. **Silent Parameter Inference & Mandatory Topic Subfolder:** Users speak naturally without CLI flags. Silently infer 2–4 academic queries, a sensible `--year-from`, and a short kebab-case `--topic <topic-slug>` (e.g. `--topic c-uas`, `--topic rag-audit`) so every run is isolated in `paper-research/<topic-slug>/` (scripts also auto-slugify `--query`/`--snowball` if `--topic` is omitted — files never dump directly into `paper-research/`). Reuse the same `--topic` with `--append` for follow-ups.
2. **Zero Fabrication & Closed-World Citations:** Never invent titles, authors, years, venues, DOIs, vol/no/pp, or metrics. Every `\cite{...}` / `[@key]` MUST exist in `paper-research/references.bib`. Never cite `[RETRACTED]` papers as primary evidence (`--verify-draft` fails on missing or retracted keys). Report API `error`/`empty` honestly.
3. **Source Scope (`abstract-only` / `pdf-ready` / `full-text`):** Default is `abstract-only`; downloading a PDF sets `pdf-ready`; arXiv HTML5 extraction or confirmed reading sets `full-text`. For `abstract-only` papers, discuss only **topic, scope, and high-level approach** — never extrapolate experimental numbers or ablations.
4. **Verified Venue Metrics:** Show `CORE A*`–`CORE C` for verified conferences and real OpenAlex `2yr-IF` / `h-index` for journals; keep arXiv preprints and unverified venues clean (`None`). Never invent quartiles.
5. **Citation Style:** References support IEEE (default), APA, or ACM. Include one synchronized reference line in matrix, reports, drafts, and chat:
   `[STT/cite_key] Authors, "Title," Venue, vol. X, no. Y, pp. Z, Month Year.`
   Fill **only** real metadata fields; omit missing vol/no/pp/month without guessing, and match `cite_key` in `references.bib`.
6. **Language Policy (`vi` / `en`):** Match the prompt's primary language for chat, matrix notes, reports, and drafts. Keep paper metadata, cite keys, API queries, and bibliography exports canonical.
7. **Clean, Natural Chat Output:** Never dump tables, raw JSON, `.bib` contents, or long reports. Avoid CLI flags/internal terms unless requested. Reply in 3 crisp blocks:
   1. **Short Summary (2–4 lines):** How many unique papers were found and the key trends/takeaways.
   2. **Top 3–5 Closest Papers:** Plain-language explanation of why each is relevant + 1 copy-ready IEEE reference line.
   3. **Clean Closing Note:** `"Danh sách đầy đủ và file trích dẫn đã được lưu gọn trong thư mục paper-research/<topic-slug>/."` (or English equivalent when prompted in English).

## 4-Phase Workflow (run from active workspace root; quote paths with spaces)

### Phase 1 — Multi-Source Discovery & Snowballing
Decompose the idea into 2–4 English queries and run `search_papers.py` with `--topic "<topic-slug>"` and `--fetch-fulltext` enabled by default (`--topic` auto-sets `--tag` if omitted; use `--append` from run 2 onward on the same topic; same-day cache in `.cache/`, `--no-cache` refreshes; stdout prints 1 line/paper):
```bash
python "<SKILL_DIR>/scripts/search_papers.py" --query "<query>" --source all --limit 10 --year-from 2021 --min-citations 5 --topic "<topic-slug>" --fetch-fulltext --out-dir paper-research
python "<SKILL_DIR>/scripts/search_papers.py" --snowball "<doi_or_openalex_id>" --limit 10 --topic "<topic-slug>" --fetch-fulltext --append --out-dir paper-research
```
Optional: `--source openreview` / `--source epmc` (or comma-separated with core sources), `--exclude-retracted`, `--fetch-pdf`, `--cache-ttl <days>`, `--clear-cache`, and `--doctor`. `--snowball` accepts DOI, OpenAlex ID, arXiv ID, or an approximate title (ambiguity-gated; use `--pick <index>` if ambiguous) with `--depth 1..3`, `--direction both|backward|forward`, `--max-per-hop`, and `--max-nodes`. PDF downloads become `pdf-ready`; inspect them before treating them as read. All code uses Python stdlib only.

### Phase 2 — Dedupe, BibTeX & Completed Matrix (Required Before Replying)
```bash
python "<SKILL_DIR>/scripts/build_bib.py" --out-dir paper-research --topic "<topic-slug>" --lang <vi|en|auto>
python "<SKILL_DIR>/scripts/build_bib.py" --out-dir paper-research --topic "<topic-slug>" --notes-json "paper-research/<topic-slug>/.cache/notes_batch.json" --lang <vi|en|auto>
```
- **Enriched matrix & language lock:** Always pass `--lang vi` for Vietnamese prompts and `--lang en` for English prompts (CLI default is `en`). `literature_matrix.md` auto-populates real abstract snippets; run `--notes-json` (`{cite_key: {method, limitations, relevance}}`) to fill every remaining unanalyzed row before replying, keeping `[Inferred: Title + Snippet]` / `[NEEDS FULL-TEXT CHECK]` on `<250`-char snippets.
- Optional: `--no-matrix`, `--export-matrix`, `--export-ris`, `--export-csv`, `--export-prisma`, `--check-links`, `--style ieee|apa|acm`, `--verify-draft`, and `--prune-bib <draft>`.

### Phase 3 — Two Modes: Quick Search vs. Novelty / Deep Survey
- **Quick Search** (user only asks to find/list papers): stop after Phase 2 once `literature_matrix.md` is populated (skip creating `novelty_report.md`).
- **Novelty Check / Deep Survey** (user asks to evaluate an idea, find gaps, or review prior art): load Section 1 of [paper_outline.md](./references/paper_outline.md), read extracted `paper-research/<topic-slug>/fulltext/<cite_key>.md` (Experiments/Results) for top closest papers, and fill **every core section (1–6)** of `paper-research/<topic-slug>/<topic-slug>_report.md` in place using the 3-tier extraction rule (full-text verified metrics → explicit abstract testbed/findings `(abstract)` or `N/A (Survey/Theory)` → `[NEEDS FULL-TEXT CHECK]` only when truly absent).

### Phase 4 — Evidence-Locked Drafting (Only on Explicit Request)
Only when the user explicitly requests drafting: load Sections 2–3 of [paper_outline.md](./references/paper_outline.md), write into `paper-research/<topic-slug>/drafts/<file>`, respect `abstract-only` limits, and verify until exit code `0`:
```bash
python "<SKILL_DIR>/scripts/build_bib.py" --out-dir paper-research --topic "<topic-slug>" --verify-draft "paper-research/<topic-slug>/drafts/<file>"
```
