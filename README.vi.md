<p align="center"><a href="README.md">English</a> | <b>Tiếng Việt</b></p>

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg">
  <img alt="PAPER-RESEARCH" src="./assets/banner-dark.svg" width="760">
</picture>

<br/>

**Biến mọi AI coding agent thành trợ lý nghiên cứu khoa học không bịa trích dẫn.**  
*Không dependency ngoài · Không cần API key trả phí · Chạy chuẩn trên Antigravity, Claude Code, Codex CLI, Cursor & Gemini CLI.*

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Dependencies: stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen.svg)](#vì-sao-chọn-paper-research)
[![Agent Skills Standard](https://img.shields.io/badge/Agent%20Skills-SKILL.md-8A2BE2.svg)](#cài-đặt-đa-ide)
[![Tests: 96 Offline Passing](https://img.shields.io/badge/tests-96%20offline%20passing-success.svg)](#kiểm-thử--xác-minh)
[![Featured in agentic-awesome-skills](https://img.shields.io/badge/featured%20in-agentic--awesome--skills-orange.svg)](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/paper-research)
[![Listed in awesome-ai-for-science](https://img.shields.io/badge/listed%20in-awesome--ai--for--science-0ea5e9.svg)](https://github.com/ai4s-research/awesome-ai-for-science)
[![Available on Agensi](https://img.shields.io/badge/marketplace-agensi.io-10b981.svg)](https://www.agensi.io/skills/paper-research)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](./LICENSE)

[Dùng ngay](#chỉ-cần-hỏi-tự-nhiên) · [Cài đặt đa IDE](#cài-đặt-đa-ide) · [So sánh](#vì-sao-chọn-paper-research) · [Benchmark](#benchmark-thực-đo) · [Kiến trúc](#kiến-trúc-hệ-thống) · [CLI nâng cao](#hướng-dẫn-cli-nâng-cao)

</div>

---

> **Đúc kết từ 55+ repo nghiên cứu mã nguồn mở:** `paper-research` chắt lọc các mẫu thiết kế xuất sắc nhất — và loại bỏ các lỗi phổ biến nhất — từ **55+ academic agent, MCP server, công cụ quản lý BibTeX và bộ `SKILL.md`** (xem phân tích chi tiết tại [references/benchmark_insights.md](./references/benchmark_insights.md)).  
> **Đã góp mặt tại:** [`sickn33/agentic-awesome-skills`](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/paper-research) (danh mục skill cộng đồng, MIT, 100% Python stdlib) · [`ai4s-research/awesome-ai-for-science`](https://github.com/ai4s-research/awesome-ai-for-science) (danh sách AI for Science tuyển chọn) · [`agensi.io`](https://www.agensi.io/skills/paper-research) (chợ Agent Skills).

---

## Chỉ cần hỏi tự nhiên

Bạn không cần nhớ cờ lệnh CLI, tên tag hay định dạng file. Chỉ cần gọi `/paper-research` (hoặc hỏi thẳng bằng tiếng Việt/tiếng Anh tự nhiên) — toàn bộ việc tách truy vấn, quét đa nguồn, khử trùng lặp, xuất BibTeX và kiểm chứng trích dẫn đều diễn ra tự động ở hậu trường:

```text
Bạn:
  /paper-research Tìm giúp tôi các bài báo gần đây về kiểm chứng trích dẫn cho hệ thống RAG
  và đánh giá xem hướng kết hợp đồ thị tri thức đã có ai làm chưa.
```

Kết quả trả lời trên khung chat **gọn gàng, dễ đọc, copy dùng ngay** (không đổ JSON thô hay bảng hàng trăm dòng làm rối màn hình):

```text
Đã tìm và lọc trùng được 18 bài báo thực tế (2023–2026) từ arXiv, OpenAlex và Crossref.
Xu hướng chính hiện tập trung vào kiểm chứng ở mức câu/claim sau sinh văn bản; hướng dùng
đồ thị trích dẫn nhẹ tích hợp trực tiếp vào vòng sinh còn ít công trình công bố.

Top bài sát nhất:
1. VeriCite — đề xuất cơ chế kiểm chứng nhiều bước giúp giảm trích dẫn sai trong RAG.
   [qian2025vericite] H. Qian et al., "VeriCite: Towards Reliable Citations in
   Retrieval-Augmented Generation via Rigorous Verification," SIGIR-AP 2025, 2025.
2. Zero-shot Scientific Claim Verification — đánh giá khả năng dùng LLM đối chiếu claim với
   ngữ cảnh trích dẫn khoa học.
   [alvarez2024zero] C. Alvarez, M. Bennett, and L. L. Wang, "Zero-shot Scientific Claim
   Verification Using LLMs and Citation Text," Workshop on Scholarly Document Processing (SDP),
   pp. 269-276, Jan. 2024.
...

Danh sách đầy đủ và file trích dẫn đã được lưu gọn trong thư mục `paper-research/`.
```

Toàn bộ kết quả được gom gọn vào duy nhất 1 thư mục `paper-research/` trong dự án đang làm việc — **tuyệt đối không đẻ file rời ở thư mục gốc**:

```text
<your-project>/
└── paper-research/
    └── <topic-slug>/              # Bắt buộc tách thư mục 3 lớp (tự tạo slug nếu bỏ trống --topic)
        ├── <topic-slug>_report.md # Báo cáo tổng hợp (bảng 7 cột cố định, kiểm bởi --verify-report)
        ├── <topic-slug>_matrix.md # Bảng gọn 8 cột (tự xếp bài sát chủ đề lên đầu, metadata, chỉ số thật)
        ├── <topic-slug>_log.md    # Nhật ký truy vấn tự ghi nối (kèm metadata ngày giờ)
        ├── exports/               # references.bib, papers.ris, papers.csv, prisma_summary.md
        ├── fulltext/              # Toàn văn Markdown trích từ arXiv HTML5 (thuần Python stdlib)
        ├── pdfs/                  # PDF Open Access tải về (<cite_key>.pdf)
        ├── drafts/                # Chỉ tạo khi bạn chủ động yêu cầu viết nháp/mục bài báo
        └── .cache/                # search_results.json, screening_stats.json, notes_batch.json & cache
```

---

## Vì sao chọn `paper-research`?

Phần lớn công cụ nghiên cứu học thuật mã nguồn mở thường gặp một trong các rào cản: lỗi môi trường `pip`/Node phức tạp, bắt buộc API key trả phí, đổ toàn bộ JSON nặng vào context window, hoặc tự bịa trích dẫn khi API lỗi.

| Tiêu chí | `paper-research` | PaperQA2 | `paper-search-mcp` | `K-Dense` Skills | Perplexity |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Không dependency ngoài (thuần Python stdlib)** | **Có** | Không (`pip`/LLM) | Không (MCP runtime) | Một phần | Web app |
| **Không bắt buộc API key trả phí** | **Có** | Cần LLM API | Phần lớn | Một phần | Trả phí gói |
| **Chuẩn mở `SKILL.md` chạy đa IDE** | **Có** | Không | Chỉ MCP | **Có** | Không |
| **Quét đa nguồn thật (arXiv + OpenAlex + Crossref + OpenReview + Europe PMC)** | **Có** | S2 / local | **Có** | Một phần | Web search |
| **Snowballing 2 chiều (tham khảo ngược + trích dẫn xuôi)** | **Có (OpenAlex, 1–3 tầng)** | Không | Không | Một phần | Không |
| **Trích toàn văn không dependency (arXiv HTML5 -> MD)** | **Có** | Cần thư viện PDF | Cần thư viện PDF | Tool ngoài | Trích đoạn web |
| **Tự nâng cấp preprint -> bản xuất bản + `.bib` cộng dồn** | **Có** | Không | Không | Không | Không |
| **Kiểm chứng trích dẫn cơ học + chặn bài `[RETRACTED]` & cảnh báo scope** | **Có** | RAG nội bộ | Không | Một phần | Không |
| **Thống kê sàng lọc & xuất sơ đồ PRISMA 2020** | **Có** | Không | Không | Một phần | Không |
| **Tự bám ngôn ngữ `vi` / `en` (giữ chuẩn `.bib`/`.ris`)** | **Có** | Chỉ qua prompt | Không | Không | Chỉ qua prompt |
| **Unit test chạy 100% offline** | **Có (96 tests)** | Một phần | Một phần | Tùy skill | Không có |

---

## Benchmark thực đo

Đo trực tiếp trên **Windows 11 · Python 3.15.2 · 100% stdlib** (truy vấn thực tế: `"citation verification LLM"`, `--source all --limit 5 --year-from 2023`, có thể tự kiểm chứng lại bằng `scripts/` và `tests/`):

| Chỉ số đo | Kết quả thực đo | Ý nghĩa thực tế |
| :--- | :---: | :--- |
| **Dung lượng context của `SKILL.md`** | **80 dòng** | Progressive disclosure giữ chi phí nạp skill rất thấp; chỉ đọc `references/` khi cần. |
| **Giảm token stdout so với JSON đầy đủ** | **622 tok vs. 7,383 tok (-91.6%)** | Stdout chỉ in gọn 1 dòng/bài, còn toàn bộ abstract giữ nguyên trong `.cache/` cho script. |
| **Truy vấn live 3 nguồn (lần đầu / cold)** | **4.69 giây** | Retry/backoff thông minh, cô lập lỗi từng nguồn, không cần API key trả phí. |
| **Truy vấn lặp lại cùng ngày (warm cache)** | **0.198 giây (nhanh hơn 23.7×)** | Tránh rate-limit và tăng tốc rõ rệt khi lặp lại các vòng lọc tài liệu. |
| **Dedupe + BibTeX + Matrix 8 cột + IEEE + RIS** | **0.186 giây** | Gộp cộng dồn, giữ ghi chú tay, `cite_key` và chỉ số OpenAlex/CORE thật. |
| **Trích toàn văn arXiv HTML5 (`--fetch-fulltext`)** | **26–49 KB Markdown sạch/bài** | Trích trực tiếp tiêu đề mục & công thức LaTeX `<math alttext>` bằng `html.parser` thuần stdlib. |
| **Bộ unit test offline (`unittest`)** | **96/96 pass** | Fixture XML/JSON ổn định, chạy CI đồng nhất trên Linux, Windows và macOS. |

---

## Cài đặt đa IDE

`paper-research` tuân thủ chuẩn mở **Agent Skills (`SKILL.md`)**, cho phép bạn cài chỉ bằng **1 dòng lệnh cho Antigravity**, hoặc clone một lần để liên kết dùng chung trên **Claude Code, OpenAI Codex CLI, Cursor và Gemini CLI**.

### Cài nhanh cho Antigravity

#### Lựa chọn 1 — Cài đặt 1 dòng *(Khuyên dùng)*

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/justluan1/paper-research/main/install.ps1 | iex
  ```
- **macOS / Linux:**
  ```bash
  curl -sSL https://raw.githubusercontent.com/justluan1/paper-research/main/install.sh | bash
  ```
- Chọn một hoặc nhiều IDE với `--ide antigravity|claude|codex|cursor|gemini|all`; thêm `--uninstall` để gỡ:
  ```bash
  bash install.sh --ide all
  bash install.sh --ide all --uninstall
  ```
- PowerShell: chạy `.\install.ps1 --ide all` (hoặc thêm `--uninstall`).

#### Lựa chọn 2 — Git Clone trực tiếp

- **macOS / Linux:**
  ```bash
  git clone https://github.com/justluan1/paper-research.git "$HOME/.gemini/config/skills/paper-research"
  ```
- **Windows (`cmd`):**
  ```cmd
  git clone https://github.com/justluan1/paper-research.git "%USERPROFILE%\.gemini\config\skills\paper-research"
  ```

#### Lựa chọn 3 — `npx skills` CLI *(Hệ sinh thái Node.js)*

Nếu bạn đang dùng công cụ CLI `skills` đa nền tảng, `paper-research` hoàn toàn tương thích trực tiếp:

```bash
npx skills add justluan1/paper-research
```

*(Ưu tiên **Lựa chọn 1** nếu bạn muốn cài hoàn toàn không cần Node.js hay dependency ngoài.)*

#### Cập nhật phiên bản mới

- Nếu cài theo **Lựa chọn 1**: chạy lại đúng lệnh cài 1 dòng ở trên.
- Nếu cài theo **Lựa chọn 2**: chạy `git pull` ngay bên trong thư mục skill `paper-research`.
- Sau khi cập nhật, **khởi động lại Antigravity** để nạp phiên bản mới.

---

### Bảng đường dẫn theo từng AI Agent / IDE

| AI Agent / IDE | Đường dẫn Global (toàn máy) | Đường dẫn theo Project | Cách gọi |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `~/.gemini/config/skills/paper-research` | `.agents/skills/paper-research` | `/paper-research` |
| **Claude Code** | `~/.claude/skills/paper-research` | `.claude/skills/paper-research` | `/paper-research` |
| **OpenAI Codex CLI** | `~/.codex/skills/paper-research` | `.agents/skills/paper-research` hoặc `.codex/skills/` | `$paper-research` / tự động |
| **Cursor** | `~/.cursor/skills/paper-research` | `.cursor/skills/paper-research` hoặc `.agents/skills/` | `/paper-research` / tự động |
| **Gemini CLI** | `~/.gemini/skills/paper-research` | `.gemini/skills/paper-research` | Tự động / gọi skill |

<details>
<summary><b>Cài đặt đa IDE trên Windows (PowerShell — Thư mục thật, không dùng Junction)</b></summary>

> **Lưu ý cho Antigravity trên Windows:** **Không** dùng NTFS Junction (`mklink /J`) trong `~/.gemini/config/skills/` — bộ quét thư mục trên Windows của Antigravity bỏ qua reparse point/junction nên `/paper-research` sẽ không hiện trong menu `/`. Hãy dùng bộ cài dưới đây (tạo thư mục thật sạch 100%) hoặc `git clone` trực tiếp.

```powershell
# Cài thư mục thật cho cả Antigravity, Claude Code, Codex CLI, Cursor & Gemini CLI:
git clone https://github.com/justluan1/paper-research.git "$env:TEMP\paper-research-setup"
& "$env:TEMP\paper-research-setup\install.ps1" --ide all
Remove-Item -Recurse -Force "$env:TEMP\paper-research-setup"
```

*(Nếu bạn đang phát triển local trên Windows, hãy chạy lại `.\install.ps1` sau khi push, hoặc khai báo thư mục dev trong `%USERPROFILE%\.gemini\config\skills.json` theo chuẩn của Antigravity.)*

</details>

<details>
<summary><b>Liên kết 1 bản clone dùng chung nhiều IDE (macOS / Linux — Symlink)</b></summary>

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
<summary><b>Cài cục bộ theo Project (chia sẻ chung qua Git cho cả nhóm)</b></summary>

```bash
# Dùng chung cho Antigravity, Codex CLI và Cursor
mkdir -p .agents/skills
git clone https://github.com/justluan1/paper-research.git .agents/skills/paper-research

# Hoặc cài riêng cho Claude Code theo project
mkdir -p .claude/skills
cp -R .agents/skills/paper-research .claude/skills/paper-research
```

</details>

### Biến môi trường tùy chọn (không bắt buộc)

Mọi tính năng đều chạy ngay mà không cần key. Nếu chạy khảo sát quy mô lớn, bạn có thể đặt thêm:
- `PAPER_RESEARCH_EMAIL` — bổ sung `mailto:` vào header `User-Agent` để vào polite pool của Crossref.
- `OPENALEX_API_KEY` — API key miễn phí của OpenAlex để nâng hạn mức truy vấn mỗi ngày.

---

## Kiến trúc hệ thống

```mermaid
flowchart LR
    U["Prompt tự nhiên (/paper-research)"] --> A["Agent Reasoning (SKILL.md · 80 dòng)"]
    A -->|"1. Tự suy luận truy vấn & bộ lọc"| S["scripts/search_papers.py"]
    S -->|"Atom XML"| ARX["arXiv API"]
    S -->|"REST JSON + snowball + rút bài"| OAX["OpenAlex API"]
    S -->|"REST JSON + rút bài"| CRF["Crossref API"]
    S -->|"Tùy chọn: --source openreview"| ORV["OpenReview API v2"]
    S -->|"Tùy chọn: --source epmc (core)"| EPMC["Europe PMC API"]
    ARX & OAX & CRF & ORV & EPMC -->|"Cache + abstract + [OFF-TOPIC?] + screening_stats"| RAW["<topic-slug>/.cache/"]
    S -->|"--fetch-fulltext (arXiv HTML5)"| FT["<topic-slug>/fulltext/<key>.md"]
    S -->|"--fetch-pdf (OA fallback)"| PDF["<topic-slug>/pdfs/<key>.pdf"]
    S -->|"Tự động ghi nối"| LOG["<topic-slug>/<slug>_log.md"]
    RAW --> B["scripts/build_bib.py"]
    B -->|"Dedupe + Preprint->Published + % [RETRACTED]"| BIB["<topic-slug>/exports/references.bib"]
    B -->|"--export-ris"| RIS["<topic-slug>/exports/papers.ris"]
    B -->|"--export-csv (UTF-8 BOM)"| CSV["<topic-slug>/exports/papers.csv"]
    B -->|"--export-prisma (2 nhánh)"| PRI["<topic-slug>/exports/prisma_summary.md"]
    B -->|"--export-obsidian <dir>"| OBS["Obsidian Papers/<cite_key>.md (chuẩn Bases)"]
    B -->|"8 cột ưu tiên + --notes-json + strict VI gate"| MAT["<topic-slug>/<slug>_matrix.md"]
    BIB & MAT --> A
    A -->|"2. Báo cáo tổng hợp 7 cột (mặc định)"| NOV["<topic-slug>/<slug>_report.md"]
    A -->|"3. Soạn thảo & Phản biện (reviewer_rubric.md)"| DRF["<topic-slug>/drafts/*.tex / *.md"]
    NOV & DRF -->|"4. --verify-report, --verify-draft, --prune-bib & --check-links"| B
```

### Cơ chế chống Hallucination 2 tầng

1. **Tầng quy tắc & kiểm soát phạm vi nguồn (`SKILL.md` + `references/paper_outline.md` + `references/reviewer_rubric.md`):**
   - Quy tắc trích dẫn đóng: mọi `\cite{...}` hoặc `[@key]` bắt buộc tồn tại trong `paper-research/<topic-slug>/exports/references.bib`.
   - Phát hiện bài bị rút (`[RETRACTED]`): kiểm tra tự động qua OpenAlex (`is_retracted`), Crossref (`updated-by`, `relation.is-retracted-by`, `update-to` — không nhận nhầm erratum/correction) và Europe PMC (`pubTypeList`), lưu bền vững `% [RETRACTED]` trực tiếp trong `exports/references.bib`.
   - `Source Scope`: mặc định `abstract-only`, thành `pdf-ready` sau khi tải PDF và `full-text` sau khi trích arXiv HTML5 hoặc xác nhận đã đọc.
   - Chỉ số nguồn dùng bảng CORE 2023 (`CORE A*`–`CORE C`) cho hội nghị và chỉ số thật từ OpenAlex (`2yr-IF`, `h-index`) cho tạp chí; arXiv preprint và nguồn chưa xác minh giữ sạch (`None`), không tự đoán Q1–Q4.
   - Hỗ trợ kiểu trích dẫn IEEE (mặc định), APA và ACM; thiếu metadata sẽ được bỏ qua, không đoán.
   - Bộ tiêu chí phản biện & rebuttal (`references/reviewer_rubric.md`, chỉ nạp khi cần) giúp mô phỏng Reviewer 2 hoặc viết phản hồi mà không bịa điểm hay số liệu.
2. **Tầng kiểm chứng cơ học (`scripts/build_bib.py`):**
   - `--dump-notes-template` sinh sẵn `.cache/notes_batch.json` kèm đủ `cite_key`, abstract (hoặc `NO_ABSTRACT`) và cờ `off_topic_suspect`; `--lang vi` bật **strict mặc định** (trả exit code `1` nếu còn dòng chưa tóm tắt tiếng Việt, trừ khi truyền `--allow-untranslated`).
   - `--verify-report <report>` khóa bảng `Closest Prior Art Comparison` đúng **7 cột** (chặn cột cấm, `[NEEDS FULL-TEXT CHECK]`, placeholder và key thiếu/retracted).
   - `--verify-draft` kiểm tra citation LaTeX/Pandoc, cảnh báo nguồn chưa đọc và **báo lỗi chặn (exit code `1`)** nếu thiếu key hoặc trích nhầm bài `[RETRACTED]`; `--prune-bib <draft>` xuất file `exports/references_submission.bib` chỉ chứa các bài được trích.
   - `--export-prisma` xuất bảng tổng hợp và sơ đồ luồng ASCII chuẩn PRISMA 2020 2 nhánh vào `exports/prisma_summary.md`.
   - `--export-obsidian <dir>` xuất mỗi paper đã kiểm chứng thành 1 file `.md` riêng (`<cite_key>.md`) tương thích **Obsidian Bases** (`title`, `authors`, `year`, `venue`, `cite_key`, `doi`, `url`, `source_scope`, `rank_quartile`, `retracted`, `status`, `method`, `key_result`, `gap`, `pdf_path`), cảnh báo rõ bài `[RETRACTED]` và bỏ qua file đã tồn tại để giữ nguyên ghi chú tay.
   - `--check-links` kiểm tra trạng thái sống/chết của DOI/URL bằng HTTP `HEAD` (tự fallback `GET` 1-byte khi gặp `HTTP 405`).

---

## Demo tổng quan lai (1 hạt giống → trọn bộ file xuất)

```bash
# 1. Từ 1 DOI hoặc tiêu đề gần đúng + tìm kiếm từ khóa (snowballing 2 tầng, chống chu trình)
python scripts/search_papers.py --query "RAG citation verification" --snowball "VeriCite Reliable Citations" --depth 2 --max-per-hop 25 --max-nodes 80 --topic rag-hybrid
# 2. Lọc trùng, kiểm tra [RETRACTED] và xuất BibTeX + RIS + CSV (Excel/Rayyan) + PRISMA 2020 2 nhánh
python scripts/build_bib.py --topic rag-hybrid --lang vi --export-ris --export-csv --export-prisma --export-obsidian "path/to/Vault/Research/Papers"
```

---

## Hướng dẫn CLI nâng cao

Cả 2 script đều có thể chạy độc lập trực tiếp từ terminal hoặc CI mà không cần agent.

<details>
<summary><b>Mở rộng để xem các lệnh CLI đầy đủ (`search_papers.py` & `build_bib.py`)</b></summary>

```powershell
# 1. Tìm kiếm đa nguồn + tách thư mục chủ đề (--topic) + trích toàn văn arXiv HTML5
python "scripts/search_papers.py" `
  --query "retrieval augmented generation citation verification" `
  --source all `
  --limit 8 `
  --year-from 2022 `
  --min-citations 5 `
  --topic "rag-audit" `
  --fetch-fulltext

# 2. Snowballing 2 chiều nhiều tầng (DOI, OpenAlex ID, arXiv ID hoặc tiêu đề gần đúng)
python "scripts/search_papers.py" `
  --snowball "arXiv:2401.12345" `
  --depth 2 --direction both --max-per-hop 30 --max-nodes 100 `
  --limit 8 --tag "rag-snowball" --append

# 3. Quét hội nghị ML/AI trên OpenReview hoặc y sinh trên Europe PMC (+ tùy chọn lọc bài bị rút)
python "scripts/search_papers.py" `
  --query "citation verification" `
  --source arxiv,openalex,openreview `
  --exclude-retracted --append

python "scripts/search_papers.py" `
  --query "clinical LLM hallucination" `
  --source epmc --year-from 2023 --append

# 4. Tùy chọn tải PDF Open Access dự phòng & cấu hình TTL cache
python "scripts/search_papers.py" `
  --query "citation hallucination detection" `
  --fetch-pdf --cache-ttl 7 --append

# 5. Kiểm tra kết nối đủ 5 nguồn miễn phí hoặc xóa cache
python "scripts/search_papers.py" --doctor
python "scripts/search_papers.py" --clear-cache

# 6. Tạo template ghi chú, rồi khử trùng lặp, xuất matrix ưu tiên, RIS, CSV & PRISMA 2020
python "scripts/build_bib.py" --topic "rag-audit" --dump-notes-template
python "scripts/build_bib.py" --topic "rag-audit" --lang vi --style apa --notes-json "paper-research/rag-audit/.cache/notes_batch.json" --export-ris --export-csv --export-prisma

# 7. Kiểm tra link DOI/URL trong paper-research/rag-audit/exports/references.bib
python "scripts/build_bib.py" --topic "rag-audit" --check-links

# 8. Kiểm tra báo cáo 7 cột, kiểm chứng bản thảo hoặc rút gọn .bib khi nộp bài
python "scripts/build_bib.py" --topic "rag-audit" --verify-report "paper-research/rag-audit/rag-audit_report.md"
python "scripts/build_bib.py" --topic "rag-audit" --verify-draft "paper-research/rag-audit/drafts/related_work.tex"
python "scripts/build_bib.py" --topic "rag-audit" --prune-bib "paper-research/rag-audit/drafts/related_work.tex"
```

</details>

---

## Kiểm thử & Xác minh

Toàn bộ **96 unit test** chạy **100% offline** bằng fixture XML/JSON và được kiểm tra tự động qua GitHub Actions trên **Ubuntu 22.04, Windows và macOS** với Python **3.10, 3.12 và 3.13** ([.github/workflows/test.yml](./.github/workflows/test.yml)):

```bash
python -m unittest discover -s tests -v
```

### Cấu trúc Repository

```text
paper-research/
├── SKILL.md                          # Định nghĩa skill gọn 80 dòng (Antigravity / Claude / Codex / Cursor)
├── README.md                         # Tài liệu tiếng Anh (mặc định)
├── README.vi.md                      # Tài liệu tiếng Việt
├── CHANGELOG.md                      # Lịch sử phiên bản
├── CONTRIBUTING.md                   # Quy tắc zero-dependency và test offline
├── install.ps1                       # Script cài đặt 1 dòng cho Windows PowerShell
├── install.sh                        # Script cài đặt 1 dòng cho macOS / Linux
├── LICENSE                           # Giấy phép MIT
├── assets/                           # Banner SVG halftone tự đổi Dark/Light mode
├── .github/workflows/test.yml        # CI đa nền tảng (Linux / Windows / macOS)
├── .github/ISSUE_TEMPLATE/            # Mẫu báo lỗi và đề xuất tính năng
├── scripts/
│   ├── _common.py                    # Hàm chuẩn hóa, User-Agent & sinh cite_key dùng chung
│   ├── search_papers.py              # Quét 5 nguồn, phát hiện rút bài, BM25, snowball, telemetry PRISMA, PDF/fulltext
│   ├── _venue_rank.py                # Tra chỉ số OpenAlex thật (2yr-IF, h-index) và hạng hội nghị CORE
│   └── build_bib.py                  # BibTeX/RIS, matrix gọn 8 cột, xuất PRISMA 2020, style, prune & kiểm tra bản thảo
├── references/
│   ├── benchmark_insights.md         # Tổng hợp tinh hoa từ 55+ repo nghiên cứu mã nguồn mở
│   ├── paper_outline.md              # Mẫu novelty report, khung bài báo học thuật & checklist trước khi nộp
│   └── reviewer_rubric.md            # Bộ tiêu chí phản biện ("Reviewer 2") & khung viết rebuttal (nạp theo yêu cầu)
└── tests/
    ├── fixtures/                     # Fixture offline (arXiv, OpenAlex, Crossref, OpenReview, Europe PMC)
    ├── test_search_papers.py         # Unit test parser, rút bài, OpenReview/EPMC, lọc, snowball, cache & telemetry
    └── test_build_bib.py             # Unit test dedupe, % [RETRACTED], PRISMA 2020, RIS, style, prune, link & draft
```

---

## Hạn chế cần lưu ý

- **Toàn văn HTML5 chỉ áp dụng cho bài arXiv mới:** Các bài arXiv cũ hoặc bài bị paywall trên tạp chí thương mại sẽ chuyển sang tải PDF mở (`--fetch-pdf` nếu có) hoặc giữ nhãn `abstract-only` để tránh suy diễn sai.
- **Chặn bot ở một số nhà xuất bản khi chạy `--check-links`:** Một số cổng như ACM Digital Library có thể trả `HTTP 403` với request tự động dù DOI mở bình thường trên trình duyệt — nên mở kiểm tra thủ công các link `403` trước khi xóa.
- **Hạn mức ẩn danh của OpenAlex:** Chạy không key chia sẻ hạn mức ngày theo IP; cache cùng ngày đã giảm mạnh số lần gọi lặp, và có thể đặt `OPENALEX_API_KEY` miễn phí nếu chạy khảo sát quy mô lớn.

---

## Giấy phép

Phát hành theo giấy phép [MIT License](./LICENSE).
