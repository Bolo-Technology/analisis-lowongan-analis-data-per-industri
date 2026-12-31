"""Pemetaan industri berbasis aturan (lapis 2–3, PRD §4.1 / CL-004).

Urutan prioritas:
1. Override manual (`mapping/company_overrides.csv`) — paling dipercaya.
2. Aturan nama perusahaan yang presisi tinggi (mis. "Bank", "Medical Center",
   "Recruitment") — diperiksa berurutan, kecocokan pertama menang.
3. Skor kata kunci pada 800 karakter pertama deskripsi (perkenalan perusahaan)
   dan sisa deskripsi dengan bobot lebih rendah.
4. `Other / Unknown` bila bukti tidak cukup.

Catatan desain:
- Teks dinormalisasi: tag HTML dibuang, aksen diseragamkan, jadi huruf kecil.
- Pencocokan memakai *stem* + akhiran umum (bank → banking, entertain →
  entertainment, consult → consulting) agar tidak perlu daftar varian manual.
- Konservatif: lebih baik `Unknown` daripada salah industri. Setiap hasil
  menyimpan `source` dan `confidence` agar dapat diaudit.
"""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass

OTHER = "Other / Unknown"

# Bobot per zona kemunculan.
NAME_WEIGHT = 5
LEAD_WEIGHT = 2
BODY_WEIGHT = 1
LEAD_CHARS = 800
MAX_HITS_PER_TERM = 3

# Ambang penerimaan.
MIN_SCORE = 3.0
MIN_MARGIN_RATIO = 0.25

# Akhiran infleksi yang lazim dipakai dalam teks iklan lowongan.
_SUFFIX = (
    "s|es|ed|d|ing|er|ers|ion|ions|ial|ment|ments|al|ous|ive|ity|ities|"
    "ied|ying|ance|ence|ant|ants|ary|ories|ory|y"
)

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class IndustryRule:
    industry: str
    name: tuple[str, ...] = ()
    lead: tuple[str, ...] = ()
    body: tuple[str, ...] = ()


@dataclass(frozen=True)
class IndustryAssignment:
    industry: str
    source: str  # override | company_name | rule | rule:staffing | unknown
    confidence: float
    score: float
    runner_up: str | None = None


# ---------------------------------------------------------------------------
# Aturan nama perusahaan (presisi tinggi, berurutan)
# ---------------------------------------------------------------------------

NAME_RULES: tuple[tuple[str, str], ...] = (
    (
        r"health|hospital|clinic|pharma|biotech|therapeut|genom|diagnost|"
        r"dental|veterinar|medic|healthcare|life scien",
        "Healthcare & Pharma",
    ),
    (
        r"\bbank|banking|financ|fintech|insur|capital\b|invest|asset manage|"
        r"wealth|broker|payment|lending|mortgage|credit union|neobank|"
        r"\btax\b|audit|equity|securit",
        "Finance & Banking",
    ),
    (
        r"retail|supermarket|grocery|marketplace|e-?commerce|fashion|apparel|"
        r"beauty\b|furniture|merchan",
        "E-commerce & Retail",
    ),
    (
        r"food|beverage|restaurant|coffee|brew|nutrition|snack|kitchen|"
        r"\bfarm\b|fmcg|consumer goods",
        "FMCG & F&B",
    ),
    (
        r"telecom|wireless|broadband|fiber|mobile network|\bisp\b|\b5g\b",
        "Telecommunications",
    ),
    (
        r"consult|advisory|staffing|recruit|talent|appointments|outsourc|"
        r"partners\b|search\b|select\b|humani?tz|profil",
        "Consulting & Professional Services",
    ),
    (
        r"manufactur|industrial|motor\b|automotive|aerospace|steel|chemical|"
        r"\bmachine\b|machinery|semiconductor|defen[cs]e|engineering|fabrik|fertig",
        "Manufacturing & Industrial",
    ),
    (
        r"logistic|transport|shipping|freight|delivery|fleet|cargo|express|"
        r"supply chain|courier|ful?fil",
        "Logistics & Transportation",
    ),
    (
        r"education|university|college|school|academy|learning|edtech|"
        r"universit|bildung",
        "Education",
    ),
    (
        r"government|ministry|municipal|council|federal|public sector|"
        r"defen[cs]e|behörd|verwaltung",
        "Government & Public Sector",
    ),
    (
        r"energy|\boil\b|\bgas\b|mining|solar|wind farm|wind energy|power generation|"
        r"utility|petroleum|nuclear|battery|metals|renewable|energie|bergbau",
        "Energy & Mining",
    ),
    (
        r"media|entertainment|content studio|film studio|game studio|\bfilm\b|music|"
        r"game|gaming|publish|"
        r"\bnews\b|sport|stream|broadcast|advertis",
        "Media & Entertainment",
    ),
)

_COMPILED_NAME_RULES = tuple(
    (re.compile(pattern), industry) for pattern, industry in NAME_RULES
)

# Kata kunci nama yang menandakan agensi perekrutan/staffing. Posting mereka
# dihitung sebagai Professional Services dan ditandai terpisah di dataset.
STAFFING_TERMS = (
    "staffing", "recruit", "talent", "appointments", "careers",
    "hiring", "placement", "personalberat", "personal",
)

# ---------------------------------------------------------------------------
# Kamus kata kunci (bentuk stem)
# ---------------------------------------------------------------------------

RULES: tuple[IndustryRule, ...] = (
    IndustryRule(
        industry="Technology",
        name=(
            "technolog", "software", "systems", "labs", "cloud",
            "cyber", "saas", "informatic", "computing", "data", "tech",
            "analytic", "insight", "informatique", "tecnologia", "oprogramowanie",
        ),
        lead=(
            "software company", "technology company", "tech company",
            "saas", "platform", "artificial intelligence", "machine learning",
            "cloud infrastructure", "cloud platform", "cybersecurity",
            "software development", "software engineering", "app development",
            "no-code", "\bapi\b", "developers", "engineering team",
            "data platform", "analytics platform", "it services",
            "it service", "product engineering", "custom software",
            "digital agency", "ai infrastructure", "gpu", "ai-powered",
            "ai platform", "technology platform", "software platform",
            "editeur de logiciels", "entreprise informatique",
            "societe de logiciels", "desenvolvimento de software",
            "softwarebedrijf", "produzione di software",
            "tworzenie oprogramowania",
        ),
        body=(
            "our platform", "our software", "our app", "saas", "api",
            "cloud", "machine learning", "artificial intelligence",
            "software", "engineering",
        ),
    ),
    IndustryRule(
        industry="Finance & Banking",
        name=(
            "bank", "financ", "capital", "invest", "insur", "credit",
            "fund", "asset", "wealth", "trading", "ledger", "tax", "audit",
            "pay", "fintech", "neobank", "equity", "securit", "broker",
            "banque", "assurance", "mutuelle", "banco", "seguros",
            "verzekering", "banca", "assicurazione", "krediet",
            "ubezpieczeni",
        ),
        lead=(
            "bank", "banking", "financial services", "financial institution",
            "fintech", "insurance", "insurtech", "payments", "lending",
            "mortgage", "investment", "asset management", "trading",
            "wealth management", "credit union", "accounting firm",
            "neobank", "financial technology", "brokerage", "capital market",
            "private equity", "venture capital", "financial group",
            "hedge fund", "asset manager", "proprietary trading",
            "market intelligence", "stablecoin", "digital asset", "crypto",
            "banco", "banca", "sparkasse", "volksbank", "versicherung",
            "finanz", "kyc", "aml", "credit risk",
            "banque", "bancaire", "assurance", "mutuelle", "investissement",
            "comptabilite", "fiscalite", "bourse", "seguros", "credito",
            "investimento", "contabilidade", "financeiro", "financiering",
            "belegging", "boekhouding", "assicurazione", "finanza",
            "contabilita", "kredyt", "ubezpieczenie",
        ),
        body=(
            "banking", "financial services", "insurance", "payments",
            "lending", "investment", "mortgage", "trading", "fintech",
            "balance sheet", "regulatory reporting", "hedge fund",
            "asset management", "underwriting", "claims",
        ),
    ),
    IndustryRule(
        industry="Healthcare & Pharma",
        name=(
            "health", "medical", "pharma", "biotech", "bio", "therapeutic",
            "clinic", "hospital", "dental", "genomic", "diagnos", "veterinar",
            "life science", "care", "sante", "hopital", "clinique",
            "pharmaceutique", "saude", "clinica", "farmaceutica",
            "ziekenhuis", "gezondheid", "ospedale", "szpital",
        ),
        lead=(
            "healthcare", "health care", "hospital", "clinic", "patient",
            "pharmaceutical", "biotech", "biotechnology", "therapies",
            "medical", "clinical", "diagnostics", "telehealth",
            "life sciences", "medicine", "drug discovery", "health system",
            "medical center", "medicare", "medicaid", "health plan",
            "payer", "provider", "klinik", "krankenhaus", "gesundheit",
            "salud", "hospital", "medical device", "nhs", "oncology",
            "genomic", "women's health", "womenas health",
            "sante", "soins de sante", "hopital", "clinique",
            "pharmaceutique", "laboratoire", "saude", "atendimento",
            "farmaceutica", "gezondheidszorg", "kliniek", "farmacie",
            "salute", "casa di cura", "zdrowie", "opieka zdrowotna",
        ),
        body=(
            "patients", "clinical", "healthcare", "pharmaceutical",
            "biotech", "therapies", "diagnostics", "medical",
            "hipaa", "claims",
        ),
    ),
    IndustryRule(
        industry="E-commerce & Retail",
        name=(
            "retail", "shop", "store", "market", "commerce", "fashion",
            "apparel", "beauty", "furniture", "grocery", "marketplace",
            "brand", "magasin", "boutique", "varejo", "loja", "winkel",
            "negozio", "sklep",
        ),
        lead=(
            "retailer", "retail", "e-commerce", "ecommerce", "marketplace",
            "online store", "shopper", "consumer brand", "apparel",
            "fashion", "grocery", "merchandise", "direct-to-consumer",
            "d2c", "brick and mortar", "point of sale", "checkout",
            "online retailer", "e-tailer", "omnichannel", "omni-channel",
            "refurbished", "store", "shop", "seller",
            "commerce de detail", "magasin", "boutique", "pret-a-porter",
            "cosmetique", "varejo", "varejista", "loja",
            "comercio varejista", "detailhandel", "winkel",
            "commercio al dettaglio", "negozio", "handel detaliczny",
            "sklep",
        ),
        body=(
            "retail", "e-commerce", "ecommerce", "marketplace", "shoppers",
            "merchandise", "apparel", "checkout",
        ),
    ),
    IndustryRule(
        industry="FMCG & F&B",
        name=(
            "food", "beverage", "kitchen", "coffee", "restaurant", "brew",
            "nutrition", "snack", "farm", "fmcg", "consumer goods",
            "alimentaire", "agroalimentaire", "alimentos", "bebidas",
            "voedingsmiddelen", "alimentare", "spozywcz",
        ),
        lead=(
            "food and beverage", "food & beverage", "restaurant", "coffee",
            "beverage", "fmcg", "consumer packaged goods", "meal",
            "kitchen", "nutrition", "food delivery", "grocery delivery",
            "food production", "brewery", "dairy", "agriculture",
            "agroalimentaire", "industrie alimentaire", "boisson",
            "restauration", "alimentos e bebidas", "restaurante",
            "nutricao", "voedingsmiddelen", "dranken", "ristorazione",
            "zywnosc", "napoje",
        ),
        body=(
            "food", "beverage", "restaurant", "coffee", "nutrition",
            "consumer packaged goods", "sku",
        ),
    ),
    IndustryRule(
        industry="Telecommunications",
        name=("telecom", "wireless", "broadband", "fiber", "mobile network",
              "network", "connect", "telecomunicacoes", "telecommunicatie",
              "telecomunicazioni", "telekomunikac"),
        lead=(
            "telecommunications", "telecom", "mobile network", "broadband",
            "wireless", "5g", "fiber", "internet service provider", "isp",
            "network operator", "carrier", "mobile operator",
            "festnetz", "mobilfunk", "operateur telecom", "reseau mobile",
            "fournisseur d'acces", "operadora de telecomunicacoes",
            "rede movel", "netwerkoperator", "operatore telefonico",
            "rete mobile", "operator telekomunikacyjny", "siec komorkowa",
        ),
        body=("telecom", "broadband", "wireless", "mobile network", "5g",
              "subscriber", "roaming"),
    ),
    IndustryRule(
        industry="Consulting & Professional Services",
        name=(
            "consult", "advisory", "staffing", "recruit", "talent",
            "appointments", "outsourc", "partners",
            "beratung", "unternehmensberat", "conseil", "consultoria",
            "advies", "consulenza", "doradztwo",
        ),
        lead=(
            "consulting", "consultancy", "advisory", "professional services",
            "staffing", "recruitment", "talent acquisition", "outsourcing",
            "client projects", "client project", "systems integrator",
            "managed services", "management consulting", "for our client",
            "our clients", "customer projects", "digital services",
            "service provider", "engineering services", "it consulting",
            "business consulting", "unternehmensberatung", "beratung",
            "personalberatung", "consultoría", "bpo", "staff augmentation",
            "body shop", "professional services firm",
            "cabinet de conseil", "conseil en management",
            "societe de conseil", "expertise comptable",
            "consultoria empresarial", "assessoria", "adviesbureau",
            "societa di consulenza", "firma konsultingowa",
        ),
        body=(
            "consulting", "consultancy", "advisory", "staffing",
            "recruitment", "client projects", "outsourcing", "our client",
            "our clients", "customer project",
        ),
    ),
    IndustryRule(
        industry="Manufacturing & Industrial",
        name=(
            "manufactur", "industrial", "motor", "auto", "aerospace", "steel",
            "chemical", "machine", "semiconductor", "defense", "defence",
            "engineering", "fertig", "technik", "industrie", "usine",
            "fabrica", "fabriek", "fabbrica", "przemysl", "produkcj",
        ),
        lead=(
            "manufacturing", "manufacturer", "factory", "industrial",
            "automotive", "aerospace", "machinery", "semiconductor",
            "chemical", "steel", "defense contractor", "industrial equipment",
            "production plant", "plant", "assembly", "oem", "tier 1",
            "fertigung", "produktion", "werk", "polymer", "ingredient",
            "industrial automation", "contract manufacturer",
            "industrie manufacturiere", "usine", "fabrication",
            "construction automobile", "aeronautique", "mecanique",
            "fabricacao", "automotivo", "metalurgia", "machinebouw",
            "productiebedrijf", "produzione industriale", "meccanica",
            "produkcja", "fabryka", "motoryzacja",
        ),
        body=(
            "manufacturing", "factory", "industrial", "automotive",
            "aerospace", "machinery", "semiconductor", "production line",
        ),
    ),
    IndustryRule(
        industry="Logistics & Transportation",
        name=(
            "logistic", "transport", "shipping", "freight", "delivery",
            "fleet", "cargo", "express", "supply chain", "spedition",
            "logistique", "logistica", "logistiek", "spedycja",
        ),
        lead=(
            "logistics", "supply chain", "freight", "shipping", "delivery",
            "last mile", "warehouse", "fleet", "transportation", "courier",
            "fulfilment", "fulfillment", "3pl", "trucking", "rail",
            "airline", "aviation", "port", "spedition", "logística",
            "logistique", "fret", "livraison",
            "chaine d'approvisionnement", "entrepot", "transporte",
            "entrega", "frete", "armazem", "logistiek", "levering",
            "magazijn", "vracht", "trasporto", "consegna", "magazzino",
            "logistyka", "dostawa", "magazyn",
        ),
        body=(
            "logistics", "supply chain", "freight", "shipping", "warehouse",
            "delivery", "fleet", "shipment",
        ),
    ),
    IndustryRule(
        industry="Education",
        name=("education", "university", "school", "academy", "learning",
              "edtech", "bildung", "universit", "universite", "ecole",
              "ensino", "universidade", "onderwijs", "universita",
              "szkola"),
        lead=(
            "education", "university", "school", "students", "learning platform",
            "edtech", "curriculum", "academy", "e-learning", "higher education",
            "student", "campus", "faculty", "k-12", "mooc", "universität",
            "enseignement", "universite", "ecole",
            "formation professionnelle", "ensino", "educacao", "onderwijs",
            "universiteit", "hogeschool", "istruzione", "formazione",
            "edukacja", "uczelnia",
        ),
        body=("education", "students", "curriculum", "university", "school",
              "learner"),
    ),
    IndustryRule(
        industry="Government & Public Sector",
        name=(
            "government", "ministry", "municipal", "council", "federal",
            "public sector", "defense", "defence", "behörd", "verwaltung",
            "gouvernement", "prefeitura", "gemeente", "overheid", "comune",
            "gmina",
        ),
        lead=(
            "government", "public sector", "federal agency", "municipal",
            "ministry", "defense", "military", "public administration",
            "nonprofit", "non-profit", "public service", "civic",
            "city of", "county", "state of", "department of",
            "bundesagentur", "behörde", "security clearance",
            "public trust", "federal government", "local government",
            "gouvernement", "secteur public", "administration publique",
            "fonction publique", "mairie", "governo", "setor publico",
            "administracao publica", "rijksoverheid",
            "amministrazione pubblica", "administracja publiczna", "rzad",
        ),
        body=(
            "government", "public sector", "federal", "municipal",
            "ministry", "military", "nonprofit", "citizen",
        ),
    ),
    IndustryRule(
        industry="Energy & Mining",
        name=(
            "energy", "oil", "gas", "mining", "solar", "wind", "power",
            "utility", "petroleum", "nuclear", "battery", "metals",
            "energie", "bergbau", "electricite", "petrole", "petroleo",
            "mijnbouw", "gornictwo",
        ),
        lead=(
            "energy", "oil and gas", "oil & gas", "mining", "renewable",
            "solar", "wind farm", "utilities", "petroleum", "nuclear",
            "battery", "electric utility", "power generation",
            "critical minerals", "upstream", "midstream", "offshore",
            "energiewende", "carbon market", "carbon credit", "emissions",
            "climate tech", "renewable energy", "solar farm", "wind energy",
            "agriculture", "soil", "grid operator",
            "petrole", "electricite", "energies renouvelables", "mines",
            "petroleo", "mineracao", "energia eletrica", "renovavel",
            "mijnbouw", "elektriciteit", "duurzame energie", "petrolio",
            "energia elettrica", "rinnovabile", "gornictwo",
            "energia odnawialna", "elektrownia",
        ),
        body=(
            "energy", "oil and gas", "mining", "renewable", "solar",
            "utilities", "petroleum", "power generation", "megawatt",
        ),
    ),
    IndustryRule(
        industry="Media & Entertainment",
        name=(
            "media", "entertainment", "film", "music", "game",
            "gaming", "publish", "news", "sport", "stream", "broadcast",
            "advertis", "medien", "medias", "divertissement",
            "entretenimento", "uitgeverij", "intrattenimento", "rozrywka",
        ),
        lead=(
            "media company", "entertainment", "streaming", "film", "music",
            "gaming", "video game", "publishing", "newsroom", "sports",
            "television", "podcast", "broadcast", "content studio",
            "advertisement", "advertising", "creative agency", "hollywood",
            "movie", "series", "audience", "igaming", "betting", "casino",
            "publisher", "creator", "influencer", "news", "magazine",
            "medias", "divertissement", "cinema", "musique", "jeu video",
            "presse", "midia", "entretenimento", "musica", "publicacao",
            "omroep", "muziek", "casa editrice", "muzyka", "wydawnictwo",
        ),
        body=(
            "entertainment", "streaming", "gaming", "film", "music",
            "publishing", "broadcast", "subscribers", "viewers",
        ),
    ),
)


def normalize_text(value: str | None) -> str:
    """HTML → teks biasa, aksen diseragamkan, spasi dirapikan, huruf kecil."""
    if not value:
        return ""
    text = TAG_RE.sub(" ", str(value))
    text = html.unescape(text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    return WS_RE.sub(" ", text).strip().lower()


def _count(term: str, text: str) -> int:
    if not term or not text:
        return 0
    # Istilah bisa ditulis dengan aksen (mis. "logística", "behörd") sedangkan
    # teks sudah dihapus aksennya oleh normalize_text. Lipat istilah dengan cara
    # yang sama agar entri tersebut benar-benar cocok.
    if not term.isascii():
        term = unicodedata.normalize("NFKD", term).encode("ascii", "ignore").decode("ascii")
    if " " in term:
        return text.count(term)
    pattern = rf"\b{re.escape(term)}(?:{_SUFFIX})?\b"
    return len(re.findall(pattern, text))


def _score(terms: tuple[str, ...], text: str, weight: float) -> float:
    total = 0.0
    for term in terms:
        hits = min(_count(term, text), MAX_HITS_PER_TERM)
        total += hits * weight
    return total


def is_staffing(company_name: str | None) -> bool:
    name = normalize_text(company_name)
    return any(term in name for term in STAFFING_TERMS)


NON_WORD_RE = re.compile(r"[^a-z0-9]+")


def company_key(value: str | None) -> str:
    """Kunci pencocokan nama perusahaan: tanpa tanda baca, huruf kecil.

    Sengaja sama semangatnya dengan `load.normalize_company` tetapi tanpa
    menghapus akhiran legal, agar "Inc." dan "Inc" cocok.
    """
    text = NON_WORD_RE.sub(" ", normalize_text(value))
    return WS_RE.sub(" ", text).strip()


def _name_rule(company_name: str | None) -> str | None:
    name = normalize_text(company_name)
    if not name:
        return None
    for pattern, industry in _COMPILED_NAME_RULES:
        if pattern.search(name):
            return industry
    return None


def score_industries(company_name: str | None, text: str | None) -> dict[str, float]:
    name = normalize_text(company_name)
    body = normalize_text(text)
    lead = body[:LEAD_CHARS]
    rest = body[LEAD_CHARS:]

    scores: dict[str, float] = {}
    for rule in RULES:
        score = (
            _score(rule.name, name, NAME_WEIGHT)
            + _score(rule.lead, lead, LEAD_WEIGHT)
            + _score(rule.body, rest, BODY_WEIGHT)
        )
        if score:
            scores[rule.industry] = score
    return scores


def classify(
    company_name: str | None,
    text: str | None,
    overrides: dict[str, tuple[str, str]] | None = None,
) -> IndustryAssignment:
    """Kembalikan penugasan industri beserta sumber dan keyakinannya.

    `overrides` memetakan nama perusahaan ternormalisasi -> (industry, note).
    """
    if overrides:
        key = company_key(company_name)
        if key in overrides:
            industry, _note = overrides[key]
            return IndustryAssignment(industry, "override", 1.0, float("inf"))

    named = _name_rule(company_name)
    if named:
        return IndustryAssignment(named, "company_name", 0.9, float("inf"))

    scores = score_industries(company_name, text)
    if not scores:
        return IndustryAssignment(OTHER, "unknown", 0.0, 0.0)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top_industry, top_score = ranked[0]
    second_industry, second_score = ranked[1] if len(ranked) > 1 else (None, 0.0)

    margin_ratio = (top_score - second_score) / top_score if top_score else 0.0
    if top_score < MIN_SCORE or margin_ratio < MIN_MARGIN_RATIO:
        return IndustryAssignment(
            OTHER, "unknown", 0.0, round(top_score, 2), second_industry
        )

    strength = min(top_score / 12.0, 1.0)
    confidence = round(0.5 * strength + 0.5 * margin_ratio, 2)
    source = "rule"
    if is_staffing(company_name) and top_industry == "Consulting & Professional Services":
        source = "rule:staffing"
    return IndustryAssignment(
        industry=top_industry,
        source=source,
        confidence=confidence,
        score=round(top_score, 2),
        runner_up=second_industry,
    )