"""Filter peran sesuai cakupan PRD §3.2.

In scope: Data Analyst (fokus utama) + peran data yang berdekatan sebagai
pembanding. Pencocokan memakai frasa (bukan token tunggal) agar tidak salah
menangkap judul seperti "Sales Analyst" atau "Financial Analyst".
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class RoleMatch:
    role_family: str
    matched_keyword: str


@dataclass(frozen=True)
class RoleRule:
    role_family: str
    keywords: tuple[str, ...]


# Urutan penting: aturan yang lebih spesifik diperiksa lebih dulu.
ROLE_RULES: tuple[RoleRule, ...] = (
    RoleRule(
        "Analytics Engineer",
        ("analytics engineer", "analytics engineering"),
    ),
    RoleRule(
        "Business Intelligence Analyst",
        (
            "business intelligence analyst",
            "business intelligence developer",
            "bi analyst",
            "bi developer",
            "power bi analyst",
            "power bi developer",
        ),
    ),
    RoleRule(
        "Data Scientist",
        (
            "data scientist",
            "machine learning scientist",
            "applied scientist",
        ),
    ),
    RoleRule(
        "Data Engineer",
        (
            "data engineer",
            "data platform engineer",
            "big data engineer",
            "etl developer",
            "analytics infrastructure engineer",
        ),
    ),
    RoleRule(
        "Data Analyst",
        (
            "data analyst",
            "data analytics",
            "analytics analyst",
            "data analysis",
            "datenanalyst",
            "datenanalytiker",
            "analis data",
            "analista de datos",
            "analyste de donnees",
        ),
    ),
    RoleRule(
        "Business Analyst",
        (
            "business analyst",
            "business systems analyst",
            "functional analyst",
        ),
    ),
)

_PUNCT_RE = re.compile(r"[^a-z0-9+#.]+")


def normalize_title(title: str) -> str:
    """Huruf kecil, tanpa aksen, tanda baca diseragamkan menjadi spasi."""
    if not title:
        return ""
    decomposed = unicodedata.normalize("NFKD", title)
    ascii_title = decomposed.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_title.lower()
    cleaned = _PUNCT_RE.sub(" ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def match_role(title: str) -> RoleMatch | None:
    """Kembalikan keluarga peran pertama yang cocok, atau None jika di luar cakupan."""
    normalized = normalize_title(title)
    if not normalized:
        return None
    padded = f" {normalized} "
    for rule in ROLE_RULES:
        for keyword in rule.keywords:
            if f" {keyword} " in padded:
                return RoleMatch(role_family=rule.role_family, matched_keyword=keyword)
    return None
