"""CLI pengumpulan data.

Contoh:
    .\\.venv\\Scripts\\python.exe -m scraper.run --list
    .\\.venv\\Scripts\\python.exe -m scraper.run --source arbeitnow --max-pages 2
    .\\.venv\\Scripts\\python.exe -m scraper.run --source arbeitnow --max-pages 1 --dry-run
"""

from __future__ import annotations

import argparse
import logging
import sys

from .config import RATE_LIMIT_SECONDS
from .sources import SOURCES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scraper.run",
        description="Ambil lowongan dari sumber yang sudah disetujui (lihat docs/data_sourcing.md).",
    )
    parser.add_argument("--source", choices=sorted(SOURCES), help="Adapter sumber data")
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Jumlah halaman maksimum (default: nilai adapter)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Ambil hingga 50 halaman (batas pengaman)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch dan hitung saja; tidak menulis file apa pun",
    )
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=RATE_LIMIT_SECONDS,
        help=f"Jeda antar request dalam detik (default: {RATE_LIMIT_SECONDS})",
    )
    parser.add_argument("--run-id", default=None, help="Override run id (untuk reproduksi)")
    parser.add_argument(
        "--param",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Parameter khusus sumber, boleh diulang (contoh: --param industry=data-science)",
    )
    parser.add_argument("--list", action="store_true", help="Tampilkan sumber yang tersedia")
    parser.add_argument("--verbose", "-v", action="store_true", help="Log debug")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )

    if args.list or not args.source:
        print("Sumber yang tersedia:")
        for key, klass in sorted(SOURCES.items()):
            print(f"  - {key:<12} {klass.display_name}")
            if klass.attribution:
                print(f"    atribusi: {klass.attribution}")
        if not args.source:
            print("\nGunakan --source <nama> untuk mulai.")
        return 0

    max_pages = args.max_pages
    if args.all:
        max_pages = 50

    source_params: dict[str, str] = {}
    for raw_param in args.param:
        if "=" not in raw_param:
            parser.error(f"--param harus berformat KEY=VALUE, diterima: {raw_param!r}")
        key, value = raw_param.split("=", 1)
        source_params[key.strip()] = value.strip()

    source = SOURCES[args.source](
        rate_limit_seconds=args.rate_limit, **source_params
    )
    summary = source.run(max_pages=max_pages, dry_run=args.dry_run, run_id=args.run_id)

    print("\n=== Ringkasan Run ===")
    print(f"Sumber          : {summary.display_name} ({summary.source})")
    print(f"Run ID          : {summary.run_id}")
    print(f"Mode            : {'DRY RUN (tidak menulis file)' if summary.dry_run else 'menyimpan file'}")
    print(f"Halaman diambil : {summary.pages_fetched}")
    print(f"Item diterima   : {summary.records_fetched}")
    print(f"Lolos filter    : {summary.records_kept}")
    print(f"Di luar scope   : {summary.records_rejected}")

    if summary.role_counts:
        print("Per peran       :")
        for role, count in sorted(summary.role_counts.items(), key=lambda kv: -kv[1]):
            print(f"  - {role:<30} {count}")

    redactions = {k: v for k, v in summary.pii_redactions.items() if v}
    print(f"Redaksi PII     : {redactions or 'tidak ada'}")

    if summary.raw_dir:
        print(f"Raw             : {summary.raw_dir}")
    if summary.interim_path:
        print(f"Interim         : {summary.interim_path}")

    if summary.errors:
        print("\nError:")
        for error in summary.errors:
            print(f"  ! {error}")

    if summary.errors and summary.records_kept == 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
