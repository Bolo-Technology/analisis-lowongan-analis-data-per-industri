"""Deduplikasi lintas portal (PRD §4.2, CL-005, D-004/D-020).

Strategi:
1. Kunci eksak: company_normalized + title_normalized (D-020). Ini batas
   bawah — menangkap duplikat identik.
2. Fuzzy: kemiripan `token_sort_ratio` untuk nama perusahaan dan judul,
   digabung 40/60. Hanya pasangan dengan selisih `posted_date` <= 14 hari
   yang dipertimbangkan.
3. Penjaga (guard) untuk menekan false positive:
   - level senioritas (portal) yang diketahui berbeda -> bukan duplikat,
   - kata level pada judul (Senior vs Lead vs Staff ...) berbeda -> bukan
     duplikat,
   - nomor requisition (mis. RQ08091, JR-226353) berbeda -> bukan duplikat.
4. Union-Find membentuk grup; anggota selain perwakilan ditandai
   `is_duplicate = True` (baris TIDAK dihapus — raw data immutable).
5. Sensitivitas ambang 85/90/95 dilaporkan untuk audit.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

import numpy as np
from rapidfuzz import fuzz, process

DEFAULT_THRESHOLD = 90
REVIEW_BAND = (80, 90)
WINDOW_DAYS = 14
COMPANY_WEIGHT = 0.4
TITLE_WEIGHT = 0.6

REQ_ID_RE = re.compile(r"\b[a-z]{2,5}[-_ ]?\d{3,}\b", re.IGNORECASE)

LEVELS = {
    "intern", "junior", "entry", "graduate", "trainee", "mid", "senior",
    "lead", "staff", "principal", "head", "director", "manager", "vp",
    "chief", "expert",
}


@dataclass
class DedupPair:
    left: str
    right: str
    score: float
    company_score: float
    title_score: float
    day_gap: int
    kind: str  # exact | fuzzy


@dataclass
class DedupResult:
    pairs: list[DedupPair] = field(default_factory=list)
    groups: dict[str, list[str]] = field(default_factory=dict)
    representative: dict[str, str] = field(default_factory=dict)
    is_duplicate: dict[str, bool] = field(default_factory=dict)
    guarded: int = 0

    @property
    def duplicate_count(self) -> int:
        return sum(1 for flag in self.is_duplicate.values() if flag)


class _UnionFind:
    def __init__(self, items: list[str]) -> None:
        self.parent = {item: item for item in items}

    def find(self, item: str) -> str:
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _title_key(record: dict) -> str:
    return str(record.get("title_normalized") or record.get("title_raw") or "").lower().strip()


def _company_key(record: dict) -> str:
    return str(record.get("company_key") or record.get("company_name_normalized") or "").lower().strip()


LEGAL_SUFFIXES = {
    "inc", "incorporated", "llc", "ltd", "limited", "corp", "corporation",
    "co", "company", "gmbh", "sa", "sas", "sarl", "bv", "nv", "plc", "ag",
    "spa", "srl", "pty", "pvt", "private", "group", "holdings", "international",
}


def _company_block_key(record: dict) -> str:
    """Prefiks kunci perusahaan yang hanya dipakai untuk blocking.

    Prefiks 8 karakter menangkap varian seperti "Artefact" vs
    "Artefactjobs" dan "People Profilers" vs "People Profilers Vietnam"
    tanpa membandingkan semua pasangan di dataset.
    """
    key = _company_key(record)
    tokens = [token for token in key.split() if token not in LEGAL_SUFFIXES]
    key = " ".join(tokens) or key
    return key[:8]


def _date(record: dict) -> date | None:
    value = record.get("posted_date_parsed") or record.get("posted_date")
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _req_ids(record: dict) -> set[str]:
    return {m.group(0).lower() for m in REQ_ID_RE.finditer(str(record.get("title_raw") or ""))}


def _levels(record: dict) -> set[str]:
    tokens = re.split(r"[^a-z]+", str(record.get("title_raw") or "").lower())
    return {token for token in tokens if token in LEVELS}


def _in_conflict(a: dict, b: dict) -> bool:
    """True bila ada bukti kuat bahwa keduanya lowongan berbeda."""
    sen_a, sen_b = a.get("seniority", "Unknown"), b.get("seniority", "Unknown")
    if sen_a != "Unknown" and sen_b != "Unknown" and sen_a != sen_b:
        return True
    lev_a, lev_b = _levels(a), _levels(b)
    if lev_a and lev_b and lev_a.isdisjoint(lev_b):
        return True
    req_a, req_b = _req_ids(a), _req_ids(b)
    if req_a and req_b and req_a.isdisjoint(req_b):
        return True
    return False


def find_duplicates(
    records: list[dict],
    threshold: int = DEFAULT_THRESHOLD,
    window_days: int = WINDOW_DAYS,
    block_by_company: bool = False,
) -> DedupResult:
    """Kembalikan pasangan, grup, dan penanda duplikat.

    `block_by_company=True` hanya membandingkan pasangan fuzzy di dalam blok
    perusahaan yang sama (setelah suffix legal dibuang). Ini menjaga biaya
    O(n^2) tetap terkendali untuk snapshot besar; duplikat lintas nama
    perusahaan yang sangat berbeda tidak akan tertangkap.
    """
    ids = [str(r["record_id"]) for r in records]
    companies = [_company_key(r) for r in records]
    titles = [_title_key(r) for r in records]
    dates = [_date(r) for r in records]

    result = DedupResult()
    uf = _UnionFind(ids)

    # --- kunci eksak (D-020: company + title) ------------------------------
    exact: dict[tuple[str, str], list[str]] = {}
    for rid, company, title in zip(ids, companies, titles):
        exact.setdefault((company, title), []).append(rid)
    exact_pairs: set[frozenset[str]] = set()
    index_of = {rid: i for i, rid in enumerate(ids)}
    for members in exact.values():
        if len(members) < 2:
            continue
        for other in members[1:]:
            d1 = dates[index_of[members[0]]]
            d2 = dates[index_of[other]]
            if d1 is None or d2 is None:
                gap = 0
            else:
                gap = abs((d1 - d2).days)
            if gap > window_days:
                continue
            result.pairs.append(
                DedupPair(members[0], other, 100.0, 100.0, 100.0, gap, "exact")
            )
            exact_pairs.add(frozenset((members[0], other)))
            uf.union(members[0], other)

    # --- fuzzy -------------------------------------------------------------
    if len(ids) > 1:
        def consider(i: int, j: int, company_score: float, title_score: float) -> None:
            if dates[i] and dates[j] and abs((dates[i] - dates[j]).days) > window_days:
                return
            if _in_conflict(records[i], records[j]):
                result.guarded += 1
                return
            score = COMPANY_WEIGHT * company_score + TITLE_WEIGHT * title_score
            if score < threshold:
                return
            if frozenset((ids[i], ids[j])) in exact_pairs:
                return
            day_gap = abs((dates[i] - dates[j]).days) if dates[i] and dates[j] else 0
            result.pairs.append(
                DedupPair(ids[i], ids[j], round(score, 1), company_score, title_score, day_gap, "fuzzy")
            )
            uf.union(ids[i], ids[j])

        if block_by_company:
            blocks: dict[str, list[int]] = defaultdict(list)
            for i, record in enumerate(records):
                blocks[_company_block_key(record)].append(i)
            for indices in blocks.values():
                if len(indices) < 2:
                    continue
                block_companies = [companies[i] for i in indices]
                block_titles = [titles[i] for i in indices]
                company_matrix = process.cdist(
                    block_companies, block_companies, scorer=fuzz.token_sort_ratio, workers=-1
                )
                title_matrix = process.cdist(
                    block_titles, block_titles, scorer=fuzz.token_sort_ratio, workers=-1
                )
                for a in range(len(indices)):
                    for b in range(a + 1, len(indices)):
                        consider(
                            indices[a],
                            indices[b],
                            float(company_matrix[a, b]),
                            float(title_matrix[a, b]),
                        )
        else:
            company_matrix = process.cdist(
                companies, companies, scorer=fuzz.token_sort_ratio, workers=-1
            )
            title_matrix = process.cdist(
                titles, titles, scorer=fuzz.token_sort_ratio, workers=-1
            )
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    consider(i, j, float(company_matrix[i, j]), float(title_matrix[i, j]))

    # --- grup & perwakilan -------------------------------------------------
    grouped: dict[str, list[str]] = {}
    for rid in ids:
        grouped.setdefault(uf.find(rid), []).append(rid)

    by_id = {str(r["record_id"]): r for r in records}
    for members in grouped.values():
        if len(members) < 2:
            continue

        def sort_key(rid: str):
            record = by_id[rid]
            posted = _date(record) or date.max
            has_salary = 0 if record.get("salary_min") else 1
            return (posted, has_salary, rid)

        ordered = sorted(members, key=sort_key)
        rep = ordered[0]
        result.groups[rep] = ordered
        result.representative[rep] = rep
        for rid in members:
            if rid != rep:
                result.is_duplicate[rid] = True

    return result


def sensitivity(
    records: list[dict],
    thresholds: tuple[int, ...] = (85, 90, 95),
    window_days: int = WINDOW_DAYS,
    block_by_company: bool = False,
) -> dict[int, dict[str, int]]:
    """Hitung jumlah duplikat pada beberapa ambang (T3.3)."""
    output: dict[int, dict[str, int]] = {}
    for threshold in thresholds:
        res = find_duplicates(
            records,
            threshold=threshold,
            window_days=window_days,
            block_by_company=block_by_company,
        )
        output[threshold] = {
            "pairs": len(res.pairs),
            "duplicate_rows": res.duplicate_count,
            "groups": sum(1 for g in res.groups.values() if len(g) > 1),
        }
    return output


def review_pairs(result: DedupResult, low: int = 80, high: int = 90) -> list[DedupPair]:
    """Pasangan di zona abu-abu yang wajib divalidasi manual."""
    return [p for p in result.pairs if low <= p.score < high]


def as_numpy_scores(result: DedupResult) -> np.ndarray:  # pragma: no cover - helper
    return np.array([p.score for p in result.pairs])