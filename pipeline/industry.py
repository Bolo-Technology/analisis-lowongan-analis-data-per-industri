"""Penugasan industri pada level perusahaan (bukan per posting).

`dim_company.industry_id` hanya menyimpan satu industri per perusahaan, jadi
skor dari semua posting perusahaan dijumlahkan lalu dinilai dengan ambang
yang sama seperti `industry_rules.classify`. Override manual menang atas
semua lapisan lain.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from mapping.industry_rules import (
    LEAD_CHARS,
    MAX_HITS_PER_TERM,
    MIN_MARGIN_RATIO,
    MIN_SCORE,
    OTHER,
    IndustryAssignment,
    _count,
    _name_rule,
    company_key,
    is_staffing,
    normalize_text,
)


@dataclass
class CompanyIndustry:
    company_key: str
    company_name: str
    industry: str
    source: str
    confidence: float
    score: float
    runner_up: str | None
    n_postings: int
    industry_raw: str | None


def _score_text(text: str) -> dict[str, float]:
    """Skor kata kunci untuk satu teks (dipakai saat agregasi perusahaan)."""
    from mapping.industry_rules import RULES

    body = normalize_text(text)
    lead, rest = body[:LEAD_CHARS], body[LEAD_CHARS:]
    scores: dict[str, float] = {}
    for rule in RULES:
        score = 0.0
        for term in rule.lead:
            score += min(_count(term, lead), MAX_HITS_PER_TERM) * 2
        for term in rule.body:
            score += min(_count(term, rest), MAX_HITS_PER_TERM) * 1
        if score:
            scores[rule.industry] = scores.get(rule.industry, 0.0) + score
    return scores


def assign_industries(
    records: list[dict],
    overrides: dict[str, tuple[str, str]] | None = None,
) -> dict[str, CompanyIndustry]:
    """Kembalikan {company_key: CompanyIndustry}."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        groups[record.get("company_key") or company_key(record.get("company_name_raw"))].append(record)

    result: dict[str, CompanyIndustry] = {}
    for key, rows in groups.items():
        name = rows[0].get("company_name_raw") or ""
        industry_raw = next((r.get("portal_industry_raw") for r in rows if r.get("portal_industry_raw")), None)

        if overrides and key in overrides:
            industry, _note = overrides[key]
            result[key] = CompanyIndustry(key, name, industry, "override", 1.0, float("inf"), None, len(rows), industry_raw)
            continue

        named = _name_rule(name)
        if named:
            result[key] = CompanyIndustry(key, name, named, "company_name", 0.9, float("inf"), None, len(rows), industry_raw)
            continue

        totals: dict[str, float] = {}
        for record in rows:
            for industry, score in _score_text(record.get("description_text") or "").items():
                totals[industry] = totals.get(industry, 0.0) + score
        # Nama perusahaan juga berkontribusi (bobot sama seperti aturan).
        name_scores = _score_text(name)
        for industry, score in name_scores.items():
            totals[industry] = totals.get(industry, 0.0) + score * 2.5

        if not totals:
            result[key] = CompanyIndustry(key, name, OTHER, "unknown", 0.0, 0.0, None, len(rows), industry_raw)
            continue

        ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        top, top_score = ranked[0]
        second, second_score = ranked[1] if len(ranked) > 1 else (None, 0.0)
        margin = (top_score - second_score) / top_score if top_score else 0.0
        if top_score < MIN_SCORE or margin < MIN_MARGIN_RATIO:
            result[key] = CompanyIndustry(key, name, OTHER, "unknown", 0.0, round(top_score, 2), second, len(rows), industry_raw)
            continue

        strength = min(top_score / 12.0, 1.0)
        confidence = round(0.5 * strength + 0.5 * margin, 2)
        source = "rule:staffing" if is_staffing(name) and top == "Consulting & Professional Services" else "rule"
        result[key] = CompanyIndustry(key, name, top, source, confidence, round(top_score, 2), second, len(rows), industry_raw)

    return result