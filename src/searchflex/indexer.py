from __future__ import annotations

import csv
import os
import time
import uuid
from typing import Iterable

from elasticsearch import helpers


# Batas maksimum panjang teks gabungan untuk field _search_text
# Digunakan untuk mencegah dokumen Elasticsearch menjadi terlalu besar
SEARCH_TEXT_MAX_LEN = 4096


def iter_csv_rows(data_dir: str) -> Iterable[dict]:
    """
    Generator untuk membaca semua file CSV di dalam data_dir
    secara streaming (baris per baris).

    Tidak ada file CSV yang dimuat penuh ke memori.
    """
    for fname in os.listdir(data_dir):
        # Lewati file non-CSV
        if not fname.lower().endswith(".csv"):
            continue

        path = os.path.join(data_dir, fname)

        # Buka CSV dengan toleransi encoding error
        with open(path, newline="", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)

            # Yield setiap baris sebagai dict
            for row in reader:
                yield row


def normalize_phone(value: str) -> list[str]:
    """
    Normalisasi nomor telepon secara generik (tanpa asumsi negara):

    - Mengambil hanya karakter digit
    - Menerima nomor dengan panjang 8–15 digit (mendekati standar E.164)
    - Menghasilkan beberapa varian agar prefix search fleksibel

    Contoh input yang didukung:
    - 0812-4411-1584
    - +6281244111584
    - 004915112345678
    - (202) 555-0143
    """
    # Ambil hanya digit
    digits = "".join(c for c in value if c.isdigit())
    if not digits:
        return []

    # Abaikan angka yang terlalu pendek atau terlalu panjang
    if len(digits) < 8 or len(digits) > 15:
        return []

    variants = set()

    # Simpan versi digit apa adanya
    variants.add(digits)

    # Simpan versi tanpa leading zero
    variants.add(digits.lstrip("0"))

    # Tambahkan versi dengan leading zero (gaya lokal)
    if not digits.startswith("0"):
        variants.add("0" + digits)

    # Kembalikan daftar varian yang valid
    return [v for v in variants if v]


def build_document(row: dict) -> dict:
    """
    Membangun dokumen Elasticsearch dari satu baris CSV.

    Struktur dokumen:
    - fields       : semua pasangan key–value CSV (schema-flexible)
    - _search_text : gabungan seluruh nilai untuk text search umum
    - _emails      : daftar email untuk prefix / exact email search
    - _phones      : daftar nomor telepon ternormalisasi
    """
    values = []
    fields = {}
    emails = []
    phones = []

    for k, v in row.items():
        # Lewati nilai kosong
        if not v:
            continue

        v = str(v).strip()
        if not v:
            continue

        # Simpan nilai mentah ke fields
        fields[k] = v

        # Kumpulkan semua nilai untuk _search_text
        values.append(v)

        # Deteksi email sederhana
        if "@" in v:
            emails.append(v.lower())

        # Deteksi dan normalisasi nomor telepon (generic)
        phones.extend(normalize_phone(v))

    return {
        "fields": fields,
        "_search_text": " ".join(values)[:SEARCH_TEXT_MAX_LEN],
        "_emails": list(set(emails)),
        "_phones": list(set(phones)),
    }


def generate_actions(rows: Iterable[dict], index_name: str):
    """
    Generator action untuk Elasticsearch bulk API.
    Setiap baris CSV menjadi satu dokumen Elasticsearch.
    """
    for row in rows:
        yield {
            "_op_type": "index",
            "_index": index_name,
            "_id": str(uuid.uuid4()),
            "_source": build_document(row),
        }


def create_index(es, index_name: str):
    """
    Membuat index Elasticsearch dengan mapping yang diperlukan.
    Jika index sudah ada, akan dihapus terlebih dahulu.
    """
    if es.indices.exists(index=index_name):
        es.indices.delete(index=index_name)

    es.indices.create(
        index=index_name,
        mappings={
            "properties": {
                # Field utama untuk pencarian teks umum
                "_search_text": {"type": "text"},

                # Penyimpanan data CSV secara fleksibel
                "fields": {"type": "flattened"},

                # Email disimpan sebagai keyword untuk prefix / exact match
                "_emails": {"type": "keyword"},

                # Nomor telepon disimpan sebagai keyword
                "_phones": {"type": "keyword"},
            }
        },
    )


def swap_alias(es, alias: str, new_index: str):
    """
    Mengalihkan alias ke index baru secara atomik.
    Digunakan untuk zero-downtime reindex.
    """
    actions = []

    # Hapus alias dari index lama (jika ada)
    if es.indices.exists_alias(name=alias):
        current = es.indices.get_alias(name=alias)
        for idx in current.keys():
            actions.append({"remove": {"index": idx, "alias": alias}})

    # Tambahkan alias ke index baru
    actions.append({"add": {"index": new_index, "alias": alias}})

    # Eksekusi perubahan alias
    es.indices.update_aliases(body={"actions": actions})


def reindex_all(
    es,
    index_alias: str,
    data_dir: str,
    bulk_size: int,
    processes: int,
    swap_min_ratio: float,
    force_swap: bool = False,
) -> int:
    """
    Melakukan full reindex seluruh CSV dengan langkah:
    1. Membuat index sementara
    2. Bulk insert data CSV
    3. Validasi jumlah dokumen
    4. Swap alias ke index baru
    """
    # Nama index sementara berbasis timestamp
    tmp_index = f"{index_alias}_tmp_{int(time.time())}"

    print(f"Creating temp index: {tmp_index}")
    create_index(es, tmp_index)

    # Siapkan action bulk dari CSV
    actions = generate_actions(iter_csv_rows(data_dir), tmp_index)

    print("Bulk indexing started")
    success, _ = helpers.bulk(
        es,
        actions,
        chunk_size=bulk_size,
        raise_on_error=False,
    )

    print(f"Indexed {success} documents")

    # Guardrail: pastikan jumlah dokumen masuk akal
    if es.indices.exists_alias(name=index_alias):
        old_indices = es.indices.get_alias(name=index_alias)
        old_index = list(old_indices.keys())[0]
        old_count = es.count(index=old_index)["count"]
        ratio = success / max(old_count, 1)

        if ratio < swap_min_ratio and not force_swap:
            raise RuntimeError(
                f"Refusing alias swap: new={success}, old={old_count}"
            )

    # Alihkan alias ke index baru
    swap_alias(es, index_alias, tmp_index)

    return success
