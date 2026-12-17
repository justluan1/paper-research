---
name: paper-research
description: >-
  End-to-end academic research workflow for novelty checking, multi-source real paper
  discovery (arXiv, OpenAlex, Crossref + OpenAlex snowballing), deduplicated BibTeX/RIS,
  IEEE-style references, and literature matrix maintenance inside paper-research/, plus
  citation-verified paper drafting. Use when the user wants to check idea novelty, run a
  literature review, export BibTeX/Zotero RIS, or draft academic sections without
  hallucinated citations.
---

# Paper Research Skill

Run evidence-grounded academic research inside a single `paper-research/` folder in the active workspace. **Never create stray files in the workspace root or spawn extra loose `.md` reports.**

- Scripts: [search_papers.py](./scripts/search_papers.py) · [build_bib.py](./scripts/build_bib.py)
- References (load on demand): [paper_outline.md](./references/paper_outline.md) (Phase 3–4) · [benchmark_insights.md](./references/benchmark_insights.md) (design rationale)

## Output Layout & Anti-Sprawl Rule (`paper-research/`)

```text
paper-research/
├── literature_matrix.md   # 12 cols: metadata, Source Scope, Topic/Tag, IEEE Reference, notes
├── references.bib         # Deduplicated, LaTeX-escaped BibTeX (canonical English)
├── papers.ris             # Optional Zotero RIS export (--export-ris)
├── novelty_report.md      # Single novelty/gap report (update/overwrite in place; NO extra .md reports)
├── research_log.md        # Auto-appended search log (Timestamp | Query | Year | Tag | Sources | Kept)
├── drafts/                # Create files ONLY when user explicitly asks to draft a section/paragraph
├── fulltext/              # Clean Markdown extracted from arXiv HTML5 (--fetch-fulltext)
├── pdfs/                  # Downloaded Open Access PDFs (<cite_key>.pdf, --fetch-pdf)
└── .cache/                # search_results.json (full abstracts) & same-day query cache
```

## Non-Negotiable Guardrails

1. **Silent Parameter Inference (Natural Prompt First):** Users should speak naturally (e.g. *"Find papers related to this topic"*). Never require CLI flags, tags, years, or filenames: silently infer 2–4 academic queries from the prompt and active project context, pick a sensible `--year-from` and short `--tag`, run into `paper-research/`, deduplicate, and update `references.bib` + `literature_matrix.md` automatically.
2. **Zero Fabrication & Closed-World Citations:** Never invent titles, authors, years, venues, DOIs, vol/no/pp, or metrics. Every `\cite{...}` / `[@key]` MUST exist in `paper-research/references.bib`. Report API `error`/`empty` honestly.
3. **Source Scope (`full-text` vs `abstract-only`, internal discipline):** Default is `abstract-only`; upgrade to `full-text` ONLY after reading `paper-research/fulltext/<cite_key>.md` or `paper-research/pdfs/<cite_key>.pdf`. For `abstract-only` papers, comment strictly on **topic, scope, and high-level approach** — never extrapolate experimental numbers or ablations. Tag gaps `[HYPOTHESIS]`, `[NEEDS VERIFICATION]`, `[NEEDS FULL-TEXT CHECK]`, or `[RESULTS PENDING]`.
4. **IEEE-Style Reference Line:** For every paper in `literature_matrix.md`, reports, drafts, or chat introductions, include one synchronized IEEE-style line:
   `[STT/cite_key] Authors, "Title," Venue, vol. X, no. Y, pp. Z, Month Year.`
   Fill **only** real metadata fields; omit missing vol/no/pp/month without guessing, and match `cite_key` in `references.bib`.
5. **Language Policy (`vi` / `en`):** Match the prompt's primary language for chat replies, `novelty_report.md`, `literature_matrix.md` notes/headers (`--lang vi|en`), and `paper-research/drafts/`. For Vietnamese prompts (even mixed with English terms), write clear Vietnamese while keeping original paper titles, authors, venues, `cite_key`, and standard technical terms verbatim. Explicit language requests override auto-detection. Keep API queries, `references.bib`, and `papers.ris` canonical.
6. **Clean, Natural Chat Output (Hide the Plumbing):** Never dump full tables, raw JSON, `.bib` contents, or long reports into chat. **Do NOT mention CLI flags** (`--tag`, `--snowball`, `--year-from`, `--verify-draft`, `--export-ris`, `--check-links`, etc.) **or internal terms** (`source_scope`, `papers.ris`) in chat unless the user explicitly asked for them. Always reply naturally in 3 crisp blocks:
   1. **Short Summary (2–4 lines):** How many unique papers were found and the key trends/takeaways.
   2. **Top 3–5 Closest Papers:** Plain-language explanation of why each is relevant + 1 copy-ready IEEE reference line.
   3. **Clean Closing Note:** `"Danh sách đầy đủ và file trích dẫn đã được lưu gọn trong thư mục paper-research/."` (or English equivalent when prompted in English).

## 4-Phase Workflow (run from active workspace root; quote paths with spaces)

### Phase 1 — Multi-Source Discovery & Snowballing
Decompose the idea into 2–4 English queries and run `search_papers.py` (use `--append` from run 2 onward; `--tag` groups topic batches; same-day cache in `.cache/`, `--no-cache` refreshes; stdout prints 1 line/paper `cite_key | year | citations | title | source | doi`):
```bash
python "<SKILL_DIR>/scripts/search_papers.py" --query "<query>" --source all --limit 10 --year-from 2021 --min-citations 5 --tag "<topic-tag>" --out-dir paper-research
python "<SKILL_DIR>/scripts/search_papers.py" --snowball "<doi_or_openalex_id>" --limit 10 --tag "<topic-tag>" --append --out-dir paper-research
```
Optional: `--fetch-fulltext` extracts clean arXiv HTML5 full text into `paper-research/fulltext/<cite_key>.md` (pure stdlib); `--fetch-pdf` downloads Open Access PDFs to `paper-research/pdfs/<cite_key>.pdf` (keep `abstract-only` until read). Each run appends a row to `paper-research/research_log.md`.

### Phase 2 — Dedupe, BibTeX & Matrix (Advanced flags on user request)
```bash
python "<SKILL_DIR>/scripts/build_bib.py" --out-dir paper-research --lang <vi|en|auto>
```
- Optional on user request: `--export-ris` (Zotero export), `--check-links` (DOI/URL health check). Preprints automatically upgrade when matched with official DOI/venue.
- Incremental re-runs preserve `cite_key`, `Source Scope`, `Topic/Tag`, and analytical notes. Populate the 3 analytical columns in `paper-research/literature_matrix.md` from `.cache/search_results.json`.

### Phase 3 — Novelty & Gap Report (Single File)
Load Section 1 of [paper_outline.md](./references/paper_outline.md) and **update/overwrite `paper-research/novelty_report.md` in place** (never create extra `.md` report files).

### Phase 4 — Evidence-Locked Drafting (Only on Explicit Request)
Only when the user explicitly requests drafting: load Sections 2–3 of [paper_outline.md](./references/paper_outline.md), write into `paper-research/drafts/<file>`, respect `abstract-only` limits, and verify until exit code `0`:
```bash
python "<SKILL_DIR>/scripts/build_bib.py" --out-dir paper-research --verify-draft "paper-research/drafts/<file>"
```
