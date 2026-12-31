<p align="center"><b>English</b> | <a href="README.vi.md">Tiếng Việt</a></p>

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg">
  <img alt="PAPER-RESEARCH" src="./assets/banner-dark.svg" width="760">
</picture>

<br/>

**Turn any AI coding agent into a zero-hallucination scientific research assistant.**  
*Zero dependencies · No paid API keys · Works across Antigravity, Claude Code, Codex CLI, Cursor & Gemini CLI.*

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Dependencies: stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)](#why-paper-research)
[![Agent Skills Standard](https://img.shields.io/badge/Agent%20Skills-SKILL.md-8A2BE2.svg)](#multi-ide-installation)
[![Tests: 96 Offline Passing](https://img.shields.io/badge/tests-96%20offline%20passing-success.svg)](#testing--verification)
[![Featured in agentic-awesome-skills](https://img.shields.io/badge/featured%20in-agentic--awesome--skills-orange.svg)](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/paper-research)
[![Listed in awesome-ai-for-science](https://img.shields.io/badge/listed%20in-awesome--ai--for--science-0ea5e9.svg)](https://github.com/ai4s-research/awesome-ai-for-science)
[![Available on Agensi](https://img.shields.io/badge/marketplace-agensi.io-10b981.svg)](https://www.agensi.io/skills/paper-research)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](./LICENSE)

[Quickstart](#just-talk-naturally) · [Multi-IDE Install](#multi-ide-installation) · [Comparison](#why-paper-research) · [Benchmarks](#benchmarks) · [Architecture](#architecture) · [CLI Reference](#advanced-cli-reference)

</div>

---

> **Built from 55+ open-source research repos:** `paper-research` distills the best architectural patterns — and eliminates the most painful failure modes — from **55+ academic agents, MCP servers, BibTeX managers, and `SKILL.md` suites** (full analysis in [references/benchmark_insights.md](./references/benchmark_insights.md)).  
> **Featured in:** [`sickn33/agentic-awesome-skills`](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/paper-research) (community catalog, MIT, 100% Python stdlib) · [`ai4s-research/awesome-ai-for-science`](https://github.com/ai4s-research/awesome-ai-for-science) (curated AI for Science list) · [`agensi.io`](https://www.agensi.io/skills/paper-research) (Agent Skills marketplace).

---

## Just Talk Naturally

You never have to memorize CLI flags, tags, or file formats. Invoke `/paper-research` (or ask in plain Vietnamese or English) and let the skill handle query decomposition, multi-source retrieval, deduplication, and citation verification behind the scenes:

```text
You:
  /paper-research Find recent papers on citation verification for RAG systems
  and check whether combining a lightweight citation graph has already been explored.
```

What you get back in chat — **clean, concise, ready to copy** (no raw JSON dumps, no 100-row tables flooding your screen):

```text
Retrieved and deduplicated 18 real papers (2023–2026) across arXiv, OpenAlex, and Crossref.
Current work focuses mainly on post-hoc claim-level verification; integrating a lightweight
citation graph directly into the generation loop remains relatively underexplored.

Top closest papers:
1. VeriCite — proposes a multi-stage verification loop to reduce fabricated citations in RAG.
   [qian2025vericite] H. Qian et al., "VeriCite: Towards Reliable Citations in
   Retrieval-Augmented Generation via Rigorous Verification," SIGIR-AP 2025, 2025.
2. Zero-shot Scientific Claim Verification — evaluates LLM-based claim checking against
   scientific citation contexts.
   [alvarez2024zero] C. Alvarez, M. Bennett, and L. L. Wang, "Zero-shot Scientific Claim
   Verification Using LLMs and Citation Text," Workshop on Scholarly Document Processing (SDP),
   pp. 269-276, Jan. 2024.
...

The full list and citation files have been saved cleanly in `paper-research/`.
```

Everything stays organized inside a single `paper-research/` folder in your active project — **zero stray files in your workspace root**:

```text
<your-project>/
└── paper-research/
    └── <topic-slug>/              # Mandatory 3-layer isolated folder (auto-slugified if --topic omitted)
        ├── <topic-slug>_report.md # Synthesis report (exact 7-col table, verified by --verify-report)
        ├── <topic-slug>_matrix.md # Compact 8-col matrix (priority-sorted, metadata header, real metrics)
        ├── <topic-slug>_log.md    # Auto-appended search log (metadata header + query history)
        ├── exports/               # references.bib, papers.ris, papers.csv, prisma_summary.md
        ├── fulltext/              # Clean arXiv HTML5 full-text Markdown (pure stdlib)
        ├── pdfs/                  # Downloaded Open Access PDFs (<cite_key>.pdf)
        ├── drafts/                # Created ONLY when you explicitly ask to draft a section
        └── .cache/                # search_results.json, screening_stats.json, notes_batch.json & cache
```

---

## Why `paper-research`?

Most open-source academic research tools either break on heavy Python/Node dependencies, require paid API keys, dump massive JSON payloads into your LLM context window, or silently hallucinate citations when an API fails.

| Capability | `paper-research` | PaperQA2 | `paper-search-mcp` | `K-Dense` Skills | Perplexity |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Zero external dependencies (Python stdlib)** | **Yes** | No (`pip`/LLM stack) | No (MCP runtime) | Partial | Web app |
| **No paid API keys required** | **Yes** | Needs LLM API | Mostly | Partial | Subscription |
| **Multi-IDE `SKILL.md` standard** | **Yes** | No | MCP only | **Yes** | No |
| **Real multi-source APIs (arXiv + OpenAlex + Crossref + OpenReview + Europe PMC)** | **Yes** | Semantic Scholar / local | **Yes** | Partial | Web search |
| **Backward + forward citation snowballing** | **Yes (OpenAlex, 1–3 hops)** | No | No | Partial | No |
| **Zero-dep full-text extraction (arXiv HTML5 -> MD)** | **Yes** | PDF libs | PDF libs | External tools | Web snippet |
| **Preprint -> published auto-upgrade + idempotent `.bib`** | **Yes** | No | No | No | No |
| **Mechanical draft citation audit + `[RETRACTED]` & scope checks** | **Yes** | Built-in RAG | No | Partial | No |
| **PRISMA 2020 screening telemetry & flow export** | **Yes** | No | No | Partial | No |
| **Auto `vi` / `en` adaptation (canonical `.bib`/`.ris`)** | **Yes** | Prompt only | No | No | Prompt only |
| **100% offline deterministic unit test suite** | **Yes (96 tests)** | Partial | Partial | Varies | N/A |

---

## Benchmarks

Measured locally on **Windows 11 · Python 3.15.2 · 100% stdlib** (live query: `"citation verification LLM"`, `--source all --limit 5 --year-from 2023`, reproducible via `scripts/` and `tests/`):

| Metric | Measured Result | Why It Matters |
| :--- | :---: | :--- |
| **`SKILL.md` context footprint** | **80 lines** | Progressive disclosure keeps agent startup cheap; `references/` load only on demand. |
| **Stdout vs. JSON token reduction** | **622 tok vs. 7,383 tok (-91.6%)** | Prints 1 line/paper to stdout while preserving 100% full abstracts in `.cache/` for scripts. |
| **Cold 3-source live search** (arXiv + OpenAlex + Crossref) | **4.69 s** | Resilient retry/backoff + per-source fault isolation with zero paid keys. |
| **Warm same-day cache hit** | **0.198 s (23.7× faster)** | Eliminates redundant API calls and rate-limit errors during iterative exploration. |
| **Dedupe + BibTeX + 8-col Matrix + IEEE + RIS** | **0.186 s** | Incremental merges preserve manual notes, `cite_key`s, and real OpenAlex/CORE metrics. |
| **arXiv HTML5 full-text extraction (`--fetch-fulltext`)** | **26–49 KB clean MD/paper** | Real sections & LaTeX `<math alttext>` extracted with Python's `html.parser` — no `pypdf`. |
| **Offline unit test suite (`unittest`)** | **96/96 pass** | Deterministic XML/JSON fixtures; runs identically in CI on Linux, Windows & macOS. |

---

## Multi-IDE Installation

`paper-research` follows the open **Agent Skills (`SKILL.md`)** standard, so you can install it in one line for **Antigravity** or clone it once and link it across **Claude Code, OpenAI Codex CLI, Cursor, and Gemini CLI**.

### Quick Install (Antigravity)

#### Option 1 — One-Line Installer *(Recommended)*

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/justluan1/paper-research/main/install.ps1 | iex
  ```
- **macOS / Linux:**
  ```bash
  curl -sSL https://raw.githubusercontent.com/justluan1/paper-research/main/install.sh | bash
  ```
- Select one or multiple IDE destinations with `--ide antigravity|claude|codex|cursor|gemini|all`; add `--uninstall` to remove those skill installs:
  ```bash
  bash install.sh --ide all
  bash install.sh --ide all --uninstall
  ```
- PowerShell: run `.\install.ps1 --ide all` (or add `--uninstall`).

#### Option 2 — Git Clone

- **macOS / Linux:**
  ```bash
  git clone https://github.com/justluan1/paper-research.git "$HOME/.gemini/config/skills/paper-research"
  ```
- **Windows (`cmd`):**
  ```cmd
  git clone https://github.com/justluan1/paper-research.git "%USERPROFILE%\.gemini\config\skills\paper-research"
  ```

#### Option 3 — `npx skills` CLI *(Node.js Ecosystem)*

If you already use the cross-agent `skills` CLI, `paper-research` is also directly compatible:

```bash
npx skills add justluan1/paper-research
```

*(Prefer **Option 1** if you want a 100% zero-Node, zero-dependency installation.)*

#### Updating

- If installed via **Option 1**: simply re-run the one-line installer command above.
- If installed via **Option 2**: run `git pull` inside the `paper-research` skill directory.
- Then **restart Antigravity** to reload the updated skill.

---

### Supported Agents & Skill Paths (Multi-IDE)

| AI Agent / IDE | Global Skill Path | Project-Local Path | Trigger |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `~/.gemini/config/skills/paper-research` | `.agents/skills/paper-research` | `/paper-research` |
| **Claude Code** | `~/.claude/skills/paper-research` | `.claude/skills/paper-research` | `/paper-research` |
| **OpenAI Codex CLI** | `~/.codex/skills/paper-research` | `.agents/skills/paper-research` or `.codex/skills/` | `$paper-research` / auto |
| **Cursor** | `~/.cursor/skills/paper-research` | `.cursor/skills/paper-research` or `.agents/skills/` | `/paper-research` / auto |
| **Gemini CLI** | `~/.gemini/skills/paper-research` | `.gemini/skills/paper-research` | Auto / skill prompt |

<details>
<summary><b>Install Across Multiple IDEs on Windows (PowerShell — Real Directories)</b></summary>

> **Windows Note for Antigravity:** Do **not** use NTFS Junctions (`mklink /J`) inside `~/.gemini/config/skills/` — Antigravity's Windows directory scanner skips reparse points/junctions, which prevents `/paper-research` from appearing in the `/` menu. Use the installer below (creates real directories everywhere) or a direct `git clone`.

```powershell
# Install real copies across Antigravity, Claude Code, Codex CLI, Cursor & Gemini CLI:
git clone https://github.com/justluan1/paper-research.git "$env:TEMP\paper-research-setup"
& "$env:TEMP\paper-research-setup\install.ps1" --ide all
Remove-Item -Recurse -Force "$env:TEMP\paper-research-setup"
```

*(If you are developing locally on Windows and want Antigravity to load your working folder without cloning, you can also declare it in `%USERPROFILE%\.gemini\config\skills.json` using Antigravity's `entries` schema, or simply re-run `.\install.ps1` after pushing.)*

</details>

<details>
<summary><b>Link One Local Clone Across Multiple IDEs (macOS / Linux — Symlinks)</b></summary>

```bash
REPO="$HOME/projects/paper-research"
git clone https://github.com/justluan1/paper-research.git "$REPO"

# Google Antigravity
mkdir -p ~/.gemini/config/skills
ln -sfn "$REPO" ~/.gemini/config/skills/paper-research

# Claude Code
mkdir -p ~/.claude/skills
ln -sfn "$REPO" ~/.claude/skills/paper-research

# OpenAI Codex CLI
mkdir -p ~/.codex/skills
ln -sfn "$REPO" ~/.codex/skills/paper-research

# Cursor
mkdir -p ~/.cursor/skills
ln -sfn "$REPO" ~/.cursor/skills/paper-research
```

</details>

<details>
<summary><b>Project-Local Installation (Share via Git with Your Team)</b></summary>

```bash
# Works across Antigravity, Codex CLI, and Cursor
mkdir -p .agents/skills
git clone https://github.com/justluan1/paper-research.git .agents/skills/paper-research

# Or for Claude Code project-scoped skills
mkdir -p .claude/skills
cp -R .agents/skills/paper-research .claude/skills/paper-research
```

</details>

### Optional Environment Variables (Not Required)

Everything runs keyless out of the box. For heavy survey runs, you may optionally set:
- `PAPER_RESEARCH_EMAIL` — adds `mailto:` to the `User-Agent` header for Crossref's polite pool.
- `OPENALEX_API_KEY` — free OpenAlex API key for higher daily quotas.

---

## Architecture

```mermaid
flowchart LR
    U["Natural Prompt (/paper-research)"] --> A["Agent Reasoning (SKILL.md · 80 lines)"]
    A -->|"1. Silent query & filter inference"| S["scripts/search_papers.py"]
    S -->|"Atom XML"| ARX["arXiv API"]
    S -->|"REST JSON + snowball + retractions"| OAX["OpenAlex API"]
    S -->|"REST JSON + retractions"| CRF["Crossref API"]
    S -->|"Optional: --source openreview"| ORV["OpenReview API v2"]
    S -->|"Optional: --source epmc (core)"| EPMC["Europe PMC API"]
    ARX & OAX & CRF & ORV & EPMC -->|"Cache + abstracts + [OFF-TOPIC?] + screening_stats"| RAW["<topic-slug>/.cache/"]
    S -->|"--fetch-fulltext (arXiv HTML5)"| FT["<topic-slug>/fulltext/<key>.md"]
    S -->|"--fetch-pdf (OA fallback)"| PDF["<topic-slug>/pdfs/<key>.pdf"]
    S -->|"Auto append"| LOG["<topic-slug>/<slug>_log.md"]
    RAW --> B["scripts/build_bib.py"]
    B -->|"Dedupe + Preprint->Published + % [RETRACTED]"| BIB["<topic-slug>/exports/references.bib"]
    B -->|"--export-ris"| RIS["<topic-slug>/exports/papers.ris"]
    B -->|"--export-csv (UTF-8 BOM)"| CSV["<topic-slug>/exports/papers.csv"]
    B -->|"--export-prisma (dual-branch)"| PRI["<topic-slug>/exports/prisma_summary.md"]
    B -->|"--export-obsidian <dir>"| OBS["Obsidian Papers/<cite_key>.md (Bases-ready)"]
    B -->|"8-col priority-sorted + --notes-json + strict VI gate"| MAT["<topic-slug>/<slug>_matrix.md"]
    BIB & MAT --> A
    A -->|"2. Default 7-col Synthesis Report"| NOV["<topic-slug>/<slug>_report.md"]
    A -->|"3. On-demand Drafting & Review (reviewer_rubric.md)"| DRF["<topic-slug>/drafts/*.tex / *.md"]
    NOV & DRF -->|"4. --verify-report, --verify-draft, --prune-bib & --check-links"| B
```

### Two-Layer Anti-Hallucination Design

1. **Policy & Provenance Layer (`SKILL.md` + `references/paper_outline.md` + `references/reviewer_rubric.md`):**
   - Closed-world citation rule: every `\cite{...}` or `[@key]` must exist in `paper-research/<topic-slug>/exports/references.bib`.
   - Retracted-paper hygiene: OpenAlex (`is_retracted`), Crossref (`updated-by`, `relation.is-retracted-by`, `update-to` — ignoring normal errata/corrections), and Europe PMC (`pubTypeList`) flag retracted works with `[RETRACTED]` in stdout/matrix and `% [RETRACTED]` in `exports/references.bib`.
   - Strict `Source Scope`: `abstract-only` by default, `pdf-ready` after PDF download, and `full-text` after arXiv HTML5 extraction or confirmed reading.
   - Venue metrics use the embedded CORE 2023 list (`CORE A*`–`CORE C`) and real OpenAlex journal stats (`2yr-IF`, `h-index`); arXiv preprints and unverified venues stay clean (`None`) — quartiles are never guessed.
   - Citation formatting supports IEEE (default), APA, and ACM; missing metadata is omitted, never guessed.
   - On-demand peer-review & rebuttal checklist (`references/reviewer_rubric.md`) enforces evidence-locked critiques without fabricated review scores or metrics.
2. **Mechanical Verification Layer (`scripts/build_bib.py`):**
   - `--dump-notes-template` pre-populates `.cache/notes_batch.json` with every `cite_key`, abstract (or `NO_ABSTRACT`), and `off_topic_suspect` flag; `--lang vi` is **strict by default** (exits `1` if any row lacks a Vietnamese summary unless `--allow-untranslated` is passed).
   - `--verify-report <report>` locks the `Closest Prior Art Comparison` table to **exact 7 columns** (rejecting forbidden benchmark/metrics columns, `[NEEDS FULL-TEXT CHECK]` spam, placeholders, and missing/retracted keys).
   - `--verify-draft` audits LaTeX/Pandoc citations, warns on unread scopes, and **fails (exit code `1`)** on missing keys or `[RETRACTED]` citations; `--prune-bib <draft>` writes only cited records to `exports/references_submission.bib`.
   - `--export-prisma` writes reproducible dual-branch PRISMA 2020 screening counts and an ASCII flow diagram to `exports/prisma_summary.md`.
   - `--export-obsidian <dir>` writes one verified, Obsidian Bases-compatible Paper-Note (`<cite_key>.md`) per entry (YAML properties `title`, `authors`, `year`, `venue`, `cite_key`, `doi`, `url`, `source_scope`, `rank_quartile`, `retracted`, `status`, `method`, `key_result`, `gap`, `pdf_path`), flagging `[RETRACTED]` papers and skipping existing files to preserve manual notes.
   - `--check-links` probes DOI/URL reachability via HTTP `HEAD` (with 1-byte `GET` fallback on `HTTP 405`).

---

## Hybrid Systematic Review Demo (1 Seed → Full Export)

```bash
# 1. Start from 1 DOI or approximate title + keyword search (2-hop snowballing, cycle-safe)
python scripts/search_papers.py --query "RAG citation verification" --snowball "VeriCite Reliable Citations" --depth 2 --max-per-hop 25 --max-nodes 80 --topic rag-hybrid
# 2. Dedupe, flag [RETRACTED], and export BibTeX + RIS + Excel/Rayyan CSV + dual-branch PRISMA 2020
python scripts/build_bib.py --topic rag-hybrid --export-ris --export-csv --export-prisma --export-obsidian "path/to/Vault/Research/Papers"
```

---

## Advanced CLI Reference

Both scripts can also be run directly in your terminal or CI pipelines without an AI agent.

<details>
<summary><b>Click to expand standalone CLI examples (`search_papers.py` & `build_bib.py`)</b></summary>

```powershell
# 1. Multi-source search + topic workspace isolation (--topic) + arXiv HTML5 full-text extraction
python "scripts/search_papers.py" `
  --query "retrieval augmented generation citation verification" `
  --source all `
  --limit 8 `
  --year-from 2022 `
  --min-citations 5 `
  --topic "rag-audit" `
  --fetch-fulltext

# 2. Multi-hop backward + forward citation snowballing (DOI, OpenAlex ID, arXiv ID, or fuzzy title)
python "scripts/search_papers.py" `
  --snowball "arXiv:2401.12345" `
  --depth 2 --direction both --max-per-hop 30 --max-nodes 100 `
  --limit 8 --tag "rag-snowball" --append

# 3. Query ML conferences on OpenReview or biomedical papers on Europe PMC (+ optional retraction filter)
python "scripts/search_papers.py" `
  --query "citation verification" `
  --source arxiv,openalex,openreview `
  --exclude-retracted --append

python "scripts/search_papers.py" `
  --query "clinical LLM hallucination" `
  --source epmc --year-from 2023 --append

# 4. Optional Open Access PDF fallback & cache controls
python "scripts/search_papers.py" `
  --query "citation hallucination detection" `
  --fetch-pdf --cache-ttl 7 --append

# 5. Diagnose connectivity across all 5 free sources or clear local caches
python "scripts/search_papers.py" --doctor
python "scripts/search_papers.py" --clear-cache

# 6. Generate notes template, then dedupe, build priority-sorted matrix, export RIS, CSV & PRISMA 2020
python "scripts/build_bib.py" --topic "rag-audit" --dump-notes-template
python "scripts/build_bib.py" --topic "rag-audit" --lang en --style apa --notes-json "paper-research/rag-audit/.cache/notes_batch.json" --export-ris --export-csv --export-prisma

# 7. Check DOI/URL link reachability across paper-research/rag-audit/exports/references.bib
python "scripts/build_bib.py" --topic "rag-audit" --check-links

# 8. Verify 7-column report, audit a LaTeX/Markdown draft, or prune submission .bib
python "scripts/build_bib.py" --topic "rag-audit" --verify-report "paper-research/rag-audit/rag-audit_report.md"
python "scripts/build_bib.py" --topic "rag-audit" --verify-draft "paper-research/rag-audit/drafts/related_work.tex"
python "scripts/build_bib.py" --topic "rag-audit" --prune-bib "paper-research/rag-audit/drafts/related_work.tex"
```

</details>

---

## Testing & Verification

All 96 unit tests run **100% offline** using realistic XML/JSON fixtures and are verified via GitHub Actions across **Ubuntu 22.04, Windows, and macOS** on Python **3.10, 3.12, and 3.13** ([.github/workflows/test.yml](./.github/workflows/test.yml)):

```bash
python -m unittest discover -s tests -v
```

### Repository Structure

```text
paper-research/
├── SKILL.md                          # Lean 80-line Agent Skill manifest (Antigravity / Claude / Codex / Cursor)
├── README.md                         # English documentation (default)
├── README.vi.md                      # Vietnamese documentation (Tiếng Việt)
├── CHANGELOG.md                      # Version history
├── CONTRIBUTING.md                   # Zero-dependency and offline-test requirements
├── install.ps1                       # One-line Windows PowerShell installer
├── install.sh                        # One-line macOS / Linux installer
├── LICENSE                           # MIT License
├── assets/                           # Adaptive Dark/Light halftone SVG banners
├── .github/workflows/test.yml        # Cross-platform CI matrix (Linux / Windows / macOS)
├── .github/ISSUE_TEMPLATE/            # Bug report and feature request forms
├── scripts/
│   ├── _common.py                    # Shared normalization, User-Agent & canonical cite_key engine
│   ├── search_papers.py              # 5-source retrieval, retractions, BM25, snowball, PRISMA telemetry, PDF/fulltext
│   ├── _venue_rank.py                # Verified OpenAlex journal metrics (2yr-IF, h-index) and CORE conference ranks
│   └── build_bib.py                  # BibTeX/RIS, compact 8-col matrix, PRISMA 2020 export, styles, prune & draft audit
├── references/
│   ├── benchmark_insights.md         # Architectural distillation from 55+ open-source research repos
│   ├── paper_outline.md              # Novelty report template, academic outline & pre-submission checklist
│   └── reviewer_rubric.md            # On-demand peer-review ("Reviewer 2") & rebuttal checklist
└── tests/
    ├── fixtures/                     # Offline arXiv, OpenAlex, Crossref, OpenReview & Europe PMC fixtures
    ├── test_search_papers.py         # Parser, retraction, OpenReview/EPMC, filter, snowball, cache & telemetry tests
    └── test_build_bib.py             # Dedupe, % [RETRACTED], PRISMA 2020, styles, pruning, links & draft audit tests
```

---

## Honest Limitations

- **HTML5 full text covers modern arXiv papers only:** Older arXiv papers and paywalled publisher PDFs fall back to `--fetch-pdf` (where Open Access exists) or remain conservatively labeled `abstract-only`.
- **Publisher bot-protection on `--check-links`:** Some publishers (e.g., ACM Digital Library) return `HTTP 403` to automated `HEAD`/`GET` requests even when the DOI resolves normally in a browser; verify `403` entries manually before removing them.
- **Anonymous OpenAlex quota:** Keyless queries share a daily IP budget; same-day caching avoids redundant calls, and setting a free `OPENALEX_API_KEY` raises limits for large-scale systematic reviews.

---

## License

Released under the [MIT License](./LICENSE).
