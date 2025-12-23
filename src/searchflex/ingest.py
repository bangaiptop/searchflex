from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable, Iterator


def iter_csv_rows(
    data_dir: str,
    pattern: str = "*.csv",
) -> Iterator[tuple[dict[str, Any], str, int]]:
    """
    Generator untuk membaca seluruh file CSV di dalam sebuah folder.

    Menghasilkan tuple:
    - row_dict     : dict hasil satu baris CSV
    - source_file  : nama file CSV asal
    - row_number   : nomor baris di dalam file CSV

    Karakteristik:
    - Streaming: tidak memuat file CSV penuh ke memori
    - Encoding tolerant: mendukung CSV dengan BOM (utf-8-sig)
    - Schema-flexible: kolom CSV bebas dan tidak diasumsikan tetap
    """

    # Direktori tempat CSV berada
    p = Path(data_dir)

    # Ambil semua file CSV sesuai pattern dan urutkan agar deterministik
    files = sorted(p.glob(pattern))

    for file_path in files:
        # Buka file CSV dengan encoding utf-8-sig
        # utf-8-sig memungkinkan membaca CSV dengan BOM
        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)

            # Normalisasi header:
            # - header tetap apa adanya
            # - whitespace di kiri/kanan dihapus
            if reader.fieldnames:
                reader.fieldnames = [
                    h.strip() if h else h
                    for h in reader.fieldnames
                ]

            # Enumerasi baris CSV dimulai dari 1
            for i, row in enumerate(reader, start=1):
                clean: dict[str, Any] = {}

                # Normalisasi setiap key dan value dalam baris
                for k, v in row.items():
                    # Lewati kolom tanpa nama
                    if k is None:
                        continue

                    # Strip whitespace pada nama kolom
                    kk = k.strip()

                    # Jika value berupa string, strip whitespace
                    if isinstance(v, str):
                        clean[kk] = v.strip()
                    else:
                        clean[kk] = v

                # Yield satu baris CSV beserta metadata asalnya
                yield clean, str(file_path.name), i
