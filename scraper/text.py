"""Normalisasi teks dan redaksi data pribadi.

Kebijakan privasi (PRD §3.1 butir 4): nama recruiter, email, dan nomor telepon
tidak disimpan pada lapisan data yang dianalisis. Redaksi dilakukan di sini,
pada salinan hasil normalisasi -- payload mentah tetap apa adanya untuk audit.
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")

# Nomor telepon hanya di-redact bila diberi label atau diawali "+" agar tidak
# salah menghapus angka gaji/tahun. Konservatif secara sengaja.
LABELED_PHONE_RE = re.compile(
    r"(?i)\b(?:tel|telepon|telephone|phone|whatsapp|wa|hp|mobile|call)\b"
    r"[^\n]{0,20}?(\+?\d[\d\s().\-]{7,}\d)"
)
PLUS_PHONE_RE = re.compile(r"(?<![\w.])\+\d[\d\s().\-]{7,}\d(?![\w.])")

INLINE_WS_RE = re.compile(r"[ \t\u00a0]+")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# Tag blok diberi pemisah baris; tag inline (b, strong, a, span) tidak, agar
# kata seperti "Hello <b>world</b>" tidak terpecah menjadi dua baris.
BLOCK_TAGS = (
    "p",
    "div",
    "li",
    "ul",
    "ol",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "tr",
    "table",
    "section",
    "article",
    "blockquote",
    "pre",
    "hr",
)


def html_to_text(html: str | None) -> str:
    """Ubah HTML deskripsi menjadi teks yang rapi dan mudah dianalisis."""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(BLOCK_TAGS):
        tag.append("\n")
    text = soup.get_text()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = INLINE_WS_RE.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    """Redact email dan nomor telepon. Mengembalikan teks bersih + jumlah redaksi."""
    if not text:
        return "", {"email": 0, "phone": 0}

    text, n_email = EMAIL_RE.subn("[REDACTED_EMAIL]", text)
    text, n_phone_labeled = LABELED_PHONE_RE.subn(
        lambda m: m.group(0).replace(m.group(1), "[REDACTED_PHONE]"), text
    )
    text, n_phone_plus = PLUS_PHONE_RE.subn("[REDACTED_PHONE]", text)

    return text, {"email": n_email, "phone": n_phone_labeled + n_phone_plus}
