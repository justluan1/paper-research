#!/usr/bin/env python3
"""Deduplicate paper metadata, build/merge references.bib and literature_matrix.md,
export RIS (Zotero-ready), check DOI/URL links, and verify manuscript citations.

Uses only the Python 3 standard library. Supports safe incremental updates that
preserve existing cite_keys, Source Scope tags, and analytical notes in
literature_matrix.md.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable
import urllib.error
import urllib.request

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from _common import (  # noqa: E402
    CACHE_SUBDIR,
    DEFAULT_OUT_DIR,
    TITLE_STOPWORDS,
    USER_AGENT_BASE,
    build_user_agent as _build_user_agent,
    extract_surname as _extract_surname,
    extract_title_keyword as _extract_title_keyword,
    generate_cite_key_from_parts,
    normalize_arxiv_id,
    normalize_doi,
    normalize_title,
    normalize_whitespace,
    to_ascii_slug,
)
from _venue_rank import VALID_RANKS, rank_venue  # noqa: E402

ENTRY_TYPE_PRIORITY = {
    "article": 4,
    "inproceedings": 4,
    "book": 3,
    "misc": 1,
}

RIS_TYPE_MAP = {
    "article": "JOUR",
    "inproceedings": "CONF",
    "book": "BOOK",
    "misc": "GEN",
}

MATRIX_HEADER_EN = (
    "| Cite Key | Title | Authors | Year | Venue | Rank / Quartile | DOI/URL | Source Scope | "
    "Topic/Tag | IEEE Reference | Method/Contribution | Limitations | Relevance/Novelty Notes |"
)
MATRIX_HEADER_VI = (
    "| Cite Key | Tiêu đề gốc (Title) | Tác giả | Năm | Nơi công bố (Venue) | Xếp hạng / Quartile | "
    "DOI/URL | Source Scope | Chủ đề / Tag | Trích dẫn (IEEE) | Phương pháp / Đóng góp | Hạn chế | Liên quan / Độ mới |"
)
MATRIX_HEADER = MATRIX_HEADER_EN
MATRIX_SEPARATOR = (
    "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
)
DEFAULT_PLACEHOLDER_EN = "_TBD_"
DEFAULT_PLACEHOLDER_VI = "_Chưa phân tích_"
DEFAULT_PLACEHOLDER = DEFAULT_PLACEHOLDER_EN
VALID_SOURCE_SCOPES = {"full-text", "pdf-ready", "abstract-only"}
DEFAULT_SOURCE_SCOPE = "abstract-only"
VALID_LANGS = ("auto", "vi", "en")

VIETNAMESE_DIACRITIC_RE = re.compile(
    r"[ăâđêôơưĂÂĐÊÔƠƯàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩ"
    r"òóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]"
)
VIETNAMESE_HINT_WORDS = {
    "nghien", "cuu", "bai", "bao", "tai", "lieu", "phuong", "phap",
    "tong", "quan", "kiem", "tra", "trung", "y", "tuong", "trich", "dan",
}

LATEX_CITE_RE = re.compile(
    r"\\(?:cite|citep|citet|citealt|citealp|citeauthor|citeyear|"
    r"parencite|textcite|autocite|footcite|nocite)\*?"
    r"(?:\[[^\]]*\])?(?:\[[^\]]*\])?\{([^}]+)\}"
)
PANDOC_CITE_BLOCK_RE = re.compile(r"\[([^\]]*@[A-Za-z0-9_:-]+[^\]]*)\]")
PANDOC_KEY_RE = re.compile(r"(?<![A-Za-z0-9._%+-])@([A-Za-z0-9][A-Za-z0-9_:-]*)")


@dataclass
class BibEntry:
    """Normalized bibliography entry shared across JSON, BibTeX, RIS, and Markdown matrix."""

    cite_key: str = ""
    entry_type: str = "misc"
    title: str = ""
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    volume: str = ""
    number: str = ""
    pages: str = ""
    month: str = ""
    doi: str = ""
    arxiv_id: str = ""
    primary_category: str = ""
    url: str = ""
    abstract: str = ""
    citation_count: int | None = None
    source: str = ""
    source_scope: str = DEFAULT_SOURCE_SCOPE
    tag: str = ""
    local_pdf: str = ""
    extra_fields: dict[str, str] = field(default_factory=dict)


def escape_latex(text: str) -> str:
    """Escape special LaTeX characters safely for BibTeX text fields."""
    if not text:
        return ""
    replacements = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def unescape_latex(text: str) -> str:
    """Reverse escape_latex so incremental BibTeX round-trips stay idempotent."""
    if not text:
        return ""
    result = text
    pairs = [
        (r"\textbackslash{}", "\x00BACKSLASH\x00"),
        (r"\textasciitilde{}", "~"),
        (r"\textasciicircum{}", "^"),
        (r"\{", "{"),
        (r"\}", "}"),
        (r"\&", "&"),
        (r"\%", "%"),
        (r"\$", "$"),
        (r"\#", "#"),
        (r"\_", "_"),
    ]
    for src, dst in pairs:
        result = result.replace(src, dst)
    return result.replace("\x00BACKSLASH\x00", "\\")


def sanitize_url_for_bib(value: str) -> str:
    """Keep URLs/DOIs valid for BibTeX while stripping stray braces/newlines."""
    return normalize_whitespace(value).replace("{", "").replace("}", "")


def generate_cite_key(entry: BibEntry, used_keys: set[str]) -> str:
    """Generate a deterministic, collision-free ASCII BibTeX cite_key."""
    return generate_cite_key_from_parts(
        authors=entry.authors,
        year=entry.year,
        title=entry.title,
        used_keys=used_keys,
    )


def _is_generic_venue(venue: str) -> bool:
    v = venue.strip().lower()
    return not v or v in {"arxiv", "arxiv preprint", "preprint"}


def _merge_tags(*raw_tags: str) -> str:
    """Merge comma-separated topic tags without duplicates, preserving order."""
    merged: list[str] = []
    seen: set[str] = set()
    for raw in raw_tags:
        for part in str(raw or "").split(","):
            token = normalize_whitespace(part)
            if not token or token == "-":
                continue
            low = token.lower()
            if low not in seen:
                seen.add(low)
                merged.append(token)
    return ", ".join(merged)


def _is_preprint_entry(entry: BibEntry) -> bool:
    has_published_doi = bool(entry.doi) and not entry.doi.startswith("10.48550/arxiv")
    return (entry.entry_type == "misc" or _is_generic_venue(entry.venue)) and not has_published_doi


def _is_published_entry(entry: BibEntry) -> bool:
    has_published_doi = bool(entry.doi) and not entry.doi.startswith("10.48550/arxiv")
    return entry.entry_type in {"article", "inproceedings", "book"} and (
        not _is_generic_venue(entry.venue) or has_published_doi
    )


def merge_entries(primary: BibEntry, incoming: BibEntry) -> BibEntry:
    """Merge duplicate entries, preserving primary cite_key and enriching metadata."""
    merged = BibEntry(
        cite_key=primary.cite_key or incoming.cite_key,
        entry_type=primary.entry_type,
        title=primary.title or incoming.title,
        authors=list(primary.authors),
        year=primary.year,
        venue=primary.venue,
        volume=primary.volume or incoming.volume,
        number=primary.number or incoming.number,
        pages=primary.pages or incoming.pages,
        month=primary.month or incoming.month,
        doi=primary.doi or incoming.doi,
        arxiv_id=primary.arxiv_id or incoming.arxiv_id,
        primary_category=primary.primary_category or incoming.primary_category,
        url=primary.url or incoming.url,
        abstract=primary.abstract,
        citation_count=primary.citation_count,
        source=primary.source or incoming.source,
        source_scope=max(
            (primary.source_scope, incoming.source_scope),
            key={"abstract-only": 0, "pdf-ready": 1, "full-text": 2}.get,
        ),
        tag=_merge_tags(primary.tag, incoming.tag),
        local_pdf=primary.local_pdf or incoming.local_pdf,
        extra_fields={**incoming.extra_fields, **primary.extra_fields},
    )

    p_rank = ENTRY_TYPE_PRIORITY.get(primary.entry_type, 1)
    i_rank = ENTRY_TYPE_PRIORITY.get(incoming.entry_type, 1)
    if i_rank > p_rank:
        merged.entry_type = incoming.entry_type

    if _is_generic_venue(merged.venue) and not _is_generic_venue(incoming.venue):
        merged.venue = incoming.venue
    elif not merged.venue and incoming.venue:
        merged.venue = incoming.venue

    if len(incoming.authors) > len(merged.authors):
        merged.authors = list(incoming.authors)

    if merged.year is None and incoming.year is not None:
        merged.year = incoming.year
    elif i_rank > p_rank and incoming.year is not None:
        merged.year = incoming.year

    if merged.doi and (not merged.url or "openalex.org" in merged.url):
        merged.url = f"https://doi.org/{merged.doi}"
    elif not merged.url and incoming.url:
        merged.url = incoming.url

    if len(incoming.abstract) > len(merged.abstract):
        merged.abstract = incoming.abstract
    if incoming.citation_count is not None:
        if merged.citation_count is None or incoming.citation_count > merged.citation_count:
            merged.citation_count = incoming.citation_count

    if incoming.source and incoming.source not in merged.source.split(","):
        merged.source = f"{merged.source},{incoming.source}".strip(",")

    return merged


def _find_duplicate_index(
    entry: BibEntry,
    doi_index: dict[str, int],
    arxiv_index: dict[str, int],
    title_index: dict[str, int],
    short_title_author_index: dict[tuple[str, str], int] | None = None,
) -> int | None:
    if entry.doi and entry.doi in doi_index:
        return doi_index[entry.doi]
    if entry.arxiv_id and entry.arxiv_id in arxiv_index:
        return arxiv_index[entry.arxiv_id]
    norm_t = normalize_title(entry.title)
    if norm_t and len(norm_t) >= 8 and norm_t in title_index:
        return title_index[norm_t]
    if short_title_author_index and norm_t and len(norm_t) >= 4 and entry.authors:
        surname = _extract_surname(entry.authors[0])
        if surname and surname != "anon" and (norm_t, surname) in short_title_author_index:
            return short_title_author_index[(norm_t, surname)]
    return None


def deduplicate_and_merge(
    existing_entries: list[BibEntry],
    new_entries: list[BibEntry],
    upgraded_log: list[str] | None = None,
) -> tuple[list[BibEntry], int, int]:
    """Deduplicate new entries against existing entries and each other.

    Returns (merged_entries, added_count, merged_duplicate_count).
    """
    entries: list[BibEntry] = []
    doi_index: dict[str, int] = {}
    arxiv_index: dict[str, int] = {}
    title_index: dict[str, int] = {}
    short_title_author_index: dict[tuple[str, str], int] = {}
    used_keys: set[str] = set()

    def _register_indices(idx: int, item: BibEntry) -> None:
        if item.doi:
            doi_index[item.doi] = idx
        if item.arxiv_id:
            arxiv_index[item.arxiv_id] = idx
        norm_t = normalize_title(item.title)
        if norm_t and len(norm_t) >= 8:
            title_index[norm_t] = idx
        if norm_t and len(norm_t) >= 4 and item.authors:
            surname = _extract_surname(item.authors[0])
            if surname and surname != "anon":
                short_title_author_index[(norm_t, surname)] = idx

    for item in existing_entries:
        if item.cite_key:
            used_keys.add(item.cite_key)
        idx = len(entries)
        entries.append(item)
        _register_indices(idx, item)

    added_count = 0
    duplicate_count = 0

    for item in new_entries:
        if not item.title and not item.doi:
            continue
        dup_idx = _find_duplicate_index(
            item,
            doi_index,
            arxiv_index,
            title_index,
            short_title_author_index,
        )
        if dup_idx is not None:
            before = entries[dup_idx]
            after = merge_entries(before, item)
            entries[dup_idx] = after
            _register_indices(dup_idx, after)
            duplicate_count += 1
            if upgraded_log is not None and _is_preprint_entry(before) and _is_published_entry(after):
                doi_suffix = f" (doi:{after.doi})" if after.doi else ""
                upgraded_log.append(
                    f"[upgraded preprint -> published] {after.cite_key}: "
                    f"{before.venue or 'arXiv preprint'} -> {after.venue or after.entry_type}{doi_suffix}"
                )
        else:
            if not item.cite_key or item.cite_key in used_keys:
                item.cite_key = generate_cite_key(item, used_keys)
            else:
                used_keys.add(item.cite_key)
            idx = len(entries)
            entries.append(item)
            _register_indices(idx, item)
            added_count += 1

    for item in entries:
        if not item.cite_key:
            item.cite_key = generate_cite_key(item, used_keys)

    return entries, added_count, duplicate_count


def _strip_outer_delimiters(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == "{" and value[-1] == "}":
        value = value[1:-1]
    elif len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1]
    return value.strip()


def parse_bibtex_text(text: str) -> list[BibEntry]:
    """Parse a BibTeX (.bib) string into BibEntry objects using stdlib only."""
    entries: list[BibEntry] = []
    pos = 0
    length = len(text)

    while pos < length:
        at_idx = text.find("@", pos)
        if at_idx == -1:
            break
        open_idx = text.find("{", at_idx)
        if open_idx == -1:
            break
        entry_type = text[at_idx + 1 : open_idx].strip().lower()
        if entry_type in {"comment", "preamble", "string"} or not entry_type.isalpha():
            pos = open_idx + 1
            continue

        depth = 0
        end_idx = open_idx
        while end_idx < length:
            ch = text[end_idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    break
            end_idx += 1

        if depth != 0:
            break

        body = text[open_idx + 1 : end_idx].strip()
        pos = end_idx + 1

        comma_idx = body.find(",")
        if comma_idx == -1:
            continue
        cite_key = body[:comma_idx].strip()
        fields_str = body[comma_idx + 1 :]
        fields = _parse_bibtex_fields(fields_str)

        title = unescape_latex(fields.pop("title", ""))
        raw_authors = unescape_latex(fields.pop("author", ""))
        authors = [a.strip() for a in re.split(r"\s+and\s+", raw_authors) if a.strip()] if raw_authors else []

        year_raw = fields.pop("year", "")
        year_match = re.search(r"\d{4}", year_raw)
        year = int(year_match.group(0)) if year_match else None

        venue = unescape_latex(
            fields.pop("journal", "")
            or fields.pop("booktitle", "")
            or fields.pop("publisher", "")
            or fields.pop("howpublished", "")
        )
        volume = unescape_latex(fields.pop("volume", ""))
        number = unescape_latex(fields.pop("number", ""))
        pages = unescape_latex(fields.pop("pages", ""))
        month = unescape_latex(fields.pop("month", ""))
        doi = normalize_doi(fields.pop("doi", ""))
        eprint = normalize_arxiv_id(fields.pop("eprint", ""))
        archive_prefix = fields.pop("archiveprefix", "")
        primary_class = fields.pop("primaryclass", "")
        url = sanitize_url_for_bib(fields.pop("url", ""))
        if not eprint and "arxiv.org" in url.lower():
            eprint = normalize_arxiv_id(url)
        if archive_prefix and archive_prefix.lower() != "arxiv":
            fields["archivePrefix"] = archive_prefix
        if not venue and eprint:
            venue = "arXiv preprint"

        entries.append(
            BibEntry(
                cite_key=cite_key,
                entry_type=entry_type if entry_type in ENTRY_TYPE_PRIORITY else "misc",
                title=title,
                authors=authors,
                year=year,
                venue=venue,
                volume=volume,
                number=number,
                pages=pages,
                month=month,
                doi=doi,
                arxiv_id=eprint,
                primary_category=primary_class,
                url=url,
                source="existing_bib",
                extra_fields=fields,
            )
        )
    return entries


def _parse_bibtex_fields(fields_str: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    i = 0
    n = len(fields_str)

    while i < n:
        while i < n and fields_str[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break

        eq_idx = fields_str.find("=", i)
        if eq_idx == -1:
            break
        key = fields_str[i:eq_idx].strip().lower()
        i = eq_idx + 1
        while i < n and fields_str[i] in " \t\r\n":
            i += 1
        if i >= n:
            break

        if fields_str[i] == "{":
            depth = 0
            start = i
            while i < n:
                if fields_str[i] == "{" and (i == 0 or fields_str[i - 1] != "\\"):
                    depth += 1
                elif fields_str[i] == "}" and (i == 0 or fields_str[i - 1] != "\\"):
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                i += 1
            raw_val = fields_str[start:i]
        elif fields_str[i] == '"':
            start = i
            i += 1
            while i < n:
                if fields_str[i] == '"' and fields_str[i - 1] != "\\":
                    i += 1
                    break
                i += 1
            raw_val = fields_str[start:i]
        else:
            start = i
            while i < n and fields_str[i] not in ",\r\n":
                i += 1
            raw_val = fields_str[start:i]

        if key:
            fields[key] = normalize_whitespace(_strip_outer_delimiters(raw_val))

    return fields


def format_bibtex_entry(entry: BibEntry) -> str:
    """Render a single BibEntry as a clean, valid BibTeX block."""
    lines: list[str] = [f"@{entry.entry_type}{{{entry.cite_key},"]
    fields: list[tuple[str, str]] = []

    if entry.title:
        fields.append(("title", f"{{{escape_latex(entry.title)}}}"))
    if entry.authors:
        author_str = " and ".join(escape_latex(a) for a in entry.authors)
        fields.append(("author", f"{{{author_str}}}"))
    if entry.year is not None:
        fields.append(("year", f"{{{entry.year}}}"))

    if entry.entry_type == "article" and entry.venue:
        fields.append(("journal", f"{{{escape_latex(entry.venue)}}}"))
    elif entry.entry_type == "inproceedings" and entry.venue:
        fields.append(("booktitle", f"{{{escape_latex(entry.venue)}}}"))
    elif entry.entry_type == "book" and entry.venue:
        fields.append(("publisher", f"{{{escape_latex(entry.venue)}}}"))
    elif entry.venue and not _is_generic_venue(entry.venue):
        fields.append(("howpublished", f"{{{escape_latex(entry.venue)}}}"))

    if entry.volume:
        fields.append(("volume", f"{{{escape_latex(entry.volume)}}}"))
    if entry.number:
        fields.append(("number", f"{{{escape_latex(entry.number)}}}"))
    if entry.pages:
        fields.append(("pages", f"{{{escape_latex(entry.pages)}}}"))
    if entry.month:
        fields.append(("month", f"{{{escape_latex(entry.month)}}}"))

    if entry.doi:
        fields.append(("doi", f"{{{sanitize_url_for_bib(entry.doi)}}}"))
    if entry.arxiv_id:
        fields.append(("eprint", f"{{{sanitize_url_for_bib(entry.arxiv_id)}}}"))
        fields.append(("archivePrefix", "{arXiv}"))
        if entry.primary_category:
            fields.append(("primaryClass", f"{{{sanitize_url_for_bib(entry.primary_category)}}}"))
    if entry.url:
        fields.append(("url", f"{{{sanitize_url_for_bib(entry.url)}}}"))

    for extra_k, extra_v in sorted(entry.extra_fields.items()):
        if extra_v:
            fields.append((extra_k, f"{{{extra_v}}}"))

    for idx, (k, v) in enumerate(fields):
        comma = "," if idx < len(fields) - 1 else ""
        lines.append(f"  {k} = {v}{comma}")
    lines.append("}")
    return "\n".join(lines)


def render_bibtex(entries: list[BibEntry]) -> str:
    """Render all entries to a clean BibTeX document."""
    if not entries:
        return "% Generated by paper-research (no entries yet)\n"
    header = "% Generated and maintained by paper-research — do not fabricate citations.\n\n"
    return header + "\n\n".join(format_bibtex_entry(e) for e in entries) + "\n"


def format_ris_entry(entry: BibEntry) -> str:
    """Render a single BibEntry in standard RIS format (Zotero / Mendeley compatible)."""
    ris_type = RIS_TYPE_MAP.get(entry.entry_type, "GEN")
    lines = [f"TY  - {ris_type}"]
    if entry.cite_key:
        lines.append(f"ID  - {entry.cite_key}")
    if entry.title:
        lines.append(f"TI  - {normalize_whitespace(entry.title)}")
    for author in entry.authors:
        cleaned_author = normalize_whitespace(author)
        if cleaned_author:
            lines.append(f"AU  - {cleaned_author}")
    if entry.year is not None:
        lines.append(f"PY  - {entry.year}")
    if entry.venue:
        if ris_type == "JOUR":
            lines.append(f"JO  - {normalize_whitespace(entry.venue)}")
        elif ris_type == "BOOK":
            lines.append(f"PB  - {normalize_whitespace(entry.venue)}")
        else:
            lines.append(f"T2  - {normalize_whitespace(entry.venue)}")
    if entry.volume:
        lines.append(f"VL  - {normalize_whitespace(entry.volume)}")
    if entry.number:
        lines.append(f"IS  - {normalize_whitespace(entry.number)}")
    if entry.pages:
        page_parts = re.split(r"[-–—]+", normalize_whitespace(entry.pages), maxsplit=1)
        if page_parts and page_parts[0]:
            lines.append(f"SP  - {page_parts[0].strip()}")
        if len(page_parts) > 1 and page_parts[1].strip():
            lines.append(f"EP  - {page_parts[1].strip()}")
    if entry.doi:
        lines.append(f"DO  - {entry.doi}")
    target_url = entry.url or (f"https://doi.org/{entry.doi}" if entry.doi else "")
    if target_url:
        lines.append(f"UR  - {target_url}")
    if entry.abstract:
        lines.append(f"AB  - {normalize_whitespace(entry.abstract)}")
    notes_parts = []
    if entry.cite_key:
        notes_parts.append(f"Cite Key: {entry.cite_key}")
    if entry.arxiv_id:
        notes_parts.append(f"arXiv:{entry.arxiv_id}")
    if notes_parts:
        lines.append("N1  - " + "; ".join(notes_parts))
    lines.append("ER  - ")
    return "\n".join(lines)


def render_ris(entries: list[BibEntry]) -> str:
    """Render all entries into a Zotero-compatible RIS file."""
    if not entries:
        return ""
    return "\n\n".join(format_ris_entry(e) for e in entries) + "\n"


def _format_ieee_author_name(name: str) -> str:
    """Format a single author name in IEEE style (e.g., 'J. García')."""
    cleaned = normalize_whitespace(name)
    if not cleaned:
        return ""
    if "," in cleaned:
        surname, given = [p.strip() for p in cleaned.split(",", 1)]
        given_tokens = [t for t in given.split() if t]
    else:
        tokens = cleaned.split()
        if len(tokens) == 1:
            return tokens[0]
        # Handle trailing single initial like 'Lalitha T.' gracefully.
        if len(tokens[-1].rstrip(".")) == 1:
            return cleaned
        surname = tokens[-1]
        given_tokens = tokens[:-1]

    initials = " ".join(f"{t[0]}." if not t.endswith(".") else t for t in given_tokens if t)
    return f"{initials} {surname}".strip() if initials else surname


def format_ieee_citation(entry: BibEntry, label: str | None = None) -> str:
    """Format a real-metadata-only IEEE-style reference string synchronized with cite_key.

    Pattern:
      [Key] Authors, "Title," Venue, vol. X, no. Y, pp. Z, Month Year.
    Missing fields (vol/no/pp/month/venue/year) are omitted cleanly — never fabricated.
    """
    tag = label or entry.cite_key or "ref"
    ieee_authors = [_format_ieee_author_name(a) for a in entry.authors if normalize_whitespace(a)]
    if not ieee_authors:
        author_part = "Unknown Author"
    elif len(ieee_authors) == 1:
        author_part = ieee_authors[0]
    elif len(ieee_authors) == 2:
        author_part = f"{ieee_authors[0]} and {ieee_authors[1]}"
    elif len(ieee_authors) <= 6:
        author_part = ", ".join(ieee_authors[:-1]) + f", and {ieee_authors[-1]}"
    else:
        author_part = f"{ieee_authors[0]} et al."

    title = normalize_whitespace(entry.title or "Untitled").rstrip(".")

    venue_part = normalize_whitespace(entry.venue)
    if _is_generic_venue(venue_part) and entry.arxiv_id:
        venue_part = f"arXiv preprint arXiv:{entry.arxiv_id}"
    elif _is_generic_venue(venue_part):
        venue_part = ""

    tail_parts: list[str] = []
    if venue_part:
        tail_parts.append(venue_part)
    if entry.volume:
        tail_parts.append(f"vol. {normalize_whitespace(entry.volume)}")
    if entry.number:
        tail_parts.append(f"no. {normalize_whitespace(entry.number)}")
    if entry.pages:
        tail_parts.append(f"pp. {normalize_whitespace(entry.pages)}")

    date_parts: list[str] = []
    if entry.month:
        date_parts.append(normalize_whitespace(entry.month))
    if entry.year is not None:
        date_parts.append(str(entry.year))
    if date_parts:
        tail_parts.append(" ".join(date_parts))

    if tail_parts:
        return f'[{tag}] {author_part}, "{title}," ' + ", ".join(tail_parts) + "."
    return f'[{tag}] {author_part}, "{title}."'


def format_reference(entry: BibEntry, style: str = "ieee") -> str:
    """Format a citation in a requested style using only present metadata."""
    if style == "ieee":
        return format_ieee_citation(entry)
    if style == "apa":
        authors = []
        for author in entry.authors:
            if "," in author:
                surname, given = [part.strip() for part in author.split(",", 1)]
            else:
                parts = author.split()
                surname, given = (parts[-1], " ".join(parts[:-1])) if parts else ("", "")
            initials = " ".join(f"{part[0]}." for part in given.split() if part)
            authors.append(f"{surname}, {initials}".strip(", "))
        author_text = ", ".join(authors[:19])
        if len(authors) > 19:
            author_text += ", ..."
        pieces = []
        if author_text:
            pieces.append(author_text)
        if entry.year is not None:
            pieces.append(f"({entry.year})")
        pieces.append(entry.title.rstrip(".") + ".")
        venue = entry.venue
        if venue:
            venue_text = venue
            if entry.volume:
                venue_text += f", {entry.volume}"
                if entry.number:
                    venue_text += f"({entry.number})"
            if entry.pages:
                venue_text += f", {entry.pages}"
            pieces.append(venue_text + ".")
        if entry.doi:
            pieces.append(f"https://doi.org/{entry.doi}")
        elif entry.url:
            pieces.append(entry.url)
        return " ".join(pieces)
    parts = []
    if entry.authors:
        parts.append(", ".join(entry.authors) + ".")
    if entry.year is not None:
        parts.append(f"{entry.year}.")
    if entry.title:
        parts.append(entry.title.rstrip(".") + ".")
    venue = entry.venue
    if venue and entry.volume:
        venue += f", vol. {entry.volume}"
        if entry.number:
            venue += f", no. {entry.number}"
        if entry.pages:
            venue += f", pp. {entry.pages}"
    if venue:
        parts.append(venue + ".")
    if entry.doi:
        parts.append(f"https://doi.org/{entry.doi}.")
    elif entry.url:
        parts.append(entry.url + ".")
    return " ".join(parts)


def _escape_md_cell(text: str) -> str:
    return normalize_whitespace(text).replace("|", r"\|")


def _format_authors_short(authors: list[str]) -> str:
    if not authors:
        return "Unknown"
    if len(authors) <= 3:
        return ", ".join(authors)
    return f"{authors[0]} et al."


def _format_doi_or_url(entry: BibEntry) -> str:
    if entry.doi:
        return f"[doi:{entry.doi}](https://doi.org/{entry.doi})"
    if entry.arxiv_id:
        return f"[arXiv:{entry.arxiv_id}](https://arxiv.org/abs/{entry.arxiv_id})"
    if entry.url:
        return f"[Link]({entry.url})"
    return "-"


def _normalize_source_scope(raw: str | None) -> str:
    cleaned = normalize_whitespace(raw).strip("` ").lower()
    if cleaned in VALID_SOURCE_SCOPES:
        return cleaned
    return DEFAULT_SOURCE_SCOPE


def parse_existing_matrix_notes(matrix_path: Path) -> dict[str, tuple[str, str, str, str, str]]:
    """Read existing (Source Scope, Topic/Tag, Method, Limitations, Relevance) columns by cite_key."""
    if not matrix_path.exists():
        return {}
    notes: dict[str, tuple[str, str, str, str, str]] = {}
    has_rank_column = False
    for raw_line in matrix_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line[1:-1])]
        if any(
            "rank / quartile" in cell.lower() or "xếp hạng / quartile" in cell.lower()
            for cell in cells
        ):
            has_rank_column = True
            continue
        if len(cells) < 9:
            continue
        key_cell = cells[0].strip("` ")
        if not key_cell or key_cell.lower() == "cite key" or set(key_cell) <= {"-", ":"}:
            continue
        if has_rank_column and len(cells) >= 13:
            scope = _normalize_source_scope(cells[7])
            tag_val = _merge_tags(cells[8])
            notes[key_cell] = (scope, tag_val, cells[10], cells[11], cells[12])
        elif len(cells) >= 12:
            scope = _normalize_source_scope(cells[6])
            tag_val = _merge_tags(cells[7])
            notes[key_cell] = (scope, tag_val, cells[9], cells[10], cells[11])
        elif len(cells) == 11:
            scope = _normalize_source_scope(cells[6])
            notes[key_cell] = (scope, "", cells[8], cells[9], cells[10])
        elif len(cells) == 10:
            scope = _normalize_source_scope(cells[6])
            notes[key_cell] = (scope, "", cells[7], cells[8], cells[9])
        else:
            notes[key_cell] = (DEFAULT_SOURCE_SCOPE, "", cells[6], cells[7], cells[8])
    return notes


def detect_language(text: str | None) -> str:
    """Detect Vietnamese ('vi') vs English ('en') from prompt/query text (stdlib only)."""
    if not text:
        return "en"
    if VIETNAMESE_DIACRITIC_RE.search(text):
        return "vi"
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    if len(tokens & VIETNAMESE_HINT_WORDS) >= 2:
        return "vi"
    return "en"


def detect_matrix_language(matrix_path: Path) -> str | None:
    """Detect the language of an existing literature_matrix.md if present."""
    if not matrix_path.exists():
        return None
    head = matrix_path.read_text(encoding="utf-8")[:400]
    if "Ma trận Tổng quan Tài liệu" in head or "Phương pháp / Đóng góp" in head:
        return "vi"
    if "# Literature Matrix" in head or "Method/Contribution" in head:
        return "en"
    return None


def resolve_language(lang_arg: str, matrix_path: Path, query_texts: list[str]) -> str:
    """Resolve effective language ('vi' or 'en') from --lang, existing matrix, or queries."""
    normalized = (lang_arg or "auto").strip().lower()
    if normalized in {"vi", "en"}:
        return normalized
    existing_lang = detect_matrix_language(matrix_path)
    if existing_lang:
        return existing_lang
    combined = " ".join(q for q in query_texts if q)
    return detect_language(combined)


def render_literature_matrix(
    entries: list[BibEntry],
    existing_notes: dict[str, tuple[str, str, str, str, str]] | None = None,
    lang: str = "en",
    style: str = "ieee",
) -> str:
    """Render the 13-column Markdown literature matrix while preserving notes."""
    preserved = existing_notes or {}
    is_vi = lang == "vi"
    heading = "# Ma trận Tổng quan Tài liệu (Literature Matrix)" if is_vi else "# Literature Matrix"
    note_line = (
        (
            "> Được cập nhật tự động bởi `scripts/build_bib.py`. Giữ nguyên tiêu đề gốc, tác giả, venue, "
            "`cite_key` và `Source Scope` (`abstract-only` mặc định; `pdf-ready` sau khi tải PDF; "
            "`full-text` sau khi trích arXiv HTML5 hoặc kiểm tra PDF). Các cột phạm vi, tag và ghi chú "
            "được bảo toàn khi chạy cập nhật cộng dồn."
        )
        if is_vi
        else (
            "> Auto-maintained by `scripts/build_bib.py`. `Source Scope` defaults to `abstract-only` "
            "(`pdf-ready` after PDF download; `full-text` after arXiv HTML5 extraction or PDF inspection). "
            "`Source Scope`, `Topic/Tag`, and analytical columns (`Method/Contribution`, `Limitations`, "
            "`Relevance/Novelty Notes`) are preserved across incremental updates."
        )
    )
    header = MATRIX_HEADER_VI if is_vi else MATRIX_HEADER_EN
    header = header.replace("IEEE", style.upper())
    placeholder = DEFAULT_PLACEHOLDER_VI if is_vi else DEFAULT_PLACEHOLDER_EN

    lines = [
        heading,
        "",
        note_line,
        "",
        header,
        MATRIX_SEPARATOR,
    ]
    for entry in entries:
        prev = preserved.get(entry.cite_key)
        if prev is not None:
            prev_scope, prev_tag, method_col, limit_col, rel_col = prev
            scopes = (prev_scope, entry.source_scope)
            scope_val = (
                "full-text" if "full-text" in scopes
                else "pdf-ready" if "pdf-ready" in scopes
                else DEFAULT_SOURCE_SCOPE
            )
            tag_val = _merge_tags(prev_tag, entry.tag)
            # Translate untouched default placeholder smoothly when switching languages.
            if method_col in {DEFAULT_PLACEHOLDER_EN, DEFAULT_PLACEHOLDER_VI}:
                method_col = placeholder
            if limit_col in {DEFAULT_PLACEHOLDER_EN, DEFAULT_PLACEHOLDER_VI}:
                limit_col = placeholder
            if rel_col in {DEFAULT_PLACEHOLDER_EN, DEFAULT_PLACEHOLDER_VI}:
                rel_col = placeholder
        else:
            scope_val = _normalize_source_scope(entry.source_scope)
            tag_val = _merge_tags(entry.tag)
            method_col, limit_col, rel_col = placeholder, placeholder, placeholder
        if entry.arxiv_id and _is_generic_venue(entry.venue):
            rank_value = "None"
        elif entry.extra_fields.get("rank_quartile") in VALID_RANKS - {"None"}:
            rank_value = entry.extra_fields["rank_quartile"]
        else:
            rank_value = rank_venue(entry.venue)
        row = [
            f"`{entry.cite_key}`",
            _escape_md_cell(entry.title or "Untitled"),
            _escape_md_cell(_format_authors_short(entry.authors)),
            str(entry.year) if entry.year else "n.d.",
            _escape_md_cell(entry.venue or "-"),
            _escape_md_cell(rank_value),
            _format_doi_or_url(entry),
            f"`{scope_val}`",
            _escape_md_cell(tag_val) if tag_val else "-",
            _escape_md_cell(format_reference(entry, style)),
            method_col or placeholder,
            limit_col or placeholder,
            rel_col or placeholder,
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def load_papers_from_json(path: Path) -> list[BibEntry]:
    """Load PaperRecord dictionaries from a search_papers.py JSON output file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_papers = data.get("papers") if isinstance(data, dict) else data
    if not isinstance(raw_papers, list):
        return []

    entries: list[BibEntry] = []
    for item in raw_papers:
        if not isinstance(item, dict):
            continue
        raw_year = item.get("year")
        year = int(raw_year) if isinstance(raw_year, int) else None
        raw_authors = item.get("authors") or []
        authors = [normalize_whitespace(str(a)) for a in raw_authors if normalize_whitespace(str(a))]
        raw_citations = item.get("citation_count")
        citations = int(raw_citations) if isinstance(raw_citations, int) else None

        entries.append(
            BibEntry(
                entry_type=str(item.get("entry_type") or "misc").lower(),
                title=normalize_whitespace(str(item.get("title") or "")),
                authors=authors,
                year=year,
                venue=normalize_whitespace(str(item.get("venue") or "")),
                volume=normalize_whitespace(str(item.get("volume") or "")),
                number=normalize_whitespace(str(item.get("number") or "")),
                pages=normalize_whitespace(str(item.get("pages") or "")),
                month=normalize_whitespace(str(item.get("month") or "")),
                doi=normalize_doi(str(item.get("doi") or "")),
                arxiv_id=normalize_arxiv_id(str(item.get("arxiv_id") or "")),
                primary_category=normalize_whitespace(str(item.get("primary_category") or "")),
                url=sanitize_url_for_bib(str(item.get("url") or "")),
                abstract=normalize_whitespace(str(item.get("abstract") or "")),
                citation_count=citations,
                source=normalize_whitespace(str(item.get("source") or "")),
                source_scope=_normalize_source_scope(str(item.get("source_scope") or "")),
                tag=_merge_tags(str(item.get("tag") or "")),
                local_pdf=normalize_whitespace(str(item.get("local_pdf") or "")),
                extra_fields={
                    key: str(item.get(key) or "")
                    for key in ("rank_quartile", "issn")
                    if item.get(key)
                },
            )
        )
    return entries


def load_query_hint_from_json(path: Path) -> str:
    """Extract metadata.query from a search_papers.py JSON file for auto language detection."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return ""
    if isinstance(data, dict) and isinstance(data.get("metadata"), dict):
        return str(data["metadata"].get("query") or "")
    return ""


def collect_input_files(inputs: list[str], out_dir: Path) -> list[Path]:
    """Resolve input JSON file(s) or directories (defaults to <out-dir>/.cache/search_results.json)."""
    if not inputs:
        cache_default = out_dir / CACHE_SUBDIR / "search_results.json"
        if cache_default.exists():
            return [cache_default]
        legacy_default = out_dir / "search_results.json"
        return [legacy_default] if legacy_default.exists() else []

    resolved: list[Path] = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            resolved.extend(sorted(p.glob("*.json")))
        elif p.exists():
            resolved.append(p)
        else:
            raise FileNotFoundError(f"Input file not found: {p}")
    return resolved


def extract_draft_citations(draft_text: str) -> list[str]:
    """Extract unique citation keys referenced in a LaTeX or Markdown draft."""
    found: list[str] = []
    seen: set[str] = set()

    for match in LATEX_CITE_RE.finditer(draft_text):
        for part in match.group(1).split(","):
            key = part.strip()
            if key and key not in seen:
                seen.add(key)
                found.append(key)

    for block in PANDOC_CITE_BLOCK_RE.finditer(draft_text):
        for key_match in PANDOC_KEY_RE.finditer(block.group(1)):
            key = key_match.group(1).strip()
            if key and key not in seen:
                seen.add(key)
                found.append(key)

    return found


def prune_bib(draft_path: Path, bib_path: Path, output_path: Path) -> list[BibEntry]:
    """Write only bibliography entries cited by a draft to output_path."""
    if not draft_path.exists():
        raise FileNotFoundError(f"Draft file not found: {draft_path}")
    if not bib_path.exists():
        raise FileNotFoundError(f"BibTeX file not found: {bib_path}")
    cited = set(extract_draft_citations(draft_path.read_text(encoding="utf-8")))
    entries = [
        entry for entry in parse_bibtex_text(bib_path.read_text(encoding="utf-8"))
        if entry.cite_key in cited
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_bibtex(entries), encoding="utf-8", newline="\n")
    return entries


def verify_draft_citations(draft_path: Path, bib_path: Path) -> tuple[list[str], list[str]]:
    """Compare citations in draft_path against cite_keys in bib_path."""
    if not draft_path.exists():
        raise FileNotFoundError(f"Draft file not found: {draft_path}")
    if not bib_path.exists():
        raise FileNotFoundError(f"BibTeX file not found: {bib_path}")

    bib_entries = parse_bibtex_text(bib_path.read_text(encoding="utf-8"))
    valid_keys = {e.cite_key for e in bib_entries if e.cite_key}
    cited_keys = extract_draft_citations(draft_path.read_text(encoding="utf-8"))

    verified = [k for k in cited_keys if k in valid_keys]
    missing = [k for k in cited_keys if k not in valid_keys]
    return verified, missing


def audit_draft_citations(
    draft_path: Path,
    bib_path: Path,
    matrix_path: Path | None = None,
) -> dict[str, list[str]]:
    """Verify draft citations and surface abstract-only and unused-entry warnings."""
    verified, missing = verify_draft_citations(draft_path, bib_path)
    bib_entries = parse_bibtex_text(bib_path.read_text(encoding="utf-8"))
    cited_set = set(verified)
    unused_bib_keys = [e.cite_key for e in bib_entries if e.cite_key and e.cite_key not in cited_set]

    abstract_only_cited: list[str] = []
    pdf_ready_cited: list[str] = []
    if matrix_path is not None and matrix_path.exists():
        matrix_notes = parse_existing_matrix_notes(matrix_path)
        for key in verified:
            row = matrix_notes.get(key)
            if row is not None and row[0] == "abstract-only":
                abstract_only_cited.append(key)
            elif row is not None and row[0] == "pdf-ready":
                pdf_ready_cited.append(key)

    return {
        "verified": verified,
        "missing": missing,
        "abstract_only_cited": abstract_only_cited,
        "pdf_ready_cited": pdf_ready_cited,
        "unused_bib_keys": unused_bib_keys,
    }


def probe_http_link(url: str, timeout: int = 10) -> tuple[bool, int | None, str]:
    """Perform a fast HTTP HEAD check (with 1-byte GET fallback on HTTP 405)."""
    headers = {"User-Agent": _build_user_agent()}
    req = urllib.request.Request(url, headers=headers, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code = getattr(resp, "status", 200)
            return (200 <= code < 400, code, "OK")
    except urllib.error.HTTPError as exc:
        if exc.code == 405:
            get_headers = {**headers, "Range": "bytes=0-0"}
            get_req = urllib.request.Request(url, headers=get_headers, method="GET")
            try:
                with urllib.request.urlopen(get_req, timeout=timeout) as resp:
                    code = getattr(resp, "status", 200)
                    return (200 <= code < 400, code, "OK (GET fallback)")
            except urllib.error.HTTPError as get_exc:
                return (False, get_exc.code, f"HTTP {get_exc.code}: {get_exc.reason}")
            except (urllib.error.URLError, TimeoutError, OSError) as get_exc:
                return (False, None, str(get_exc))
        return (False, exc.code, f"HTTP {exc.code}: {exc.reason}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return (False, None, str(exc))


def check_bib_links(
    bib_path: Path,
    timeout: int = 10,
    probe_fn: Callable[[str, int], tuple[bool, int | None, str]] | None = None,
) -> dict[str, Any]:
    """Validate DOI/URL reachability for every entry in references.bib."""
    probe = probe_fn or probe_http_link
    if not bib_path.exists():
        raise FileNotFoundError(f"BibTeX file not found: {bib_path}")

    entries = parse_bibtex_text(bib_path.read_text(encoding="utf-8"))
    ok_items: list[dict[str, Any]] = []
    broken_items: list[dict[str, Any]] = []
    missing_items: list[dict[str, Any]] = []

    for entry in entries:
        target_url = ""
        if entry.doi:
            target_url = f"https://doi.org/{entry.doi}"
        elif entry.url:
            target_url = entry.url
        elif entry.arxiv_id:
            target_url = f"https://arxiv.org/abs/{entry.arxiv_id}"

        if not target_url:
            missing_items.append({"cite_key": entry.cite_key, "title": entry.title})
            continue

        is_ok, status_code, detail = probe(target_url, timeout)
        record = {
            "cite_key": entry.cite_key,
            "url": target_url,
            "status_code": status_code,
            "detail": detail,
        }
        if is_ok:
            ok_items.append(record)
        else:
            broken_items.append(record)

    return {
        "total": len(entries),
        "ok": ok_items,
        "broken": broken_items,
        "missing": missing_items,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build/merge references.bib and literature_matrix.md in paper-research/, "
            "export Zotero RIS, check DOI/URL links, or verify draft citations."
        )
    )
    parser.add_argument(
        "--input",
        nargs="*",
        default=[],
        help=(
            "Input JSON file(s) or directory from search_papers.py "
            "(default: <out-dir>/.cache/search_results.json)."
        ),
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help="Target paper-research directory (default: paper-research).",
    )
    parser.add_argument(
        "--bib-file",
        default="references.bib",
        help="BibTeX filename inside --out-dir (default: references.bib).",
    )
    parser.add_argument(
        "--matrix-file",
        default="literature_matrix.md",
        help="Literature matrix filename inside --out-dir (default: literature_matrix.md).",
    )
    parser.add_argument(
        "--ris-file",
        default="papers.ris",
        help="RIS filename inside --out-dir when --export-ris is set (default: papers.ris).",
    )
    parser.add_argument(
        "--export-ris",
        action="store_true",
        help="Export Zotero-compatible RIS file (<out-dir>/papers.ris).",
    )
    parser.add_argument(
        "--check-links",
        action="store_true",
        help="Run HTTP HEAD link checks on every DOI/URL in <out-dir>/references.bib.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=10,
        help="HTTP timeout in seconds for --check-links (default: 10).",
    )
    parser.add_argument(
        "--lang",
        choices=VALID_LANGS,
        default="auto",
        help=(
            "Output language for literature_matrix.md headers/notes: "
            "'vi', 'en', or 'auto' (default: auto; references.bib and papers.ris stay canonical)."
        ),
    )
    parser.add_argument(
        "--verify-draft",
        default=None,
        help="Verify that all LaTeX/Markdown citations in the given draft file exist in references.bib.",
    )
    parser.add_argument(
        "--prune-bib",
        default=None,
        metavar="DRAFT",
        help="Export cited entries only to <out-dir>/references_submission.bib.",
    )
    parser.add_argument(
        "--style",
        choices=("ieee", "apa", "acm"),
        default="ieee",
        help="Reference style for literature_matrix.md and console citation output (default: ieee).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    bib_path = out_dir / args.bib_file
    matrix_path = out_dir / args.matrix_file
    ris_path = out_dir / args.ris_file

    if args.prune_bib:
        try:
            selected = prune_bib(
                Path(args.prune_bib),
                bib_path,
                out_dir / "references_submission.bib",
            )
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        print(f"Exported {len(selected)} cited reference(s) -> {out_dir / 'references_submission.bib'}")
        return 0

    if args.verify_draft:
        try:
            audit = audit_draft_citations(Path(args.verify_draft), bib_path, matrix_path=matrix_path)
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

        verified = audit["verified"]
        missing = audit["missing"]
        abstract_only = audit["abstract_only_cited"]
        pdf_ready = audit["pdf_ready_cited"]
        unused = audit["unused_bib_keys"]
        total = len(verified) + len(missing)

        print(f"Citation Verification for {args.verify_draft} against {bib_path}:")
        print(f"  - Total unique keys cited: {total}")
        print(f"  - Verified in references.bib: {len(verified)}")
        print(f"  - Missing / unverified: {len(missing)}")
        if missing:
            print("  - Missing keys: " + ", ".join(missing))
        if abstract_only:
            print(
                f"  - [WARNING] Cited abstract-only papers ({len(abstract_only)}) "
                "— verify no experimental numbers were extrapolated: "
                + ", ".join(abstract_only)
            )
        if pdf_ready:
            print(
                f"  - [WARNING] PDF-ready papers not confirmed read ({len(pdf_ready)}): "
                + ", ".join(pdf_ready)
            )
        if unused:
            print(f"  - [INFO] Unused entries in references.bib ({len(unused)}): " + ", ".join(unused))
        if missing:
            return 1
        print("Status: PASS (all citations verified)")
        return 0

    if args.check_links:
        try:
            report = check_bib_links(bib_path, timeout=max(args.timeout, 1))
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

        print(f"Link Check for {bib_path}:")
        print(f"  - Total entries: {report['total']}")
        print(f"  - OK links: {len(report['ok'])}")
        print(f"  - Broken links: {len(report['broken'])}")
        print(f"  - Missing both DOI and URL: {len(report['missing'])}")
        for item in report["broken"]:
            print(f"    [BROKEN] {item['cite_key']} -> {item['url']} ({item['detail']})")
        for item in report["missing"]:
            print(f"    [MISSING] {item['cite_key']} ({item['title'] or 'Untitled'})")
        has_issues = bool(report["broken"] or report["missing"])
        print("Status: FAIL" if has_issues else "Status: PASS (all links reachable)")
        return 1 if has_issues else 0

    try:
        input_files = collect_input_files(args.input, out_dir)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    existing_entries: list[BibEntry] = []
    if bib_path.exists():
        existing_entries = parse_bibtex_text(bib_path.read_text(encoding="utf-8"))

    # Allow standalone `--export-ris` directly from an existing references.bib.
    if not input_files:
        if args.export_ris and existing_entries:
            out_dir.mkdir(parents=True, exist_ok=True)
            ris_path.write_text(render_ris(existing_entries), encoding="utf-8", newline="\n")
            print(f"Exported {len(existing_entries)} RIS record(s) -> {ris_path}")
            return 0
        print(
            f"Error: No input JSON files found (expected {out_dir / CACHE_SUBDIR / 'search_results.json'} or pass --input).",
            file=sys.stderr,
        )
        return 2

    incoming_entries: list[BibEntry] = []
    query_hints: list[str] = []
    for json_path in input_files:
        incoming_entries.extend(load_papers_from_json(json_path))
        query_hints.append(load_query_hint_from_json(json_path))

    upgraded_log: list[str] = []
    merged_entries, added_count, dup_count = deduplicate_and_merge(
        existing_entries=existing_entries,
        new_entries=incoming_entries,
        upgraded_log=upgraded_log,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    for entry in merged_entries:
        stored_rank = entry.extra_fields.get("rank_quartile", "")
        if stored_rank not in VALID_RANKS - {"None"}:
            entry.extra_fields["rank_quartile"] = rank_venue(
                entry.venue,
                entry.extra_fields.get("issn", ""),
                cache_dir=out_dir / CACHE_SUBDIR,
            )
    existing_notes = parse_existing_matrix_notes(matrix_path)
    effective_lang = resolve_language(args.lang, matrix_path, query_hints)

    bib_path.write_text(render_bibtex(merged_entries), encoding="utf-8", newline="\n")
    matrix_path.write_text(
        render_literature_matrix(
            merged_entries, existing_notes=existing_notes, lang=effective_lang, style=args.style
        ),
        encoding="utf-8",
        newline="\n",
    )

    print(f"Processed {len(incoming_entries)} input record(s) from {len(input_files)} file(s).")
    print(f"  - Added new entries: {added_count}")
    print(f"  - Merged duplicates: {dup_count}")
    print(f"  - Total unique entries: {len(merged_entries)}")
    print(f"  - Matrix language: {effective_lang}")
    for upg_msg in upgraded_log:
        print(f"  {upg_msg}")
    print(f"Updated: {bib_path}")
    print(f"Updated: {matrix_path}")
    for entry in merged_entries:
        print(format_reference(entry, args.style))

    if args.export_ris:
        ris_path.write_text(render_ris(merged_entries), encoding="utf-8", newline="\n")
        print(f"Exported RIS: {ris_path}")

    pdf_ready = [e.cite_key for e in merged_entries if e.local_pdf and e.source_scope != "full-text"]
    if pdf_ready:
        print(
            "PDFs downloaded (read full text before upgrading Source Scope to 'full-text'): "
            + ", ".join(pdf_ready)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
