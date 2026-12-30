"""Registry adapter sumber data yang sudah disetujui.

Tambahkan sumber baru di sini setelah `docs/data_sourcing.md` diperbarui dan
disetujui (PRD §10.4).
"""

from __future__ import annotations

from ..base import BaseSource
from .arbeitnow import ArbeitnowSource
from .himalayas import HimalayasSource
from .jobicy import JobicySource
from .remoteok import RemoteOkSource

SOURCES: dict[str, type[BaseSource]] = {
    ArbeitnowSource.name: ArbeitnowSource,
    HimalayasSource.name: HimalayasSource,
    JobicySource.name: JobicySource,
    RemoteOkSource.name: RemoteOkSource,
}

__all__ = [
    "SOURCES",
    "ArbeitnowSource",
    "HimalayasSource",
    "JobicySource",
    "RemoteOkSource",
]
