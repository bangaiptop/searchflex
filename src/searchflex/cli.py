from __future__ import annotations

import argparse
import sys

from .config import Settings
from .es import create_client
from .indexer import reindex_all


def main() -> int:
    """
    Entry point utama untuk CLI SearchFlex.

    Contoh penggunaan:
    - searchflex reindex
    - searchflex reindex --force-swap
    """
    # Inisialisasi argument parser
    parser = argparse.ArgumentParser(prog="searchflex")

    # Subcommand (mis. reindex)
    sub = parser.add_subparsers(dest="command")

    # Subcommand: reindex
    reindex_cmd = sub.add_parser(
        "reindex",
        help="Reindex CSV data into Elasticsearch"
    )
    reindex_cmd.add_argument(
        "--force-swap",
        action="store_true",
        help="Force alias swap even if guardrail fails",
    )

    # Parse argumen CLI
    args = parser.parse_args()

    # Routing subcommand
    if args.command == "reindex":
        return run_reindex(force_swap=args.force_swap)

    # Jika tidak ada subcommand, tampilkan help
    parser.print_help()
    return 1


def run_reindex(force_swap: bool = False) -> int:
    """
    Menjalankan proses reindex CSV ke Elasticsearch.

    Langkah:
    1. Membaca konfigurasi dari environment
    2. Membuat client Elasticsearch
    3. Melakukan pengecekan konektivitas ringan
    4. Menjalankan proses reindex
    """
    # Ambil konfigurasi dari environment variable
    settings = Settings.from_env()

    # Buat Elasticsearch client
    es = create_client(settings.elasticsearch_url)

    # Pengecekan ringan apakah Elasticsearch dapat dijangkau
    # Tidak melakukan blocking wait, hanya ping sekali
    try:
        if not es.ping():
            print("Elasticsearch not reachable")
            return 1
    except Exception as e:
        print(f"Elasticsearch error: {e}")
        return 1

    print("Elasticsearch reachable")

    # Jalankan full reindex dengan mekanisme:
    # - temp index
    # - bulk indexing
    # - guardrail check
    # - alias swap
    count = reindex_all(
        es,
        index_alias=settings.elasticsearch_index_alias,
        data_dir=settings.data_dir,
        bulk_size=settings.bulk_size,
        processes=settings.processes,
        swap_min_ratio=settings.swap_min_ratio,
        force_swap=force_swap,
    )

    print(f"Reindex completed: {count} documents")
    return 0


if __name__ == "__main__":
    # Jalankan CLI dan kembalikan exit code ke sistem
    sys.exit(main())
