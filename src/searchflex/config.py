from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Settings:
    """
    Kelas konfigurasi terpusat untuk SearchFlex.

    Semua nilai diambil dari environment variable agar:
    - mudah dikonfigurasi via Docker
    - tidak hard-code ke dalam source code
    - konsisten antara development dan production
    """

    # Secret key Flask (digunakan untuk session, CSRF, dll.)
    flask_secret_key: str

    # URL Elasticsearch yang digunakan aplikasi
    # Di dalam Docker harus menggunakan hostname service (mis. http://elasticsearch:9200)
    elasticsearch_url: str

    # Alias Elasticsearch yang digunakan untuk search
    # Alias ini akan menunjuk ke index fisik terbaru hasil reindex
    elasticsearch_index_alias: str

    # Direktori tempat file CSV berada
    # Di-mount sebagai volume Docker (default: /app/data)
    data_dir: str

    # Jumlah dokumen per batch saat bulk indexing
    bulk_size: int

    # Jumlah proses paralel untuk indexing
    # Saat ini disiapkan untuk scaling, meskipun belum dipakai penuh
    processes: int

    # Rasio minimum jumlah dokumen baru vs lama
    # Digunakan sebagai guardrail agar alias swap tidak merusak data
    swap_min_ratio: float

    @classmethod
    def from_env(cls) -> "Settings":
        """
        Membuat instance Settings dari environment variables.

        Default value disediakan agar aplikasi tetap bisa
        dijalankan tanpa konfigurasi tambahan pada mode development.
        """
        return cls(
            # Secret key Flask
            flask_secret_key=os.getenv("FLASK_SECRET_KEY", "dev-secret"),

            # URL Elasticsearch
            # Jangan gunakan localhost di dalam Docker
            elasticsearch_url=os.getenv(
                "ELASTICSEARCH_URL", "http://localhost:9200"
            ),

            # Alias Elasticsearch (bukan index fisik)
            elasticsearch_index_alias=os.getenv(
                "ELASTICSEARCH_INDEX_ALIAS", "documents"
            ),

            # Direktori data CSV
            data_dir=os.getenv("DATA_DIR", "/app/data"),

            # Ukuran batch untuk bulk indexing
            bulk_size=int(os.getenv("BULK_SIZE", "5000")),

            # Jumlah proses indexing
            processes=int(os.getenv("PROCESSES", "2")),

            # Guardrail rasio minimum swap alias
            swap_min_ratio=float(os.getenv("SWAP_MIN_RATIO", "0.8")),
        )
